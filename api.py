import os
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from database.db import init_db, connect
from services.visuforge_service import process_upload, search_images, seed_initial_families, SUPPORTED_FORMATS
from backend.services.generation_service import GenerationService

app = FastAPI(title='Visuforge AI Phase 01-03 API', version='3.0.0')


@app.middleware('http')
async def optional_api_key_middleware(request: Request, call_next):
    required_key = os.getenv('VISUFORGE_API_KEY', '')
    if required_key and request.url.path.startswith('/api/'):
        supplied = request.headers.get('x-api-key', '')
        if supplied != required_key:
            return JSONResponse(status_code=401, content={'detail': 'Missing or invalid API key'})
    return await call_next(request)


@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'visuforge-api', 'version': '3.0.0'}
init_db()
seed_initial_families()
generation_service = GenerationService()


class FamilyCreate(BaseModel):
    name: str
    description: str = ''
    tags: list[str] = []


class DatasetCreate(BaseModel):
    name: str
    description: str = ''


@app.get('/api/images/search')
def api_search(query: str = '', family_id: str = '', dataset_id: str = '', format_filter: str = '', source: str = '', license_status: str = '', sort: str = 'relevance', limit: int = Query(50, ge=1, le=1000), offset: int = Query(0, ge=0)):
    return {'images': search_images(query, family_id, dataset_id, format_filter=format_filter, source=source, license_status=license_status, sort=sort, limit=limit, offset=offset)}


@app.post('/api/images/upload')
async def api_upload(file: UploadFile = File(...), family_id: str = Form(''), dataset_id: str = Form(''), source_name: str = Form('Local upload'), attribution: str = Form(''), license_status: str = Form('unknown')):
    class UploadAdapter:
        name = file.filename
        async def read_async(self):
            return await file.read()

    data = await file.read()
    class UploadBuffer:
        name = file.filename
        def getbuffer(self):
            return memoryview(data)

    try:
        result = process_upload(UploadBuffer(), family_id or None, dataset_id or None, source_name, '', attribution, license_status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return result


@app.get('/api/families')
def api_families():
    with connect() as conn:
        return {'families': [dict(r) for r in conn.execute('SELECT f.*,COUNT(i.id) image_count FROM image_families f LEFT JOIN images i ON i.family_id=f.id GROUP BY f.id ORDER BY f.name').fetchall()]}


@app.post('/api/families')
def api_create_family(payload: FamilyCreate):
    import uuid
    import json
    with connect() as conn:
        conn.execute('INSERT OR IGNORE INTO image_families(id,name,description,tags) VALUES(?,?,?,?)', (str(uuid.uuid4()), payload.name, payload.description, json.dumps(payload.tags)))
    return {'created': True}


@app.get('/api/datasets')
def api_datasets():
    with connect() as conn:
        return {'datasets': [dict(r) for r in conn.execute('SELECT d.*,COUNT(di.image_id) image_count FROM datasets d LEFT JOIN dataset_images di ON di.dataset_id=d.id GROUP BY d.id ORDER BY d.created_at DESC').fetchall()]}


@app.get('/api/images/{image_id}')
def api_image_metadata(image_id: str):
    with connect() as conn:
        row=conn.execute('SELECT * FROM images WHERE id=?',(image_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='Image not found')
        tags=[r['tag'] for r in conn.execute('SELECT tag FROM image_tags WHERE image_id=?',(image_id,)).fetchall()]
    result=dict(row)
    result['tags']=tags
    return result


@app.delete('/api/images/{image_id}')
def api_delete_image(image_id: str):
    with connect() as conn:
        row=conn.execute('SELECT id FROM images WHERE id=?',(image_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='Image not found')
        conn.execute('DELETE FROM image_tags WHERE image_id=?',(image_id,))
        conn.execute('DELETE FROM dataset_images WHERE image_id=?',(image_id,))
        conn.execute('DELETE FROM images WHERE id=?',(image_id,))
    return {'deleted': True}


@app.delete('/api/families/{family_id}')
def api_delete_family(family_id: str):
    with connect() as conn:
        conn.execute('UPDATE images SET family_id=NULL WHERE family_id=?',(family_id,))
        conn.execute('DELETE FROM image_families WHERE id=?',(family_id,))
    return {'deleted': True}


@app.post('/api/datasets')
def api_create_dataset(payload: DatasetCreate):
    import uuid
    with connect() as conn:
        conn.execute('INSERT INTO datasets(id,name,description) VALUES(?,?,?)', (str(uuid.uuid4()), payload.name, payload.description))
    return {'created': True}


@app.delete('/api/datasets/{dataset_id}')
def api_delete_dataset(dataset_id: str):
    with connect() as conn:
        conn.execute('UPDATE images SET dataset_id=NULL WHERE dataset_id=?',(dataset_id,))
        conn.execute('DELETE FROM datasets WHERE id=?',(dataset_id,))
    return {'deleted': True}


class GenerationConfig(BaseModel):
    family_name: str = 'Industrial Quality Inspection'
    family_id: str = 'industrial-quality-inspection'
    difficulty: str = 'medium'
    width: int = 512
    height: int = 512
    image_format: str = 'png'
    environment: str = 'industrial'
    texture: float = 4
    shadow: bool = True
    brightness_min: float = 0.88
    brightness_max: float = 1.12
    contrast_min: float = 0.88
    contrast_max: float = 1.18
    object_count: int | None = None
    defect_count: int | None = None
    normal_only: bool = False


class GenerationJobRequest(BaseModel):
    name: str = ''
    count: int = 10
    seed: int = 2026
    config: GenerationConfig = GenerationConfig()


class AnnotationEditRequest(BaseModel):
    object_id: str
    bbox: list[float]
    author: str = 'reviewer'
    notes: str = ''


@app.post('/api/generation/preview')
def api_generation_preview(seed: int = 2026, config: GenerationConfig = GenerationConfig()):
    try:
        return generation_service.create_preview(seed, config.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.post('/api/generation/jobs')
def api_create_generation_job(payload: GenerationJobRequest):
    try:
        return generation_service.create_job(payload.count, payload.seed, payload.name, payload.config.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.get('/api/generation/jobs')
def api_generation_jobs(limit: int = Query(100, ge=1, le=500)):
    return {'jobs': generation_service.list_jobs(limit)}


@app.get('/api/generation/jobs/{job_id}')
def api_generation_job(job_id: str):
    job = generation_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail='Generation job not found')
    return job


@app.post('/api/generation/jobs/{job_id}/cancel')
def api_cancel_generation_job(job_id: str):
    job = generation_service.cancel_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail='Generation job not found')
    return job


@app.get('/api/synthetic-images')
def api_synthetic_images(job_id: str = '', limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    return {'images': generation_service.list_synthetic_images(job_id or None, limit, offset)}


@app.get('/api/synthetic-images/{image_id}')
def api_synthetic_image(image_id: str):
    image = generation_service.get_synthetic_image(image_id)
    if not image:
        raise HTTPException(status_code=404, detail='Synthetic image not found')
    return image


@app.get('/api/synthetic-images/{image_id}/annotations')
def api_synthetic_annotations(image_id: str):
    image = generation_service.get_synthetic_image(image_id)
    if not image:
        raise HTTPException(status_code=404, detail='Synthetic image not found')
    return generation_service.get_annotations(image_id)


@app.post('/api/synthetic-images/{image_id}/validate')
def api_validate_synthetic_image(image_id: str):
    import json
    image = generation_service.get_synthetic_image(image_id)
    if not image:
        raise HTTPException(status_code=404, detail='Synthetic image not found')
    from backend.generators.image_validator import ImageValidator
    ground_truth = json.loads(image['ground_truth_json'])
    report = ImageValidator().validate(image['image_path'], image['width'], image['height'], ground_truth)
    with connect() as conn:
        conn.execute('UPDATE synthetic_images SET valid=?,validation_report=? WHERE id=?',(int(report['valid']),json.dumps(report),image_id))
    return report


@app.get('/api/generation/configurations')
def api_generation_configurations():
    with connect() as conn:
        return {'configurations': [dict(r) for r in conn.execute('SELECT * FROM generation_configs WHERE active=1 ORDER BY created_at DESC').fetchall()]}


@app.post('/api/generation/configurations')
def api_create_generation_configuration(name: str, config: GenerationConfig):
    import json
    import uuid
    config_id = uuid.uuid4().hex
    with connect() as conn:
        conn.execute('INSERT INTO generation_configs(id,name,family_id,config_json) VALUES(?,?,?,?)',(config_id,name,config.family_id,json.dumps(config.model_dump())))
    return {'id': config_id, 'name': name}


@app.post('/api/annotations/generate')
def api_generate_annotations(image_id: str, project_id: str = ''):
    from annotation_engine.ground_truth_builder import GroundTruthBuilder
    try:
        return GroundTruthBuilder().generate(image_id, project_id or None)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get('/api/annotations')
def api_annotations(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    with connect() as conn:
        rows=conn.execute('SELECT * FROM annotations ORDER BY created_at DESC LIMIT ? OFFSET ?',(limit,offset)).fetchall()
        return {'annotations':[dict(r) for r in rows]}


@app.put('/api/annotations/{annotation_id}')
def api_update_annotation(annotation_id: str, payload: AnnotationEditRequest):
    if len(payload.bbox) != 4:
        raise HTTPException(status_code=422, detail='Bounding box must contain four coordinates')
    x1,y1,x2,y2=payload.bbox
    if x2<=x1 or y2<=y1:
        raise HTTPException(status_code=422, detail='Invalid bounding box geometry')
    import json
    import uuid
    with connect() as conn:
        row=conn.execute('SELECT * FROM annotation_objects WHERE id=? AND annotation_id=?',(payload.object_id,annotation_id)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='Annotation object not found')
        max_version=conn.execute('SELECT COALESCE(MAX(version),0) FROM annotation_versions WHERE annotation_id=?',(annotation_id,)).fetchone()[0]
        change={'object_id':payload.object_id,'before':[row['bbox_x1'],row['bbox_y1'],row['bbox_x2'],row['bbox_y2']],'after':payload.bbox,'notes':payload.notes}
        conn.execute('INSERT INTO annotation_versions(id,annotation_id,version,change_type,change_json,author) VALUES(?,?,?,?,?,?)',(str(uuid.uuid4()),annotation_id,int(max_version)+1,'object_bbox_update',json.dumps(change),payload.author))
        conn.execute('UPDATE annotation_objects SET bbox_x1=?,bbox_y1=?,bbox_x2=?,bbox_y2=?,metadata_json=? WHERE id=?',(x1,y1,x2,y2,json.dumps({'manual_review':True,'notes':payload.notes}),payload.object_id))
        conn.execute('INSERT INTO annotation_audit_logs(id,annotation_id,action,actor,details_json) VALUES(?,?,?,?,?)',(str(uuid.uuid4()),annotation_id,'manual_bbox_edit',payload.author,json.dumps(change)))
    return {'annotation_id':annotation_id,'object_id':payload.object_id,'bbox':payload.bbox,'version':int(max_version)+1}


@app.get('/api/annotations/{annotation_id}')
def api_annotation(annotation_id: str):
    from annotation_engine.ground_truth_builder import GroundTruthBuilder
    result=GroundTruthBuilder().get(annotation_id)
    if not result:
        raise HTTPException(status_code=404, detail='Annotation not found')
    return result


@app.get('/api/annotations/{annotation_id}/history')
def api_annotation_history(annotation_id: str):
    from annotation_engine.annotation_auditor import AnnotationAuditor
    return {'history':AnnotationAuditor().history(annotation_id)}


@app.get('/api/annotations/{annotation_id}/bounding-boxes')
def api_annotation_boxes(annotation_id: str):
    with connect() as conn:
        objects=[dict(r) for r in conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(annotation_id,)).fetchall()]
        defects=[dict(r) for r in conn.execute('SELECT * FROM annotation_defects WHERE annotation_id=?',(annotation_id,)).fetchall()]
    return {'objects':objects,'defects':defects}


@app.get('/api/annotations/{annotation_id}/polygons')
def api_annotation_polygons(annotation_id: str):
    with connect() as conn:
        return {'polygons':[dict(r) for r in conn.execute('SELECT * FROM annotation_polygons WHERE annotation_id=?',(annotation_id,)).fetchall()]}


@app.get('/api/annotations/{annotation_id}/masks')
def api_annotation_masks(annotation_id: str):
    with connect() as conn:
        return {'masks':[dict(r) for r in conn.execute('SELECT * FROM annotation_masks WHERE annotation_id=?',(annotation_id,)).fetchall()]}


@app.post('/api/annotations/{annotation_id}/validate')
def api_validate_annotation(annotation_id: str):
    from annotation_engine.annotation_verifier import AnnotationVerifier
    try:
        return AnnotationVerifier().verify(annotation_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get('/api/annotations/validation/{run_id}')
def api_annotation_validation_run(run_id: str):
    from annotation_engine.annotation_verifier import AnnotationVerifier
    run=AnnotationVerifier().get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail='Validation run not found')
    return run


@app.get('/api/ground-truth/{image_id}')
def api_ground_truth(image_id: str):
    with connect() as conn:
        row=conn.execute('SELECT * FROM ground_truth_records WHERE image_id=? ORDER BY created_at DESC LIMIT 1',(image_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='Ground truth not found')
        return dict(row)


@app.post('/api/ground-truth/verify')
def api_verify_ground_truth(image_id: str):
    with connect() as conn:
        row=conn.execute('SELECT annotation_id FROM ground_truth_records WHERE image_id=? ORDER BY created_at DESC LIMIT 1',(image_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail='Ground truth not found')
    from annotation_engine.annotation_verifier import AnnotationVerifier
    return AnnotationVerifier().verify(row['annotation_id'])


@app.post('/api/annotations/export/coco')
def api_export_coco(project_id: str = ''):
    from annotation_engine.annotation_exporter import AnnotationExporter
    path=AnnotationExporter().export_coco(project_id or None,'data/exports/phase03_coco.json')
    return {'format':'coco','file_path':path}


@app.post('/api/annotations/export/yolo')
def api_export_yolo(project_id: str = ''):
    from annotation_engine.annotation_exporter import AnnotationExporter
    path=AnnotationExporter().export_yolo(project_id or None,'data/exports/phase03_yolo')
    return {'format':'yolo','file_path':path}


@app.post('/api/annotations/export/json')
def api_export_json(project_id: str = ''):
    from annotation_engine.annotation_exporter import AnnotationExporter
    path=AnnotationExporter().export_json(project_id or None,'data/exports/phase03_annotations.json')
    return {'format':'json','file_path':path}


@app.get('/api/generation/statistics')
def api_generation_statistics():
    with connect() as conn:
        return {
            'jobs': conn.execute('SELECT COUNT(*) FROM generation_jobs').fetchone()[0],
            'images': conn.execute('SELECT COUNT(*) FROM synthetic_images').fetchone()[0],
            'valid_images': conn.execute('SELECT COUNT(*) FROM synthetic_images WHERE valid=1').fetchone()[0],
            'objects': conn.execute('SELECT COUNT(*) FROM synthetic_objects').fetchone()[0],
            'defects': conn.execute('SELECT COUNT(*) FROM synthetic_defects').fetchone()[0]
        }


class QuestionGenerateRequest(BaseModel):
    seed: int = 2026
    question_count: int = 20


@app.post('/api/questions/generate')
def api_generate_questions(image_id: str, payload: QuestionGenerateRequest = QuestionGenerateRequest()):
    from question_engine.question_generator import QuestionGenerator
    try:
        questions=QuestionGenerator().generate_for_image(image_id,payload.seed,min(payload.question_count,200))
        return {'questions':questions,'count':len(questions)}
    except ValueError as exc:
        raise HTTPException(status_code=404,detail=str(exc))


@app.post('/api/questions/batch')
def api_generate_questions_batch(seed: int = 2026, limit: int = Query(100, ge=1, le=500), question_count: int = Query(20, ge=1, le=200)):
    from question_engine.question_generator import QuestionGenerator
    return {'questions':QuestionGenerator().generate_batch(seed,limit,question_count)}


@app.get('/api/questions')
def api_questions(question_type: str = '', difficulty: str = '', status: str = '', limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    clauses=[]; params=[]
    if question_type:
        clauses.append('question_type=?'); params.append(question_type)
    if difficulty:
        clauses.append('difficulty=?'); params.append(difficulty)
    if status:
        clauses.append('status=?'); params.append(status)
    where=' WHERE '+' AND '.join(clauses) if clauses else ''
    sql=f'SELECT * FROM visual_questions{where} ORDER BY created_at DESC LIMIT ? OFFSET ?'
    params.extend([limit,offset])
    with connect() as conn:
        rows=[dict(r) for r in conn.execute(sql,params).fetchall()]
    return {'questions':rows}


@app.get('/api/questions/statistics')
def api_question_statistics():
    with connect() as conn:
        total=conn.execute('SELECT COUNT(*) FROM visual_questions').fetchone()[0]
        validated=conn.execute("SELECT COUNT(*) FROM visual_questions WHERE status='validated'").fetchone()[0]
        invalid=conn.execute("SELECT COUNT(*) FROM visual_questions WHERE status='invalid'").fetchone()[0]
        types=[dict(r) for r in conn.execute('SELECT question_type,COUNT(*) AS count FROM visual_questions GROUP BY question_type').fetchall()]
    return {'total':total,'validated':validated,'invalid':invalid,'by_type':types}


@app.get('/api/questions/{question_id}')
def api_question(question_id: str):
    with connect() as conn:
        row=conn.execute('SELECT * FROM visual_questions WHERE id=?',(question_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404,detail='Question not found')
    return dict(row)


@app.post('/api/questions/{question_id}/validate')
def api_validate_question(question_id: str):
    from question_engine.validation_engine import QuestionValidationEngine
    return QuestionValidationEngine().validate_question(question_id)


@app.get('/api/questions/{question_id}/validation')
def api_question_validation_logs(question_id: str):
    with connect() as conn:
        rows=[dict(r) for r in conn.execute('SELECT * FROM question_validation_logs WHERE question_id=? ORDER BY checked_at DESC',(question_id,)).fetchall()]
    return {'logs':rows}


@app.post('/api/questions/export/json')
def api_export_questions_json():
    from question_engine.exporter import QuestionExporter
    path=QuestionExporter().json_export('data/exports/phase04_questions.json')
    return {'format':'json','file_path':path}


@app.post('/api/questions/export/zip')
def api_export_questions_zip():
    from question_engine.exporter import QuestionExporter
    path=QuestionExporter().zip_export('data/exports/phase04_dataset.zip')
    return {'format':'zip','file_path':path}
