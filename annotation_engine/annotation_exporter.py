import json
import zipfile
from pathlib import Path

from database.db import connect


class AnnotationExporter:
    def export_json(self, project_id=None, output_path=None):
        with connect() as conn:
            if project_id:
                annotations = conn.execute('SELECT * FROM annotations WHERE project_id=?',(project_id,)).fetchall()
            else:
                annotations = conn.execute('SELECT * FROM annotations').fetchall()
        records=[]
        for annotation in annotations:
            records.append(self._annotation_record(annotation['id']))
        payload={'format':'visuforge-json','annotations':records}
        output_path=Path(output_path or Path('data')/'phase03_annotations.json')
        output_path.parent.mkdir(parents=True,exist_ok=True)
        output_path.write_text(json.dumps(payload,indent=2),encoding='utf-8')
        return str(output_path)

    def export_coco(self, project_id=None, output_path=None):
        with connect() as conn:
            annotations=conn.execute('SELECT * FROM annotations WHERE project_id=?',(project_id,)).fetchall() if project_id else conn.execute('SELECT * FROM annotations').fetchall()
        coco={'images':[],'categories':[],'annotations':[]}
        category_ids={}; annotation_id=1
        for annotation in annotations:
            image_id=annotation['image_id']
            with connect() as conn:
                image=conn.execute('SELECT * FROM synthetic_images WHERE id=?',(image_id,)).fetchone()
                objects=conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(annotation['id'],)).fetchall()
            coco['images'].append({'id':image_id,'file_name':Path(image['image_path']).name,'width':image['width'],'height':image['height']})
            for obj in objects:
                name=obj['class_name']
                if name not in category_ids:
                    category_ids[name]=len(category_ids)+1
                    coco['categories'].append({'id':category_ids[name],'name':name})
                x1,y1,x2,y2=obj['bbox_x1'],obj['bbox_y1'],obj['bbox_x2'],obj['bbox_y2']
                coco['annotations'].append({'id':annotation_id,'image_id':image_id,'category_id':category_ids[name],'bbox':[x1,y1,x2-x1,y2-y1],'area':(x2-x1)*(y2-y1),'iscrowd':0,'segmentation':[]})
                annotation_id+=1
        output_path=Path(output_path or Path('data')/'phase03_coco.json')
        output_path.parent.mkdir(parents=True,exist_ok=True)
        output_path.write_text(json.dumps(coco,indent=2),encoding='utf-8')
        return str(output_path)

    def export_yolo(self, project_id=None, output_path=None):
        with connect() as conn:
            annotations=conn.execute('SELECT * FROM annotations WHERE project_id=?',(project_id,)).fetchall() if project_id else conn.execute('SELECT * FROM annotations').fetchall()
        output_path=Path(output_path or Path('data')/'phase03_yolo')
        output_path.mkdir(parents=True,exist_ok=True)
        class_names=[]
        for annotation in annotations:
            with connect() as conn:
                image=conn.execute('SELECT * FROM synthetic_images WHERE id=?',(annotation['image_id'],)).fetchone()
                objects=conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(annotation['id'],)).fetchall()
                for obj in objects:
                    if obj['class_name'] not in class_names:
                        class_names.append(obj['class_name'])
            image_dir=output_path/'images'; label_dir=output_path/'labels'
            image_dir.mkdir(exist_ok=True); label_dir.mkdir(exist_ok=True)
            source=Path(image['image_path'])
            if source.exists():
                import shutil
                shutil.copy2(source,image_dir/source.name)
            lines=[]
            for obj in objects:
                class_id=class_names.index(obj['class_name'])
                cx=((obj['bbox_x1']+obj['bbox_x2'])/2)/image['width']
                cy=((obj['bbox_y1']+obj['bbox_y2'])/2)/image['height']
                bw=(obj['bbox_x2']-obj['bbox_x1'])/image['width']
                bh=(obj['bbox_y2']-obj['bbox_y1'])/image['height']
                lines.append(f'{class_id} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}')
            (label_dir/(source.stem+'.txt')).write_text('\n'.join(lines),encoding='utf-8')
        (output_path/'classes.txt').write_text('\n'.join(class_names),encoding='utf-8')
        (output_path/'dataset.yaml').write_text('path: .\ntrain: images\nval: images\nnames:\n'+''.join(f'  {i}: {name}\n' for i,name in enumerate(class_names)),encoding='utf-8')
        return str(output_path)

    def _annotation_record(self, annotation_id):
        with connect() as conn:
            annotation=conn.execute('SELECT * FROM annotations WHERE id=?',(annotation_id,)).fetchone()
            objects=[dict(r) for r in conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(annotation_id,)).fetchall()]
            defects=[dict(r) for r in conn.execute('SELECT * FROM annotation_defects WHERE annotation_id=?',(annotation_id,)).fetchall()]
            polygons=[dict(r) for r in conn.execute('SELECT * FROM annotation_polygons WHERE annotation_id=?',(annotation_id,)).fetchall()]
            masks=[dict(r) for r in conn.execute('SELECT * FROM annotation_masks WHERE annotation_id=?',(annotation_id,)).fetchall()]
        return {'annotation':dict(annotation),'objects':objects,'defects':defects,'polygons':polygons,'masks':masks}
