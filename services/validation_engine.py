import json
from PIL import Image
from database.db import connect

VALID_TYPES={'identification','counting','localization','spatial','comparison','color','multi_object'}

def bbox_valid(obj,w,h):
    return obj['x_min']>=0 and obj['y_min']>=0 and obj['x_max']<=w and obj['y_max']<=h and obj['x_max']>obj['x_min'] and obj['y_max']>obj['y_min']

def validate_all():
    results=[]
    with connect() as conn:
        tasks=conn.execute('SELECT * FROM visual_tasks').fetchall()
        for task in tasks:
            reasons=[]
            scene=conn.execute('SELECT * FROM synthetic_scenes WHERE scene_id=?',(task['scene_id'],)).fetchone()
            if not scene: reasons.append('missing scene')
            else:
                try:
                    image=Image.open(scene['image_path'])
                    image.verify()
                except Exception as exc: reasons.append(f'invalid image: {exc}')
                try:
                    metadata=json.loads(scene['metadata_json'])
                    objs=metadata.get('objects',[]) if isinstance(metadata,dict) else []
                except Exception as exc:
                    reasons.append(f'malformed metadata: {exc}')
                    objs=[]
                if not objs: reasons.append('scene has no objects')
                for obj in objs:
                    if not bbox_valid(obj,scene['width'],scene['height']): reasons.append('invalid bounding box')
                if task['category'] not in VALID_TYPES: reasons.append('unknown question type')
                if task['question'].strip()=='' or task['answer'].strip()=='': reasons.append('empty task fields')
                if len(objs)==1 and task['category']=='comparison': reasons.append('insufficient objects for comparison')
            duplicate=conn.execute('SELECT COUNT(*) FROM visual_tasks WHERE scene_id=? AND question=?',(task['scene_id'],task['question'])).fetchone()[0]
            if duplicate>1: reasons.append('duplicate task')
            valid=len(reasons)==0
            conn.execute('INSERT OR REPLACE INTO validation_results(task_id,valid,reasons) VALUES(?,?,?)',(task['task_id'],int(valid),json.dumps(reasons)))
            results.append({'task_id':task['task_id'],'valid':valid,'reasons':reasons})
    return results
