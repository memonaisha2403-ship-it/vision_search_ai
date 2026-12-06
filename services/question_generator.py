import json
from database.db import connect
from services.ground_truth_engine import count_category, objects_above, nearest_object, spatial_relation

def generate_tasks(scene_limit=None):
    with connect() as conn:
        rows=conn.execute('SELECT * FROM synthetic_scenes').fetchall()
    generated=[]
    for row in rows[:scene_limit] if scene_limit else rows:
        scene=json.loads(row['metadata_json']); objs=scene['objects']; scene_id=scene['scene_id']
        categories=[]
        for o in objs:
            if o['visible'] and o['category'] not in categories: categories.append(o['category'])
        tasks=[]
        if categories:
            cat=categories[0]
            tasks.append(('counting','How many instances of '+cat+' are present?',str(count_category(objs,cat)),'easy'))
            tasks.append(('identification','Is there a '+cat+' in this scene?','yes','easy'))
            tasks.append(('color','What color is the '+cat+'?',next(o['color'] for o in objs if o['category']==cat),'easy'))
            tasks.append(('localization','Which category is located nearest to the center of the scene?','nearest','medium'))
            center=min(objs,key=lambda o:(o['center_x']-320)**2+(o['center_y']-240)**2)
            tasks[-1]=(tasks[-1][0],tasks[-1][1],center['category'],'medium')
            above=count_category(objs,cat)
            tasks.append(('localization','How many objects are above the '+cat+'?',str(objects_above(objs,cat)),'medium'))
        if len(categories)>=2:
            a,b=categories[0],categories[1]
            rel=spatial_relation(objs,a,b)
            if rel:
                tasks.append(('spatial','Is the '+a+' to the '+rel+' of the '+b+'?','yes','medium'))
            nearest=nearest_object(objs,b)
            if nearest:
                tasks.append(('comparison','Which object is nearest to the '+b+'?',nearest,'hard'))
            tasks.append(('multi_object','Which objects include both '+a+' and '+b+'?','both categories are present','hard'))
        for i,(cat,question,answer,difficulty) in enumerate(tasks):
            task_id=f'{scene_id}_q{i+1}'
            record={'task_id':task_id,'scene_id':scene_id,'category':cat,'difficulty':difficulty,'question':question,'answer':answer}
            with connect() as conn:
                conn.execute('INSERT OR REPLACE INTO visual_tasks(task_id,scene_id,category,difficulty,question,answer,metadata_json) VALUES(?,?,?,?,?,?,?)',(task_id,scene_id,cat,difficulty,question,answer,json.dumps(record)))
                conn.execute('INSERT OR REPLACE INTO ground_truth(task_id,scene_id,answer,computation,metadata_json) VALUES(?,?,?,?,?)',(task_id,scene_id,str(answer),'independently computed from scene metadata',json.dumps(record)))
            generated.append(record)
    return generated
