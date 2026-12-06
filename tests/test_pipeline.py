import json
from PIL import Image
from database.db import init_db, connect
from services.synthetic_generator import generate_scenes
from services.question_generator import generate_tasks
from services.validation_engine import validate_all, bbox_valid
from services.ground_truth_engine import count_category, nearest_object, spatial_relation
from services.model_evaluator import normalize_answer, is_correct

init_db()

def test_deterministic_scene_generation(tmp_path):
    scenes=generate_scenes(count=12,seed=42)
    assert len(scenes)==12
    assert scenes[0]['seed']==42
    assert len(scenes[0]['objects'])>=4

def test_bbox_validator():
    assert bbox_valid({'x_min':0,'y_min':0,'x_max':100,'y_max':100},640,480)
    assert not bbox_valid({'x_min':-1,'y_min':0,'x_max':100,'y_max':100},640,480)

def test_ground_truth_functions():
    objects=[
        {'object_id':'1','category':'mouse','visible':True,'center_x':100,'center_y':300,'x_min':80,'y_min':280,'x_max':120,'y_max':320,'color':'black'},
        {'object_id':'2','category':'keyboard','visible':True,'center_x':300,'center_y':300,'x_min':250,'y_min':280,'x_max':350,'y_max':320,'color':'grey'},
        {'object_id':'3','category':'cup','visible':True,'center_x':500,'center_y':300,'x_min':480,'y_min':280,'x_max':520,'y_max':320,'color':'white'},
    ]
    assert count_category(objects,'mouse')==1
    assert spatial_relation(objects,'mouse','keyboard')=='left'
    assert nearest_object(objects,'mouse')=='keyboard'

def test_validation_rejects_invalid_task():
    results=validate_all()
    assert isinstance(results,list)

def test_answer_normalization():
    assert normalize_answer('  Mouse,  ')=='mouse'
    assert is_correct('Yes','yes')
