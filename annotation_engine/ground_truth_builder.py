import json
import uuid

from database.db import connect


class GroundTruthBuilder:
    def generate(self, image_id, project_id=None):
        with connect() as conn:
            image = conn.execute('SELECT * FROM synthetic_images WHERE id=?',(image_id,)).fetchone()
            if not image:
                raise ValueError('Synthetic image not found')
            objects = conn.execute('SELECT * FROM synthetic_objects WHERE image_id=?',(image_id,)).fetchall()
            defects = conn.execute('SELECT * FROM synthetic_defects WHERE image_id=?',(image_id,)).fetchall()

            annotation_id = str(uuid.uuid4())
            conn.execute(
                '''INSERT INTO annotations
                (id,project_id,image_id,source_type,source_reference,status,structural_status,geometric_status,provenance_status,semantic_status,width,height,annotation_json)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (annotation_id,project_id,image_id,'phase02_generator','synthetic_images.ground_truth_json','draft','unverified','unverified','generator_verified','unverified',image['width'],image['height'],image['ground_truth_json'])
            )

            object_mapping = {}
            for source in objects:
                object_id = str(uuid.uuid4())
                object_mapping[source['id']] = object_id
                conn.execute(
                    '''INSERT INTO annotation_objects
                    (id,annotation_id,source_object_id,class_name,bbox_x1,bbox_y1,bbox_x2,bbox_y2,confidence,provenance,metadata_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                    (object_id,annotation_id,source['id'],source['category'],source['bbox_x1'],source['bbox_y1'],source['bbox_x2'],source['bbox_y2'],None,'phase02_generator',source['metadata_json'])
                )

            for source in defects:
                defect_id = str(uuid.uuid4())
                affected = object_mapping.get(source['affected_object_id'])
                conn.execute(
                    '''INSERT INTO annotation_defects
                    (id,annotation_id,source_defect_id,affected_object_id,defect_class,severity,bbox_x1,bbox_y1,bbox_x2,bbox_y2,provenance,metadata_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (defect_id,annotation_id,source['id'],affected,source['defect_type'],source['severity'],source['bbox_x1'],source['bbox_y1'],source['bbox_x2'],source['bbox_y2'],'phase02_generator',source['metadata_json'])
                )

            ground_truth_id = str(uuid.uuid4())
            ground_truth_json = json.dumps({'image_id':image_id,'annotation_id':annotation_id,'provenance':'phase02_generator','objects':len(objects),'defects':len(defects)})
            conn.execute(
                'INSERT INTO ground_truth_records(id,image_id,annotation_id,provenance,verification_status,ground_truth_json) VALUES(?,?,?,?,?,?)',
                (ground_truth_id,image_id,annotation_id,'phase02_generator','unverified',ground_truth_json)
            )
            conn.execute(
                'INSERT INTO annotation_audit_logs(id,annotation_id,action,actor,details_json) VALUES(?,?,?,?,?)',
                (str(uuid.uuid4()),annotation_id,'generated','system',json.dumps({'source':'phase02_generator'}))
            )
        return self.get(annotation_id)

    def get(self, annotation_id):
        with connect() as conn:
            annotation = conn.execute('SELECT * FROM annotations WHERE id=?',(annotation_id,)).fetchone()
            if not annotation:
                return None
            result=dict(annotation)
            result['objects']=[dict(r) for r in conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(annotation_id,)).fetchall()]
            result['defects']=[dict(r) for r in conn.execute('SELECT * FROM annotation_defects WHERE annotation_id=?',(annotation_id,)).fetchall()]
            result['polygons']=[dict(r) for r in conn.execute('SELECT * FROM annotation_polygons WHERE annotation_id=?',(annotation_id,)).fetchall()]
            result['masks']=[dict(r) for r in conn.execute('SELECT * FROM annotation_masks WHERE annotation_id=?',(annotation_id,)).fetchall()]
            return result
