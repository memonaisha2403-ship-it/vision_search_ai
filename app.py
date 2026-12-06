import streamlit as st
import pandas as pd
import json
import zipfile
import uuid
from io import BytesIO
from pathlib import Path
from PIL import Image

from config import *
from database.db import init_db, connect
from services.image_indexer import save_upload, embedding_exists, save_embedding
from services.clip_service import ClipService
from services.grounding_dino_service import GroundingDinoService
from services.annotation_service import annotate_image
from services.search_service import search
from services.synthetic_generator import generate_scenes
from services.question_generator import generate_tasks
from services.validation_engine import validate_all
from services.model_evaluator import ModelEvaluator, is_correct
from services.deep_scene_service import DeepSceneAnalyzer, annotate_object_records
from backend.services.generation_service import GenerationService
from annotation_engine.ground_truth_builder import GroundTruthBuilder
from annotation_engine.annotation_verifier import AnnotationVerifier
from annotation_engine.annotation_auditor import AnnotationAuditor
from annotation_engine.annotation_exporter import AnnotationExporter
from question_engine.question_generator import QuestionGenerator
from question_engine.validation_engine import QuestionValidationEngine
from question_engine.exporter import QuestionExporter
from services.visuforge_service import (
    SUPPORTED_FORMATS, INITIAL_FAMILIES, process_upload, search_images,
    seed_initial_families, import_zip
)
from services.object_vocabulary import normalize_query_terms

st.set_page_config(page_title='Visuforge AI', page_icon='VF', layout='wide', initial_sidebar_state='expanded')
init_db()
seed_initial_families()

st.markdown('''<style>
.stApp{background:#020B2D;color:#fff}.css-1d391kg,.css-1cypcdb{background:#07163A}
[data-testid="stSidebar"]{background:#07163A;border-right:1px solid #12305F}
[data-testid="stMetric"]{background:#0A1D48;border:1px solid #12305F;border-radius:12px;padding:12px}
.stButton>button{background:#12D9FF;color:#020B2D;border:0;font-weight:700;border-radius:8px}
h1,h2,h3{color:#fff}.small{color:#B8C5D9}
</style>''', unsafe_allow_html=True)

nav=st.sidebar.radio('Navigation',['Overview','Feature Guide','Visuforge Dashboard','Image Search','Image Gallery','Image Families','Dataset Manager','Image Details','Upload Center','Search History','Synthetic Generator','Generated Dataset','Generation History','Annotation Dashboard','Annotation Gallery','Validation Center','Export Center','Question Generator','Question Gallery','Question Validation','Question Export','Upload Images','Image Scanner','Intelligent Search','Deep Scene Analyzer','Detection Gallery','Synthetic Image Studio','Visual Task Factory','Ground Truth Validation','AI Model Evaluation','Analytics and Reports','Settings'])
st.sidebar.markdown('### Visuforge AI\n**Visual Task Factory • Phase 01-03**')

if nav=='Feature Guide':
    st.title('Visuforge Feature Guide')
    st.caption('Owner handover map for the working local prototype.')
    st.subheader('Image discovery')
    st.write('Upload images or ZIP datasets, deduplicate, organize families and datasets, inspect metadata, and search the local image collection.')
    st.subheader('Object search and scene analysis')
    st.write(f'The catalog has {VOCABULARY_COUNT:,} unique labels and multilingual aliases. Fast scans use {len(FAST_VOCABULARY)} common labels; Expanded scans use the full catalog in configured groups of {DINO_LABEL_BATCH_SIZE}.')
    st.warning(f'Expanded scan estimates {(VOCABULARY_COUNT + DINO_LABEL_BATCH_SIZE - 1) // DINO_LABEL_BATCH_SIZE} Grounding DINO prompts per image, before tiled refinement. Prefer Fast for large batches.')
    st.subheader('Synthetic images and annotations')
    st.write('Generate deterministic industrial inspection scenes and inspect generator-trusted objects, defects, bounding boxes, validation evidence, and COCO/YOLO/JSON exports.')
    st.subheader('Visual questions')
    st.write('Generate counting, localization, comparison, spatial and multi-object questions. Reference answers are calculated independently from verified annotation geometry.')
    st.subheader('Local launch')
    st.code('.venv/bin/python -m pytest -q\n.venv/bin/streamlit run app.py\n.venv/bin/uvicorn api:app --app-dir . --host 127.0.0.1 --port 8000')
    st.caption('Read OWNER_HANDOVER.md for clean setup, deployment boundaries, test evidence, and known limitations.')

elif nav=='Overview':
    st.title('Visuforge AI')
    st.markdown('Real image search and a reproducible visual reasoning benchmark.')
    c1,c2,c3,c4=st.columns(4)
    with connect() as conn:
        counts={t:conn.execute(f'Select Count(*) from {t}').fetchone()[0] for t in ['images','detections','synthetic_scenes','visual_tasks']}
    c1.metric('Uploaded images',counts['images']); c2.metric('Detections',counts['detections'])
    c3.metric('Synthetic scenes',counts['synthetic_scenes']); c4.metric('Visual tasks',counts['visual_tasks'])
    st.info('Workflow: upload and scan images → search semantically and by detected objects → generate synthetic scenes and independently verify visual tasks.')

elif nav=='Visuforge Dashboard':
    st.title('Visuforge AI')
    st.caption('Phase 01 • Image discovery and dataset preparation')
    with connect() as conn:
        image_count=conn.execute('SELECT COUNT(*) FROM images').fetchone()[0]
        family_count=conn.execute('SELECT COUNT(*) FROM image_families').fetchone()[0]
        dataset_count=conn.execute('SELECT COUNT(*) FROM datasets').fetchone()[0]
        duplicate_count=conn.execute("SELECT COUNT(*) FROM images WHERE quality_status='duplicate'").fetchone()[0]
        recent=conn.execute('SELECT filename,format,width,height,created_at,image_path,preview_path FROM images ORDER BY created_at DESC LIMIT 8').fetchall()
    c1,c2,c3,c4=st.columns(4)
    c1.metric('Images',image_count); c2.metric('Families',family_count); c3.metric('Datasets',dataset_count); c4.metric('Recent jobs',duplicate_count)
    st.subheader('Latest indexed images')
    if recent:
        cols=st.columns(4)
        for i,row in enumerate(recent):
            with cols[i%4]:
                preview=row['preview_path'] if row['preview_path'] else row['image_path']
                if preview and Path(preview).exists(): st.image(preview,use_container_width=True,caption=row['filename'])
                st.caption(f'{row["width"]} × {row["height"]} • {row["format"] or "unknown"}')
    else:
        st.info('No local images have been uploaded yet.')

elif nav=='Image Search':
    st.title('Image Search')
    c1,c2,c3=st.columns([3,1,1])
    query=c1.text_input('Search images','',placeholder='Keyword, filename, tag or source')
    sort=c2.selectbox('Sort',['relevance','newest','oldest','largest','name'])
    format_filter=c3.selectbox('Format',['','jpg','jpeg','png','webp'])
    f1,f2,f3,f4=st.columns(4)
    with connect() as conn:
        families=conn.execute('SELECT id,name FROM image_families ORDER BY name').fetchall()
        datasets=conn.execute('SELECT id,name FROM datasets ORDER BY name').fetchall()
    family=f1.selectbox('Family',['']+[r['name'] for r in families])
    dataset=f2.selectbox('Dataset',['']+[r['name'] for r in datasets])
    source=f3.selectbox('Source',['','local','zip','external'])
    license_filter=f4.selectbox('License',['','unknown','permitted','restricted','public-domain','licensed'])
    family_id=next((r['id'] for r in families if r['name']==family), '')
    dataset_id=next((r['id'] for r in datasets if r['name']==dataset), '')
    if st.button('Search'):
        st.session_state.visuforge_search={'query':query,'family_id':family_id,'dataset_id':dataset_id,'format_filter':format_filter,'source':source,'license_status':license_filter,'sort':sort}
        if query:
            with connect() as conn:
                conn.execute('INSERT INTO search_history(query,filters_json,result_count) VALUES(?,?,0)',(query,json.dumps(st.session_state.visuforge_search)))
    criteria=st.session_state.get('visuforge_search',{})
    rows=search_images(
        query=criteria.get('query',''), family_id=criteria.get('family_id',''), dataset_id=criteria.get('dataset_id',''),
        format_filter=criteria.get('format_filter',''), source=criteria.get('source',''), license_status=criteria.get('license_status',''),
        sort=criteria.get('sort','relevance'), limit=100
    )
    st.caption(f'{len(rows)} image(s)')
    with connect() as conn:
        conn.execute('UPDATE search_history SET result_count=? WHERE id=(SELECT MAX(id) FROM search_history)',(len(rows),))
    cols=st.columns(4)
    for i,row in enumerate(rows):
        with cols[i%4]:
            preview=row['preview_path'] if row.get('preview_path') else row['image_path']
            if preview and Path(preview).exists(): st.image(preview,use_container_width=True,caption=row['filename'])
            st.caption(f'{row["width"]} × {row["height"]} • {row["format"] or "unknown"}')

elif nav=='Image Gallery':
    st.title('Image Gallery')
    view=st.segmented_control('View',['Grid','List'],default='Grid')
    rows=search_images(limit=200)
    if not rows:
        st.info('Upload images to populate the gallery.')
    elif view=='Grid':
        cols=st.columns(4)
        for i,row in enumerate(rows):
            with cols[i%4]:
                preview=row['preview_path'] if row.get('preview_path') else row['image_path']
                if preview and Path(preview).exists(): st.image(preview,use_container_width=True,caption=row['filename'])
    else:
        st.dataframe([{k:r[k] for k in ('id','filename','width','height','format','size_bytes','license_status','quality_status','created_at')} for r in rows],use_container_width=True)

elif nav=='Image Families':
    st.title('Image Families')
    with st.expander('Create family',expanded=False):
        name=st.text_input('Family name')
        description=st.text_area('Description')
        tags=st.text_input('Tags (comma separated)')
        if st.button('Create family'):
            if not name.strip(): st.warning('Enter a family name.')
            else:
                with connect() as conn:
                    conn.execute('INSERT OR IGNORE INTO image_families(id,name,description,tags) VALUES(?,?,?,?)',(str(uuid.uuid4()),name.strip(),description.strip(),json.dumps([v.strip() for v in tags.split(',') if v.strip()])))
                st.success('Family created.')
    with connect() as conn:
        families=conn.execute('SELECT f.*,COUNT(i.id) image_count FROM image_families f LEFT JOIN images i ON i.family_id=f.id GROUP BY f.id ORDER BY f.name').fetchall()
    for family in families:
        c1,c2,c3=st.columns([3,1,1])
        c1.write(f"**{family['name']}** — {family['image_count']} image(s)")
        new_name=c2.text_input('Rename family',key=f'rename_value_{family["id"]}',label_visibility='collapsed')
        if c2.button('Rename',key=f'rename_{family["id"]}'):
            if new_name.strip():
                with connect() as conn:
                    conn.execute('UPDATE image_families SET name=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(new_name.strip(),family['id']))
                st.rerun()
        if c3.button('Delete',key=f'del_family_{family["id"]}'):
            with connect() as conn:
                conn.execute('UPDATE images SET family_id=NULL WHERE family_id=?',(family['id'],))
                conn.execute('DELETE FROM image_families WHERE id=?',(family['id'],))
            st.rerun()

elif nav=='Dataset Manager':
    st.title('Dataset Manager')
    c1,c2=st.columns([1,1])
    with c1:
        name=c1.text_input('Dataset name')
        description=c1.text_area('Dataset description')
        if c1.button('Create dataset'):
            if name.strip():
                with connect() as conn:
                    conn.execute('INSERT INTO datasets(id,name,description) VALUES(?,?,?)',(str(uuid.uuid4()),name.strip(),description.strip()))
                st.success('Dataset created.')
    with connect() as conn:
        datasets=conn.execute('SELECT d.*,COUNT(di.image_id) image_count FROM datasets d LEFT JOIN dataset_images di ON di.dataset_id=d.id GROUP BY d.id ORDER BY d.created_at DESC').fetchall()
    st.subheader('Datasets')
    for dataset in datasets:
        with st.expander(f"{dataset['name']} — {dataset['image_count']} images"):
            st.write(dataset['description'] or 'No description')
            selected=[r['id'] for r in search_images(dataset_id=dataset['id'],limit=1000)]
            st.caption(f'Dataset ID: {dataset["id"]}')
            if st.button('Delete dataset',key=f'del_dataset_{dataset["id"]}'):
                with connect() as conn:
                    conn.execute('DELETE FROM datasets WHERE id=?',(dataset['id'],))
                st.rerun()
            if st.button('Export dataset JSON',key=f'export_dataset_{dataset["id"]}'):
                rows=search_images(dataset_id=dataset['id'],limit=1000)
                st.download_button('Download export',json.dumps(rows,indent=2,default=str),f'{dataset["name"]}.json','application/json',key=f'download_dataset_{dataset["id"]}')

elif nav=='Image Details':
    st.title('Image Details')
    rows=search_images(limit=1000)
    if not rows:
        st.info('No indexed images.')
    else:
        selected=st.selectbox('Image',[f'{r["filename"]} — {r["id"][:8]}' for r in rows])
        row=rows[[f'{r["filename"]} — {r["id"][:8]}'.strip() for r in rows].index(selected)]
        c1,c2=st.columns([2,1])
        with c1:
            preview=row['preview_path'] if row.get('preview_path') else row['image_path']
            if preview and Path(preview).exists(): st.image(preview,use_container_width=True)
        with c2:
            st.write(f"**ID:** `{row['id']}`")
            st.write(f"**Filename:** {row['filename']}")
            st.write(f"**Dimensions:** {row['width']} × {row['height']}")
            st.write(f"**Format:** {row['format']}")
            st.write(f"**File size:** {row['size_bytes']} bytes")
            st.write(f"**Source:** {row['source_type']}")
            st.write(f"**License:** {row['license_status']}")
            st.write(f"**SHA-256:** `{row['sha256'] or 'pending'}`")
        with connect() as conn:
            tags=[r['tag'] for r in conn.execute('SELECT tag FROM image_tags WHERE image_id=?',(row['id'],)).fetchall()]
        tag_text=st.text_input('Tags (comma separated)',', '.join(tags))
        if st.button('Save tags'):
            with connect() as conn:
                conn.execute('DELETE FROM image_tags WHERE image_id=?',(row['id'],))
                for tag in [v.strip() for v in tag_text.split(',') if v.strip()]:
                    conn.execute('INSERT OR IGNORE INTO image_tags(image_id,tag) VALUES(?,?)',(row['id'],tag))
            st.success('Tags saved.')
        with connect() as conn:
            families=conn.execute('SELECT id,name FROM image_families ORDER BY name').fetchall()
            datasets=conn.execute('SELECT id,name FROM datasets ORDER BY name').fetchall()
        family_name=st.selectbox('Image family',['']+[r['name'] for r in families],index=0)
        dataset_name=st.selectbox('Dataset',['']+[r['name'] for r in datasets],index=0)
        if st.button('Save assignment'):
            family_id=next((r['id'] for r in families if r['name']==family_name),'')
            dataset_id=next((r['id'] for r in datasets if r['name']==dataset_name),'')
            with connect() as conn:
                conn.execute('UPDATE images SET family_id=?,dataset_id=? WHERE id=?',(family_id or None,dataset_id or None,row['id']))
                if dataset_id:
                    conn.execute('INSERT OR IGNORE INTO dataset_images(dataset_id,image_id) VALUES(?,?)',(dataset_id,row['id']))
            st.success('Assignment saved.')
        if st.button('Delete image'):
            with connect() as conn:
                conn.execute('DELETE FROM image_tags WHERE image_id=?',(row['id'],))
                conn.execute('DELETE FROM dataset_images WHERE image_id=?',(row['id'],))
                conn.execute('DELETE FROM images WHERE id=?',(row['id'],))
            st.success('Image record deleted. Original file was retained for safety.')
            st.rerun()

elif nav=='Upload Center':
    st.title('Upload Center')
    c1,c2=st.columns(2)
    with connect() as conn:
        families=conn.execute('SELECT id,name FROM image_families ORDER BY name').fetchall()
        datasets=conn.execute('SELECT id,name FROM datasets ORDER BY name').fetchall()
    family=c1.selectbox('Assign family',['']+[r['name'] for r in families])
    dataset=c2.selectbox('Assign dataset',['']+[r['name'] for r in datasets])
    family_id=next((r['id'] for r in families if r['name']==family),'')
    dataset_id=next((r['id'] for r in datasets if r['name']==dataset),'')
    attribution=st.text_input('Source attribution')
    license_status=st.selectbox('License status',['unknown','permitted','licensed','public-domain','restricted'])
    upload_mode=st.tabs(['Files','ZIP dataset'])
    with upload_mode[0]:
        uploaded=st.file_uploader('Upload JPG, JPEG, PNG or WEBP',type=['jpg','jpeg','png','webp'],accept_multiple_files=True,key='visuforge_files')
        if st.button('Process uploads'):
            imported=duplicates=rejected=0
            for file in uploaded or []:
                try:
                    result=process_upload(file,family_id=family_id or None,dataset_id=dataset_id or None,attribution=attribution,license_status=license_status)
                    if result['duplicate']: duplicates+=1
                    else: imported+=1
                except Exception as exc:
                    rejected+=1
                    st.warning(f'{file.name}: {exc}')
            st.success(f'Imported {imported} • Duplicates {duplicates} • Rejected {rejected}')
    with upload_mode[1]:
        zip_file=st.file_uploader('Import ZIP',type=['zip'],key='visuforge_zip')
        if st.button('Import ZIP'):
            if not zip_file: st.warning('Choose a ZIP file.')
            else:
                result=import_zip(zip_file,family_id=family_id or None,dataset_id=dataset_id or None)
                st.success(f"Imported {len(result['imported'])} • Duplicates {len(result['duplicates'])} • Rejected {len(result['rejected'])}")
                if result['rejected']: st.dataframe(result['rejected'],use_container_width=True)

elif nav=='Search History':
    st.title('Search History')
    with connect() as conn:
        history=conn.execute('SELECT * FROM search_history ORDER BY created_at DESC LIMIT 100').fetchall()
    st.dataframe([dict(r) for r in history],use_container_width=True)

elif nav=='Synthetic Generator':
    st.title('Synthetic Image Generator')
    st.caption('Industrial quality inspection • Actual procedural output and independent ground truth')

    c1,c2,c3=st.columns(3)
    difficulty=c1.selectbox('Difficulty',['easy','medium','hard'])
    resolution=c2.selectbox('Resolution',['256x256','512x512','1024x1024','custom'])
    image_format=c3.selectbox('Image format',['png','jpeg','webp'])

    if resolution=='256x256': width=height=256
    elif resolution=='512x512': width=height=512
    elif resolution=='1024x1024': width=height=1024
    else:
        c4,c5=st.columns(2)
        width=c4.number_input('Width',128,2048,512)
        height=c5.number_input('Height',128,2048,512)

    t1,t2,t3=st.columns(3)
    environment=t1.selectbox('Environment',['industrial','neutral','metallic','laboratory','workbench'])
    normal_only=t2.checkbox('Normal images only')
    count=t3.number_input('Batch count',1,500,10)

    a1,a2=st.columns(2)
    object_count=a1.number_input('Object count (0 = difficulty default)',0,20,0)
    defect_count=a2.number_input('Defect count (0 = difficulty default)',0,20,0)
    seed=st.number_input('Random seed',0,2147483647,2026)

    config={
        'family_name':'Industrial Quality Inspection','family_id':'industrial-quality-inspection',
        'difficulty':difficulty,'width':int(width),'height':int(height),'image_format':image_format,
        'environment':environment,'normal_only':normal_only,'object_count':int(object_count) if object_count else None,
        'defect_count':int(defect_count) if defect_count else None,'variation':None
    }

    service=GenerationService()
    preview_col,batch_col=st.columns(2)
    if preview_col.button('Generate preview',use_container_width=True):
        try:
            preview=service.create_preview(int(seed),config)
            st.session_state.phase02_preview=preview
            st.success(f"Preview generated with {len(preview['objects'])} objects and {len(preview['defects'])} defects.")
        except Exception as exc:
            st.error(str(exc))

    if 'phase02_preview' in st.session_state:
        preview=st.session_state.phase02_preview
        st.image(preview['image_path'],caption=f"Seed {seed} • {len(preview['objects'])} objects • {len(preview['defects'])} defects",use_container_width=True)

    if batch_col.button('Start batch generation',use_container_width=True):
        try:
            job=service.create_job(int(count),int(seed),f'Industrial batch {int(seed)}',config)
            st.session_state.phase02_active_job=job['id']
            st.success(f"Job {job['id'][:8]} started.")
        except Exception as exc:
            st.error(str(exc))

    active_job=st.session_state.get('phase02_active_job')
    if active_job:
        job=service.get_job(active_job)
        if job:
            st.subheader('Generation Progress')
            st.progress(float(job['progress']),text=f"{job['completed_count']} completed • {job['failed_count']} failed • {job['status']}")
            if st.button('Cancel active job'):
                service.cancel_job(active_job)
            if st.button('Refresh status'):
                st.rerun()

elif nav=='Generated Dataset':
    st.title('Generated Dataset Gallery')
    service=GenerationService()
    rows=service.list_synthetic_images(limit=300)
    if not rows:
        st.info('Generate synthetic images to populate this gallery.')
    else:
        st.caption(f'{len(rows)} generated image(s)')
        cols=st.columns(4)
        for i,row in enumerate(rows):
            with cols[i%4]:
                st.image(row['image_path'],use_container_width=True,caption=f"{row['id'][:8]} • seed {row['seed']}")
                if st.button('View annotations',key=f'phase2_ann_{row["id"]}'):
                    st.session_state.phase2_selected_annotation=row['id']
        selected=st.session_state.get('phase2_selected_annotation')
        if selected:
            selected_row=service.get_synthetic_image(selected)
            st.subheader('Annotation Viewer')
            st.json(json.loads(selected_row['ground_truth_json']))

    if st.button('Export complete Phase 02 ZIP'):
        try:
            export_path=service.export_zip()
            with open(export_path,'rb') as file:
                st.download_button('Download Phase 02 dataset ZIP',file,Path(export_path).name,'application/zip')
        except Exception as exc:
            st.error(str(exc))

elif nav=='Generation History':
    st.title('Generation History')
    service=GenerationService()
    jobs=service.list_jobs(limit=200)
    if not jobs:
        st.info('No generation jobs yet.')
    else:
        st.dataframe([{k:r[k] for k in ('id','name','status','seed','count','completed_count','failed_count','progress','created_at','completed_at')} for r in jobs],use_container_width=True)

elif nav=='Annotation Dashboard':
    st.title('Annotation Dashboard')
    service=GenerationService()
    images=service.list_synthetic_images(limit=300)
    if not images:
        st.info('Generate synthetic images before creating annotations.')
    else:
        selected_label=st.selectbox('Synthetic image',[f'{r["id"][:8]} • seed {r["seed"]}' for r in images])
        selected=images[[f'{r["id"][:8]} • seed {r["seed"]}' for r in images].index(selected_label)]
        c1,c2,c3=st.columns(3)
        c1.metric('Objects',len([r for r in json.loads(selected['ground_truth_json']).get('objects',[]) ]))
        c2.metric('Defects',len([r for r in json.loads(selected['ground_truth_json']).get('defects',[]) ]))
        c3.metric('Image size',f'{selected["width"]} × {selected["height"]}')
        if st.button('Generate ground-truth annotations'):
            try:
                result=GroundTruthBuilder().generate(selected['id'])
                st.session_state.phase03_annotation=result['id']
                st.success('Trusted generator annotations created and saved for review.')
            except Exception as exc:
                st.error(str(exc))

elif nav=='Annotation Gallery':
    st.title('Image Annotation Gallery')
    with connect() as conn:
        annotations=conn.execute('SELECT * FROM annotations ORDER BY created_at DESC').fetchall()
    if not annotations:
        st.info('No annotation records yet. Use Annotation Dashboard to generate them.')
    else:
        cols=st.columns(3)
        for i,row in enumerate(annotations):
            with cols[i%3]:
                image=GenerationService().get_synthetic_image(row['image_id'])
                if image:
                    st.image(image['image_path'],use_container_width=True,caption=f'{row["status"]} • {row["id"][:8]}')
                    if st.button('View annotation',key=f'view_ann_{row["id"]}'):
                        st.session_state.phase03_annotation=row['id']
        selected=st.session_state.get('phase03_annotation')
        if selected:
            detail=GroundTruthBuilder().get(selected)
            if detail:
                st.subheader('Annotation Detail')
                st.json(detail)
                if st.button('Run verification'):
                    result=AnnotationVerifier().verify(selected)
                    st.json(result)

elif nav=='Validation Center':
    st.title('Validation Center')
    with connect() as conn:
        runs=conn.execute('SELECT * FROM annotation_validation_runs ORDER BY created_at DESC LIMIT 200').fetchall()
    if not runs:
        st.info('No validation runs yet.')
    else:
        st.dataframe([{k:r[k] for k in ('id','annotation_id','image_id','status','structurally_valid','geometrically_valid','provenance_valid','referential_valid','created_at')} for r in runs],use_container_width=True)
        selected=st.selectbox('Validation run',[r['id'] for r in runs])
        with connect() as conn:
            errors=conn.execute('SELECT * FROM annotation_validation_errors WHERE run_id=?',(selected,)).fetchall()
        st.dataframe([dict(r) for r in errors],use_container_width=True)

elif nav=='Export Center':
    st.title('Export Center')
    exporter=AnnotationExporter()
    c1,c2,c3=st.columns(3)
    if c1.button('Export JSON'):
        path=exporter.export_json(output_path='data/exports/phase03_annotations.json')
        st.success(Path(path).name)
    if c2.button('Export COCO'):
        path=exporter.export_coco(output_path='data/exports/phase03_coco.json')
        st.success(Path(path).name)
    if c3.button('Export YOLO'):
        path=exporter.export_yolo(output_path='data/exports/phase03_yolo')
        st.success('phase03_yolo')

elif nav=='Question Generator':
    st.title('Visual Question Generator')
    st.caption('Independent answers computed from Phase 02/03 object metadata.')
    service=GenerationService()
    images=service.list_synthetic_images(limit=300)
    if not images:
        st.info('Generate synthetic images and annotations before creating questions.')
    else:
        labels=[f'{r["id"][:8]} • seed {r["seed"]}' for r in images]
        selected=st.selectbox('Synthetic image',labels)
        image_id=images[labels.index(selected)]['id']
        c1,c2=st.columns(2)
        seed=c1.number_input('Question seed',0,2147483647,2026)
        count=c2.number_input('Question count',1,200,20)
        if st.button('Generate visual questions'):
            try:
                questions=QuestionGenerator().generate_for_image(image_id,int(seed),int(count))
                st.success(f'Generated or reused {len(questions)} questions.')
            except Exception as exc:
                st.error(str(exc))

elif nav=='Question Gallery':
    st.title('Visual Question Gallery')
    with connect() as conn:
        rows=conn.execute('SELECT * FROM visual_questions ORDER BY created_at DESC LIMIT 300').fetchall()
    if not rows:
        st.info('No questions have been generated yet.')
    else:
        type_filter=st.selectbox('Question type',['All','counting','localization','comparison','spatial','multi_object'])
        visible=rows if type_filter=='All' else [r for r in rows if r['question_type']==type_filter]
        for row in visible:
            with st.expander(f"{row['question_type']} • {row['difficulty']} • {row['question_text']}"):
                st.write(f"**Answer:** {row['reference_answer']}")
                st.write(f"**Status:** {row['status']}")
                st.write(f"**Seed:** {row['seed']}")
                st.write(f"**Provenance:** {row['provenance']}")
                evidence=json.loads(row['evidence_json'])
                st.json(evidence)

elif nav=='Question Validation':
    st.title('Question Validation')
    if st.button('Validate all questions'):
        reports=QuestionValidationEngine().validate_all()
        valid=sum(r['valid'] for r in reports)
        st.metric('Validated questions',f'{valid}/{len(reports)}')
        st.dataframe(reports,use_container_width=True)
    with connect() as conn:
        logs=conn.execute('SELECT * FROM question_validation_logs ORDER BY checked_at DESC LIMIT 300').fetchall()
    if logs:
        st.subheader('Validation History')
        st.dataframe([dict(r) for r in logs],use_container_width=True)

elif nav=='Question Export':
    st.title('Question Dataset Export')
    exporter=QuestionExporter()
    c1,c2=st.columns(2)
    if c1.button('Export JSON'):
        path=exporter.json_export('data/exports/phase04_questions.json')
        with open(path,'rb') as file:
            st.download_button('Download JSON',file,Path(path).name,'application/json')
    if c2.button('Export Dataset ZIP'):
        path=exporter.zip_export('data/exports/phase04_dataset.zip')
        with open(path,'rb') as file:
            st.download_button('Download ZIP',file,Path(path).name,'application/zip')

elif nav=='Upload Images':
    st.title('Upload Images')
    uploaded=st.file_uploader('Upload JPG, JPEG, PNG or WEBP',type=['jpg','jpeg','png','webp'],accept_multiple_files=True)
    if uploaded:
        st.caption(f'{len(uploaded)} file(s) selected • Maximum {MAX_UPLOAD_IMAGES} • {MAX_UPLOAD_SIZE_MB} MB each')
        if st.button('Save uploads'):
            if len(uploaded)>MAX_UPLOAD_IMAGES: st.error(f'Maximum {MAX_UPLOAD_IMAGES} images per batch.')
            else:
                ok=0
                for f in uploaded:
                    try:
                        save_upload(f,MAX_UPLOAD_SIZE_MB); ok+=1
                    except Exception as exc: st.warning(str(exc))
                st.success(f'Saved {ok} image(s).')

elif nav=='Image Scanner':
    st.title('Image Scanner')
    profile=st.radio('Detection vocabulary',[f'Fast ({len(FAST_VOCABULARY)} labels)',f'Expanded ({VOCABULARY_COUNT:,} labels)'],horizontal=True)
    batch=st.slider('Image batch size',1,20,5)
    labels=list(FAST_VOCABULARY if profile.startswith('Fast') else CANDIDATE_VOCABULARY)
    st.caption(f'{len(labels):,} distinct candidate labels. Grounding DINO processes up to {DINO_LABEL_BATCH_SIZE} labels per inference prompt.')
    if profile.startswith('Expanded'):
        st.warning(f'Expanded mode requires about {(len(labels)+11)//12} model passes per image before any multi-scale scan. Use it for selected images or run time may be substantial.')
    with st.expander('Customize candidate labels'):
        vocab=st.text_area('Comma-separated labels',', '.join(labels[:200]),height=100)
        if st.button('Use custom labels'):
            labels=list(dict.fromkeys(label.strip().lower() for label in vocab.split(',') if label.strip()))
            st.session_state.custom_detection_labels=labels
        if st.button('Reset to selected profile'):
            st.session_state.pop('custom_detection_labels',None)
            st.rerun()
    labels=st.session_state.get('custom_detection_labels',labels)
    st.caption(f'Active scan set: {len(labels):,} labels.')
    if st.button('Scan pending images'):
        with connect() as conn:
            rows=conn.execute("SELECT * FROM images WHERE scan_status!='scanned' LIMIT ?",(batch,)).fetchall()
        if not rows: st.info('No pending images. Upload more images or use clear index to rescan.')
        else:
            prog=st.progress(0); status=st.empty()
            clip=ClipService(); dino=GroundingDinoService()
            try:
                clip.load(); dino.load()
            except Exception as exc:
                st.error(str(exc)); st.stop()
            for i,row in enumerate(rows):
                status.text(f'Scanning {row["filename"]} ({i+1}/{len(rows)})')
                try:
                    img=Image.open(row['image_path']).convert('RGB')
                    if not embedding_exists(row['id']): save_embedding(row['id'],clip.image_embedding(img))
                    dets=dino.detect(img,labels,0.25,progress=lambda fraction: status.text(f'Scanning {row["filename"]}: label batches {fraction:.0%}'))
                    with connect() as conn:
                        conn.execute('DELETE FROM detections WHERE image_id=?',(row['id'],))
                        conn.execute('DELETE FROM object_records WHERE image_id=?',(row['id'],))
                        for d in dets:
                            conn.execute('INSERT INTO detections(image_id,label,confidence,x1,y1,x2,y2,model) VALUES(?,?,?,?,?,?,?,?)',(row['id'],d['label'],d['confidence'],*d['bbox'],'grounding-dino-tiny'))
                            x1,y1,x2,y2=d['bbox']; cx=(x1+x2)/2; cy=(y1+y2)/2
                            conn.execute('''INSERT INTO object_records (image_id,object_id,object_name,canonical_label,synonyms,bbox_x1,bbox_y1,bbox_x2,bbox_y2,center_x,center_y,width,height,confidence,color,attributes_json,visibility,scene_region,detection_method,detection_model) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(row['id'],f'{row["id"]}_{uuid.uuid4().hex[:10]}',d['label'],d['label'].lower(),json.dumps([d['label'].lower()]),x1,y1,x2,y2,cx,cy,x2-x1,y2-y1,d['confidence'],'unknown',json.dumps({'visibility':'visible'}),'visible','unknown','whole-image','grounding-dino-tiny'))
                        annotated=annotate_image(row['image_path'],dets,f'{row["id"]}_annotated.jpg')
                        conn.execute("UPDATE images SET status='scanned',scan_status='scanned',error='' WHERE id=?",(row['id'],))
                except Exception as exc:
                    with connect() as conn: conn.execute("UPDATE images SET scan_status='error',error=? WHERE id=?",(str(exc),row['id']))
                    st.warning(f'{row["filename"]}: {exc}')
                prog.progress((i+1)/len(rows))
            st.success('Scan complete.')

elif nav=='Intelligent Search':
    st.title('Vision Chat')
    st.caption('Upload images, scan them automatically, and ask natural-language questions.')

    if 'chat_messages' not in st.session_state:
        st.session_state.chat_messages=[{'role':'assistant','content':'Hello! Upload images, then ask me to find an object.'}]

    threshold=st.slider('Detection confidence threshold',0.05,0.95,0.25,0.05)
    with st.container(border=True):
        uploaded=st.file_uploader('Add images to this chat',type=['jpg','jpeg','png','webp'],accept_multiple_files=True,key='chat_uploader')
        upload_col,status_col=st.columns([1,3])
        with upload_col:
            scan_now=st.button('Upload & Scan',use_container_width=True)
        with status_col:
            with connect() as conn:
                total=conn.execute('SELECT COUNT(*) FROM images').fetchone()[0]
                scanned=conn.execute("SELECT COUNT(*) FROM images WHERE scan_status='scanned'").fetchone()[0]
                pending=conn.execute("SELECT COUNT(*) FROM images WHERE scan_status!='scanned'").fetchone()[0]
            st.caption(f'Library: {total} • Scanned: {scanned} • Pending/Error: {pending}')

    if scan_now:
        if not uploaded:
            st.warning('Choose one or more images before uploading.')
        elif len(uploaded)>MAX_UPLOAD_IMAGES:
            st.error(f'Maximum {MAX_UPLOAD_IMAGES} images per batch.')
        else:
            saved=[]
            for f in uploaded:
                try:
                    image_id,path=save_upload(f,MAX_UPLOAD_SIZE_MB)
                    saved.append((image_id,path,f.name))
                except Exception as exc:
                    st.warning(f'{f.name}: {exc}')
            if saved:
                prog=st.progress(0)
                clip=ClipService(); dino=GroundingDinoService()
                try:
                    clip.load(); dino.load()
                except Exception as exc:
                    st.error(str(exc))
                else:
                    for i,(image_id,path,filename) in enumerate(saved):
                        prog.progress((i+1)/len(saved),text=f'Scanning {filename}')
                        try:
                            img=Image.open(path).convert('RGB')
                            if not embedding_exists(image_id):
                                save_embedding(image_id,clip.image_embedding(img))
                            dets=dino.detect(img,FAST_VOCABULARY,threshold,progress=lambda fraction: prog.progress((i+fraction)/len(saved),text=f'Scanning {filename}: labels {fraction:.0%}'))
                            with connect() as conn:
                                conn.execute('DELETE FROM detections WHERE image_id=?',(image_id,))
                                conn.execute('DELETE FROM object_records WHERE image_id=?',(image_id,))
                                for d in dets:
                                    conn.execute('INSERT INTO detections(image_id,label,confidence,x1,y1,x2,y2,model) VALUES(?,?,?,?,?,?,?,?)',(image_id,d['label'],d['confidence'],*d['bbox'],'grounding-dino-tiny'))
                                    x1,y1,x2,y2=d['bbox']; cx=(x1+x2)/2; cy=(y1+y2)/2
                                    conn.execute('''INSERT INTO object_records (image_id,object_id,object_name,canonical_label,synonyms,bbox_x1,bbox_y1,bbox_x2,bbox_y2,center_x,center_y,width,height,confidence,color,attributes_json,visibility,scene_region,detection_method,detection_model) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(image_id,f'{image_id}_{uuid.uuid4().hex[:10]}',d['label'],d['label'].lower(),json.dumps([d['label'].lower()]),x1,y1,x2,y2,cx,cy,x2-x1,y2-y1,d['confidence'],'unknown',json.dumps({'visibility':'visible'}),'visible','unknown','whole-image','grounding-dino-tiny'))
                                annotate_image(path,dets,f'{image_id}_annotated.jpg')
                                conn.execute("UPDATE images SET status='scanned',scan_status='scanned',error='' WHERE id=?",(image_id,))
                        except Exception as exc:
                            with connect() as conn:
                                conn.execute("UPDATE images SET scan_status='error',error=? WHERE id=?",(str(exc),image_id))
                            st.warning(f'{filename}: {exc}')
                    st.success(f'{len(saved)} image(s) uploaded and scanned.')

    for message in st.session_state.chat_messages:
        with st.chat_message(message['role']):
            st.markdown(message['content'])

    prompt=st.chat_input('Ask about the uploaded images…')
    if prompt:
        st.session_state.chat_messages.append({'role':'user','content':prompt})
        with st.chat_message('user'):
            st.markdown(prompt)
        with st.chat_message('assistant'):
            try:
                results=search(prompt,threshold)
            except Exception as exc:
                results=[]
                st.error(str(exc))
            if not results:
                with connect() as conn:
                    uploaded_count=conn.execute('SELECT COUNT(*) FROM images').fetchone()[0]
                    scanned_count=conn.execute("SELECT COUNT(*) FROM images WHERE scan_status='scanned'").fetchone()[0]
                if uploaded_count == 0:
                    answer='No images are available yet. Upload images, then use **Upload & Scan**.'
                elif scanned_count == 0:
                    answer='Images are uploaded but not scanned. Use **Upload & Scan** before searching.'
                else:
                    answer='No indexed embeddings are available. Rescan the uploaded images using **Upload & Scan**, then try again.'
                st.markdown(answer)
            else:
                answer=f'I found **{len(results)}** matching image(s).'
                st.markdown(answer)
                csv_rows=[]
                for r in results:
                    dets=[{'label':d['label'],'confidence':d['confidence'],'bbox':[d['x1'],d['y1'],d['x2'],d['y2']]} for d in r['detections']]
                    preview=annotate_image(r['image']['image_path'],dets,f"chat_{r['image']['id']}.jpg")
                    c1,c2=st.columns([1,2])
                    with c1:
                        st.image(preview,width='stretch')
                    with c2:
                        st.markdown(f"**{r['image']['filename']}**")
                        st.caption(f"CLIP similarity: {r['score']:.3f} • Detection evidence: {len(dets)}")
                        evidence=', '.join(f"{d['label']} ({d['confidence']:.2f})" for d in dets[:8])
                        if r.get('detected_match'):
                            st.caption(evidence or 'Detected object evidence found')
                        else:
                            fallback_text='Semantic CLIP match; exact object evidence was weak'
                            st.caption((evidence + ' • ' + fallback_text) if evidence else fallback_text)
                        with open(preview,'rb') as f:
                            st.download_button('Download',f,file_name=Path(preview).name,key='chat_'+r['image']['id'])
                    csv_rows.append({'filename':r['image']['filename'],'score':r['score'],'detections':json.dumps(dets)})
                st.download_button('Export CSV',pd.DataFrame(csv_rows).to_csv(index=False),'vision_chat_results.csv','text/csv',key='chat_csv')
        st.session_state.chat_messages.append({'role':'assistant','content':answer})

elif nav=='Deep Scene Analyzer':
    st.title('Deep Scene Analyzer')
    st.caption('Analyze an entire photograph for independent object instances, then search and highlight exact locations.')

    scan_profile=st.radio('Scene vocabulary profile',[f'Fast ({len(FAST_VOCABULARY)} labels)',f'Expanded ({VOCABULARY_COUNT:,} labels)'],horizontal=True,key='deep_vocab_profile')
    scene_labels=list(FAST_VOCABULARY if scan_profile.startswith('Fast') else CANDIDATE_VOCABULARY)
    if scan_profile.startswith('Expanded'):
        st.warning(f'Expanded scan runs about {(len(scene_labels)+11)//12} detector prompts per image per scale. Begin with one image; full multi-scale runs can be slow on CPU.')

    uploaded=st.file_uploader('Upload photograph',type=['jpg','jpeg','png','webp'],accept_multiple_files=True,key='deep_uploader')
    if st.button('Upload selected images'):
        if not uploaded:
            st.warning('Choose at least one photograph.')
        else:
            saved=0
            for file in uploaded:
                try:
                    image_id,path=save_upload(file,MAX_UPLOAD_SIZE_MB)
                    saved += 1
                    progress_bar=st.progress(0)
                    progress_text=st.empty()
                    def update(progress,value):
                        progress_bar.progress(progress,text=value)
                    try:
                        DeepSceneAnalyzer().analyze(image_id,detailed=True,threshold=0.20,progress=update,vocabulary=scene_labels)
                        st.caption(f'Analyzed {file.name}')
                    except Exception as exc:
                        st.warning(f'{file.name} uploaded but deep analysis needs attention: {exc}')
                except Exception as exc:
                    st.error(f'{file.name}: {exc}')
            if saved:
                st.success(f'Uploaded and analyzed {saved} photograph(s).')

    with connect() as conn:
        image_rows=conn.execute('SELECT id,filename,image_path,scan_status FROM images ORDER BY created_at DESC').fetchall()

    if not image_rows:
        st.info('Upload a photograph to begin scene analysis.')
    else:
        selected_label=st.selectbox('Select photograph',[f'{r["filename"]} — {r["id"][:8]}' for r in image_rows])
        selected_row=image_rows[[f'{r["filename"]} — {r["id"][:8]}'.strip() for r in image_rows].index(selected_label)]

        detail_col,threshold_col=st.columns([2,1])
        detailed=detail_col.toggle('Detailed multi-scale scan',value=True)
        threshold=threshold_col.slider('Detection threshold',0.05,0.60,0.20,0.05)

        if st.button('Analyze Complete Scene',use_container_width=True):
            progress_bar=st.progress(0)
            progress_text=st.empty()
            def update(progress,value):
                progress_bar.progress(progress,text=value)
            try:
                result=DeepSceneAnalyzer().analyze(selected_row['id'],detailed=detailed,threshold=threshold,progress=update,vocabulary=scene_labels)
                st.session_state.deep_last_result=result
                st.success(f"Analyzed {len(result['objects'])} detected object instances in {result['processing_seconds']} seconds.")
            except Exception as exc:
                st.error(str(exc))

        with connect() as conn:
            object_rows=conn.execute('SELECT * FROM object_records WHERE image_id=? ORDER BY confidence DESC',(selected_row['id'],)).fetchall()

        if object_rows:
            st.subheader('Scene Overview')
            categories=sorted(set(r['canonical_label'] for r in object_rows))
            m1,m2,m3,m4=st.columns(4)
            m1.metric('Detected objects',len(object_rows))
            m2.metric('Unique categories',len(categories))
            m3.metric('Highest confidence',f'{max(r["confidence"] for r in object_rows):.2f}')
            m4.metric('Image size',f'{selected_row["image_path"] and Image.open(selected_row["image_path"]).size[0]} × {Image.open(selected_row["image_path"]).size[1]}')

            with st.expander('Detected Objects List',expanded=False):
                for index,r in enumerate(object_rows,start=1):
                    st.write(f"#{index}  **{r['object_name']}**  •  {r['confidence']:.2f}  •  {r['scene_region']}")

        st.subheader('Object Search')
        query=st.text_input('What object are you looking for?','laptop',placeholder='Find black shoes, remote control, mouse and keyboard...')
        search_mode=st.segmented_control('Search scope',['Current image','Entire library'],default='Entire library')

        if st.button('Search objects',use_container_width=True):
            if not query.strip():
                st.warning('Enter an object name or description.')
            else:
                query_lower=query.lower()
                target_terms=[]
                synonyms={
                    'phone':'mobile phone','mice':'mouse','bottle':'water bottle','mug':'coffee mug',
                    'lamp':'desk lamp','mug':'cup','bag':'backpack','glasses':'eyeglasses','pc':'desktop computer'
                }
                target_terms=normalize_query_terms(query_lower)
                for alias,canonical in synonyms.items():
                    if alias in query_lower and canonical not in target_terms:
                        target_terms.append(canonical)
                if not target_terms:
                    cleaned=query_lower.replace('find','').replace('show','').replace('all','').replace('images containing','').strip(' ?,.')
                    target_terms=[cleaned]

                color_terms=[c for c in ['black','white','grey','gray','red','green','blue','yellow','mixed','transparent','metallic'] if c in query_lower]
                matches=[]

                if search_mode=='Current image':
                    image_ids=[selected_row['id']]
                else:
                    with connect() as conn:
                        image_ids=[r['id'] for r in conn.execute("SELECT id FROM images WHERE status='scanned' OR scan_status='scanned'").fetchall()]
                        if not image_ids:
                            image_ids=[r['id'] for r in image_rows]

                for image_id in image_ids:
                    with connect() as conn:
                        candidate_rows=conn.execute('SELECT * FROM object_records WHERE image_id=?',(image_id,)).fetchall()
                    image_matches=[]
                    for record in candidate_rows:
                        label=f"{record['object_name']} {record['canonical_label']} {record['synonyms'] or ''}".lower()
                        label_match=all(any(term in label for term in [target]) for target in target_terms)
                        color_match=not color_terms or any(c in str(record['color']).lower() or c in str(record['attributes_json']).lower() for c in color_terms)
                        if label_match and color_match:
                            image_matches.append(record)

                    count_match=True
                    import re
                    count_match_text=re.search(r'at least (\d+)|containing (\d+)',query_lower)
                    if count_match_text:
                        required=int(count_match_text.group(1) or count_match_text.group(2))
                        count_match=len(image_matches)>=required

                    if not image_matches and count_match:
                        continue
                    if image_matches:
                        matches.append((image_id,image_matches))

                if not matches:
                    targeted=[]
                    for image_id in ([selected_row['id']] if search_mode=='Current image' else [r['id'] for r in image_rows]):
                        try:
                            records=DeepSceneAnalyzer().targeted_search(image_id,query,threshold=threshold,detailed=detailed)
                            if records:
                                targeted.append((image_id,records))
                        except Exception as exc:
                            st.warning(f'Targeted detection could not run for image {image_id[:8]}: {exc}')
                    matches=targeted

                if not matches:
                    st.warning('Object not confidently detected. Try another description or run a detailed scan.')
                else:
                    total_matches=sum(len(records) for _,records in matches)
                    st.success(f'Found {total_matches} matching object instance(s) across {len(matches)} image(s).')
                    for image_id,records in matches:
                        with connect() as conn:
                            image_row=conn.execute('SELECT * FROM images WHERE id=?',(image_id,)).fetchone()
                        records_for_annotation=[{
                            'object_name':r['object_name'] if hasattr(r,'__getitem__') and 'object_name' in r.keys() else r.get('object_name'),
                            'confidence':r['confidence'] if hasattr(r,'__getitem__') and 'confidence' in r.keys() else r.get('confidence'),
                            'bbox':[r['bbox_x1'],r['bbox_y1'],r['bbox_x2'],r['bbox_y2']] if hasattr(r,'keys') and 'bbox_x1' in r.keys() else r['bbox']
                        } for r in records]
                        preview=annotate_object_records(image_row['image_path'],records_for_annotation,f'deep_{image_id}_{uuid.uuid4().hex[:8]}.jpg')
                        c1,c2=st.columns([2,1])
                        with c1:
                            st.image(preview,width='stretch')
                            with open(preview,'rb') as file:
                                st.download_button('Download annotated image',file,file_name=Path(preview).name,key=f'deep_download_{image_id}')
                        with c2:
                            st.markdown(f"**{image_row['filename']}**")
                            for index,record in enumerate(records_for_annotation,start=1):
                                st.caption(f"#{index} {record['object_name']} • confidence {record['confidence']:.2f}")
                                x1,y1,x2,y2=record['bbox']
                                st.caption(f'Box: [{x1:.0f}, {y1:.0f}, {x2:.0f}, {y2:.0f}]')

elif nav=='Detection Gallery':
    st.title('Detection Gallery')
    with connect() as conn:
        rows=conn.execute('SELECT * FROM images').fetchall()
    if not rows: st.info('No uploaded images yet.')
    cols=st.columns(3)
    for i,row in enumerate(rows):
        with cols[i%3]:
            st.image(row['image_path'],caption=row['filename'],use_container_width=True)
            st.caption(row['scan_status']+(' — '+row['error'] if row['error'] else ''))

elif nav=='Synthetic Image Studio':
    st.title('Synthetic Image Studio')
    c1,c2,c3=st.columns(3); count=c1.number_input('Scene count',10,500,100); seed=c2.number_input('Fixed seed',0,999999,2026); clear=c3.checkbox('Delete existing scenes')
    if st.button('Generate scenes'):
        if clear:
            with connect() as conn:
                conn.execute('DELETE FROM model_evaluations'); conn.execute('DELETE FROM validation_results'); conn.execute('DELETE FROM ground_truth'); conn.execute('DELETE FROM visual_tasks'); conn.execute('DELETE FROM scene_objects'); conn.execute('DELETE FROM synthetic_scenes')
        scenes=generate_scenes(count=int(count),seed=int(seed)); st.success(f'Generated {len(scenes)} reproducible scenes.')
        if scenes:
            cols=st.columns(4)
            for i,s in enumerate(scenes[:8]):
                with cols[i%4]: st.image(SYNTHETIC_DIR/f"{s['scene_id']}.png",caption=s['scene_id'],use_container_width=True)

elif nav=='Visual Task Factory':
    st.title('Visual Task Factory')
    limit=st.number_input('Scene limit (0 = all)',0,1000,0)
    if st.button('Generate visual tasks'):
        tasks=generate_tasks(None if limit==0 else int(limit)); st.success(f'Created {len(tasks)} visual tasks.')
    with connect() as conn:
        tasks=conn.execute('SELECT * FROM visual_tasks').fetchall()
    st.caption('One task per row. Evaluation sends the actual scene image and question.')
    if tasks and st.button('Evaluate all available tasks'):
        if not VISION_API_KEY: st.error('Configure VISION_API_KEY, VISION_API_PROVIDER and VISION_API_MODEL first.')
        else:
            prog=st.progress(0)
            for i,t in enumerate(tasks):
                with connect() as conn:
                    scene=conn.execute('SELECT image_path FROM synthetic_scenes WHERE scene_id=?',(t['scene_id'],)).fetchone()
                response=evaluator.evaluate(scene['image_path'],t['question'])
                if response['enabled']:
                    correct=int(is_correct(response['normalized'],t['answer']))
                    with connect() as conn:
                        conn.execute('INSERT INTO model_evaluations(task_id,provider,model,raw_response,normalized_answer,correct,category,difficulty) VALUES(?,?,?,?,?,?,?,?)',(t['task_id'],VISION_API_PROVIDER,VISION_API_MODEL,response['raw'],response['normalized'],correct,t['category'],t['difficulty']))
                prog.progress((i+1)/len(tasks))
            st.success('Evaluation complete.')
    with connect() as conn:
        evals=conn.execute('SELECT * FROM model_evaluations').fetchall()
    if evals:
        st.dataframe(pd.DataFrame([dict(r) for r in evals]),use_container_width=True)

elif nav=='Analytics and Reports':
    st.title('Analytics and Reports')
    with connect() as conn:
        scans=conn.execute('SELECT scan_status,COUNT(*) c FROM images GROUP BY scan_status').fetchall()
        categories=conn.execute('SELECT category,COUNT(*) c FROM visual_tasks GROUP BY category').fetchall()
        evals=conn.execute('SELECT category,AVG(correct) accuracy FROM model_evaluations GROUP BY category').fetchall()
    c1,c2=st.columns(2)
    c1.bar_chart(pd.DataFrame([dict(r) for r in scans]).set_index('scan_status') if scans else pd.DataFrame({'none':[0]}))
    c2.bar_chart(pd.DataFrame([dict(r) for r in categories]).set_index('category') if categories else pd.DataFrame({'none':[0]}))
    if evals: st.dataframe(pd.DataFrame([dict(r) for r in evals]))
    st.subheader('Complete benchmark export')
    if st.button('Create benchmark ZIP'):
        output=EXPORT_DIR/'visionsearch_benchmark.zip'
        with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
            for folder in [SYNTHETIC_DIR,REPORT_DIR]:
                for p in folder.glob('*'):
                    if p.is_file(): z.write(p,arcname=str(p.relative_to(ROOT)))
            with connect() as conn:
                data={table:[dict(r) for r in conn.execute(f'Select * from {table}')] for table in ['synthetic_scenes','scene_objects','visual_tasks','ground_truth','validation_results','model_evaluations']}
            z.writestr('benchmark/database_export.json',json.dumps(data,indent=2,default=str))
        st.download_button('Download benchmark ZIP',output.read_bytes(),output.name,'application/zip')

elif nav=='Settings':
    st.title('Settings')
    st.subheader('Model status')
    st.write('CLIP:',ClipService().status); st.write('Grounding DINO:',GroundingDinoService().status)
    st.write('Hardware: CUDA when available; CPU fallback is automatic.')
    st.metric('Object vocabulary',f'{VOCABULARY_COUNT:,} full labels • {len(FAST_VOCABULARY)} fast labels')
    st.caption(f'Grounding DINO prompt batch size: {DINO_LABEL_BATCH_SIZE}. Expanded scans use about {(VOCABULARY_COUNT + DINO_LABEL_BATCH_SIZE - 1) // DINO_LABEL_BATCH_SIZE} prompts per image before tiles.')
    st.subheader('Data controls')
    if st.button('Clear model caches'):
        ClipService().clear_cache(); GroundingDinoService().clear_cache(); st.success('Model caches cleared.')
    st.caption('Files are stored locally under data/. API keys are read only from environment variables and never displayed.')
    st.code(f'CLIP_MODEL={CLIP_MODEL}\nGROUNDING_DINO_MODEL={GROUNDING_DINO_MODEL}\nVISION_API_PROVIDER={VISION_API_PROVIDER or "(disabled)"}')
