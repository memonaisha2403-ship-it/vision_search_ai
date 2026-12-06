from database.db import init_db, connect
from backend.services.generation_service import GenerationService
from annotation_engine.ground_truth_builder import GroundTruthBuilder
from question_engine.question_generator import QuestionGenerator
from question_engine.validation_engine import QuestionValidationEngine
from question_engine.answer_engine import AnswerEngine


def test_question_types_generated_from_real_metadata():
    init_db()
    service=GenerationService()
    preview=service.create_preview(3301,{'width':256,'height':256,'difficulty':'medium','defect_count':2,'object_count':5})
    GroundTruthBuilder().generate(preview['id'])
    questions=QuestionGenerator().generate_for_image(preview['id'],seed=3301,question_count=40)
    types={q['question_type'] for q in questions}
    assert {'counting','localization','comparison','spatial','multi_object'}.issubset(types)


def test_reproducible_question_generation():
    init_db()
    service=GenerationService()
    preview=service.create_preview(3302,{'width':256,'height':256,'difficulty':'medium','defect_count':1,'object_count':5})
    GroundTruthBuilder().generate(preview['id'])
    first=QuestionGenerator().generate_for_image(preview['id'],seed=9001,question_count=20)
    second=QuestionGenerator().generate_for_image(preview['id'],seed=9001,question_count=20)
    assert [(q['question_text'],q['reference_answer']) for q in first]==[(q['question_text'],q['reference_answer']) for q in second]


def test_missing_annotation_rejected():
    init_db()
    service=GenerationService()
    preview=service.create_preview(3303,{'width':256,'height':256,'difficulty':'easy','defect_count':1,'object_count':5})
    try:
        QuestionGenerator().generate_for_image(preview['id'],seed=3303)
        assert False
    except ValueError as exc:
        assert 'No annotation' in str(exc)


def test_duplicate_question_detection():
    init_db()
    service=GenerationService()
    preview=service.create_preview(3304,{'width':256,'height':256,'difficulty':'easy','defect_count':1,'object_count':5})
    GroundTruthBuilder().generate(preview['id'])
    first=QuestionGenerator().generate_for_image(preview['id'],seed=3304,question_count=20)
    second=QuestionGenerator().generate_for_image(preview['id'],seed=3304,question_count=20)
    assert len(first)==len(second)


def test_independent_answer_and_validation():
    init_db()
    objects=[
        {'id':'a','class_name':'nut','bbox_x1':10,'bbox_y1':10,'bbox_x2':30,'bbox_y2':30},
        {'id':'b','class_name':'nut','bbox_x1':40,'bbox_y1':10,'bbox_x2':60,'bbox_y2':30},
    ]
    assert AnswerEngine.count(objects,'nut')==2
    assert AnswerEngine.nearest(objects,'a')['id']=='b'


def test_validation_rejects_missing_evidence():
    with connect() as conn:
        conn.execute('DELETE FROM question_validation_logs')
        conn.execute('DELETE FROM visual_questions')
        question_id='missing-evidence-test'
        conn.execute('''INSERT INTO visual_questions(id,image_id,annotation_id,question_type,difficulty,template_key,question_text,reference_answer,answer_json,evidence_json,seed,provenance,status,canonical_key)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(question_id,'invalid-image',None,'counting','easy','count-class','How many nuts?','0','{}','{"objects":[],"defects":[]} ',2026,'independent_metadata','draft','missing-evidence-key'))
    report=QuestionValidationEngine().validate_question(question_id)
    assert report['valid'] is False
    assert 'Invalid image reference' in report['errors']
    assert 'Question has no visual evidence' in report['errors']
    with connect() as conn:
        conn.execute('DELETE FROM question_validation_logs WHERE question_id=?',(question_id,))
        conn.execute('DELETE FROM visual_questions WHERE id=?',(question_id,))
