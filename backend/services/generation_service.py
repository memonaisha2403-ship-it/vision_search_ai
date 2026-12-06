import hashlib
import json
import threading
import uuid
import zipfile
from pathlib import Path

from PIL import Image

from database.db import connect
from backend.generators.seed_manager import SeedManager
from backend.generators.composite_generator import CompositeGenerator
from backend.generators.ground_truth_generator import GroundTruthGenerator
from backend.generators.image_validator import ImageValidator

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / 'data' / 'synthetic_phase02'
IMAGE_DIR = OUTPUT_DIR / 'images'
ANNOTATION_DIR = OUTPUT_DIR / 'annotations'
for directory in (OUTPUT_DIR, IMAGE_DIR, ANNOTATION_DIR):
    directory.mkdir(parents=True, exist_ok=True)

GENERATOR_VERSION = 'phase02.1'

DEFAULT_CONFIG = {
    'family_name': 'Industrial Quality Inspection',
    'family_id': 'industrial-quality-inspection',
    'difficulty': 'medium',
    'width': 512,
    'height': 512,
    'image_format': 'png',
    'environment': 'industrial',
    'texture': 4,
    'shadow': True,
    'brightness_min': 0.88,
    'brightness_max': 1.12,
    'contrast_min': 0.88,
    'contrast_max': 1.18,
    'object_count': None,
    'defect_count': None,
    'normal_only': False,
    'variation': None
}


class GenerationService:
    def __init__(self):
        self._threads = {}

    def normalize_config(self, payload=None):
        config = dict(DEFAULT_CONFIG)
        if payload:
            config.update(payload)
        width = int(config.get('width', 512)); height = int(config.get('height', 512))
        if width not in (256, 512, 1024) and (width <= 0 or height <= 0):
            raise ValueError('Custom width and height must be positive')
        if width <= 0 or height <= 0:
            raise ValueError('Image dimensions must be positive')
        config['width'] = width
        config['height'] = height
        config['image_format'] = str(config.get('image_format', 'png')).lower()
        if config['image_format'] not in ('png', 'jpeg', 'jpg', 'webp'):
            raise ValueError('Image format must be png, jpeg or webp')
        if config['difficulty'] not in ('easy', 'medium', 'hard'):
            raise ValueError('Difficulty must be easy, medium or hard')
        return config

    def create_preview(self, seed=None, config=None):
        config = self.normalize_config(config)
        job_seed = SeedManager.normalize(seed)
        image_seed = SeedManager.derive(job_seed, 0)
        return self._generate_one(None, image_seed, job_seed, config)

    def create_job(self, count=10, seed=None, name=None, config=None, config_id=None):
        count = max(1, min(int(count), 500))
        job_seed = SeedManager.normalize(seed)
        config = self.normalize_config(config)
        job_id = str(uuid.uuid4())
        with connect() as conn:
            conn.execute(
                '''INSERT INTO generation_jobs
                (id,name,status,family_id,config_id,seed,generator_version,count,completed_count,failed_count,progress,config_json)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                (job_id, name or f'Synthetic batch {job_id[:8]}', 'queued', config['family_id'], config_id,
                 job_seed, GENERATOR_VERSION, count, 0, 0, 0.0, json.dumps(config))
            )
            conn.execute('INSERT INTO generation_logs(job_id,level,message) VALUES(?,?,?)',(job_id,'info','Generation job queued'))
        thread = threading.Thread(target=self.run_job, args=(job_id,), daemon=True)
        thread.start()
        self._threads[job_id] = thread
        return self.get_job(job_id)

    def run_job(self, job_id):
        with connect() as conn:
            row = conn.execute('SELECT * FROM generation_jobs WHERE id=?',(job_id,)).fetchone()
        if not row:
            return
        config = json.loads(row['config_json'])
        count = int(row['count'])
        job_seed = int(row['seed'])
        completed = 0
        failed = 0

        with connect() as conn:
            conn.execute("UPDATE generation_jobs SET status='running',started_at=CURRENT_TIMESTAMP WHERE id=?",(job_id,))
            conn.execute('INSERT INTO generation_logs(job_id,level,message) VALUES(?,?,?)',(job_id,'info','Generation started'))

        for index in range(count):
            with connect() as conn:
                cancel = conn.execute('SELECT cancel_requested FROM generation_jobs WHERE id=?',(job_id,)).fetchone()['cancel_requested']
            if cancel:
                with connect() as conn:
                    conn.execute("UPDATE generation_jobs SET status='cancelled',completed_at=CURRENT_TIMESTAMP WHERE id=?",(job_id,))
                    conn.execute('INSERT INTO generation_logs(job_id,level,message) VALUES(?,?,?)',(job_id,'warning','Generation cancelled'))
                return
            try:
                image_seed = SeedManager.derive(job_seed, index)
                self._generate_one(job_id, image_seed, job_seed, config)
                completed += 1
            except Exception as exc:
                failed += 1
                with connect() as conn:
                    conn.execute('INSERT INTO generation_logs(job_id,level,message) VALUES(?,?,?)',(job_id,'error',str(exc)))

            progress = (index + 1) / count
            with connect() as conn:
                conn.execute('UPDATE generation_jobs SET completed_count=?,failed_count=?,progress=? WHERE id=?',(completed,failed,progress,job_id))

        status = 'completed' if failed == 0 else 'completed_with_errors'
        with connect() as conn:
            conn.execute("UPDATE generation_jobs SET status=?,completed_at=CURRENT_TIMESTAMP,error=? WHERE id=?",(status, None if failed == 0 else f'{failed} image(s) failed',job_id))
            conn.execute('INSERT INTO generation_logs(job_id,level,message) VALUES(?,?,?)',(job_id,'info',f'Generation finished: {completed} completed, {failed} failed'))

    def cancel_job(self, job_id):
        with connect() as conn:
            conn.execute('UPDATE generation_jobs SET cancel_requested=1 WHERE id=? AND status IN (?,?)',(job_id,'queued','running'))
        return self.get_job(job_id)

    def _generate_one(self, job_id, image_seed, job_seed, config):
        image, image_id, objects, defects = CompositeGenerator().generate(image_seed, config)
        format_name = config['image_format']
        extension = 'jpg' if format_name == 'jpeg' else format_name
        image_path = IMAGE_DIR / f'{image_id}.{extension}'
        annotation_path = ANNOTATION_DIR / f'{image_id}.json'

        ground_truth, coco, yolo = GroundTruthGenerator().build(image_id, image_seed, GENERATOR_VERSION, config['width'], config['height'], config, objects, defects)
        save_kwargs = {'quality': 95} if extension in ('jpg', 'jpeg', 'webp') else {}
        if extension == 'jpg':
            image.convert('RGB').save(image_path, 'JPEG', **save_kwargs)
        else:
            image.save(image_path, extension.upper(), **save_kwargs)

        ground_truth_json = json.dumps(ground_truth, indent=2)
        annotation_path.write_text(ground_truth_json, encoding='utf-8')
        sha256 = hashlib.sha256(image_path.read_bytes()).hexdigest()
        validation = ImageValidator().validate(image_path, config['width'], config['height'], ground_truth)

        with connect() as conn:
            conn.execute(
                '''INSERT OR REPLACE INTO synthetic_images
                (id,job_id,image_path,annotation_path,width,height,image_format,sha256,seed,generator_version,config_json,ground_truth_json,valid,validation_report)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (image_id, job_id, str(image_path), str(annotation_path), config['width'], config['height'], extension,
                 sha256, image_seed, GENERATOR_VERSION, json.dumps(config), ground_truth_json, int(validation['valid']), json.dumps(validation))
            )
            conn.execute('DELETE FROM synthetic_defects WHERE image_id=?',(image_id,))
            conn.execute('DELETE FROM synthetic_objects WHERE image_id=?',(image_id,))
            for obj in objects:
                x1, y1, x2, y2 = obj['bbox']
                conn.execute(
                    '''INSERT OR REPLACE INTO synthetic_objects
                    (id,image_id,category,shape,material,color,bbox_x1,bbox_y1,bbox_x2,bbox_y2,rotation,scale,visibility,metadata_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (obj['id'], image_id, obj['category'], obj['shape'], obj['material'], obj['color'], x1, y1, x2, y2,
                     obj['rotation'], obj['scale'], obj['visibility'], json.dumps(obj['metadata']))
                )
            for defect in defects:
                x1, y1, x2, y2 = defect['bbox']
                conn.execute(
                    '''INSERT OR REPLACE INTO synthetic_defects
                    (id,image_id,defect_type,affected_object_id,severity,bbox_x1,bbox_y1,bbox_x2,bbox_y2,metadata_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?)''',
                    (defect['id'], image_id, defect['defect_type'], defect['affected_object_id'], defect['severity'],
                     x1, y1, x2, y2, json.dumps(defect['metadata']))
                )
            conn.execute(
                'INSERT OR REPLACE INTO image_annotations(id,image_id,format,annotation_json) VALUES(?,?,?,?)',
                (str(uuid.uuid4()), image_id, 'ground_truth', ground_truth_json)
            )
            conn.execute(
                'INSERT OR REPLACE INTO image_annotations(id,image_id,format,annotation_json) VALUES(?,?,?,?)',
                (str(uuid.uuid4()), image_id, 'coco', json.dumps(coco, indent=2))
            )
            conn.execute(
                'INSERT OR REPLACE INTO image_annotations(id,image_id,format,annotation_json) VALUES(?,?,?,?)',
                (str(uuid.uuid4()), image_id, 'yolo', yolo)
            )

        if not validation['valid']:
            raise ValueError('Generated image failed validation: ' + '; '.join(validation['reasons']))

        return {'id': image_id, 'image_path': str(image_path), 'annotation_path': str(annotation_path), 'objects': objects, 'defects': defects, 'ground_truth': ground_truth, 'valid': True}

    def get_job(self, job_id):
        with connect() as conn:
            row = conn.execute('SELECT * FROM generation_jobs WHERE id=?',(job_id,)).fetchone()
            if not row:
                return None
            return dict(row)

    def list_jobs(self, limit=100):
        with connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM generation_jobs ORDER BY created_at DESC LIMIT ?', (limit,)).fetchall()]

    def list_synthetic_images(self, job_id=None, limit=100, offset=0):
        sql = 'SELECT * FROM synthetic_images'
        params = []
        if job_id:
            sql += ' WHERE job_id=?'
            params.append(job_id)
        sql += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
        params.extend([limit, offset])
        with connect() as conn:
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

    def get_synthetic_image(self, image_id):
        with connect() as conn:
            row = conn.execute('SELECT * FROM synthetic_images WHERE id=?',(image_id,)).fetchone()
            return dict(row) if row else None

    def get_annotations(self, image_id):
        with connect() as conn:
            rows = conn.execute('SELECT format,annotation_json FROM image_annotations WHERE image_id=?',(image_id,)).fetchall()
            return {row['format']: json.loads(row['annotation_json']) if row['format'] != 'yolo' else row['annotation_json'] for row in rows}

    def export_zip(self, output_path=None):
        output_path = output_path or (OUTPUT_DIR / 'phase02_dataset.zip')
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        images = self.list_synthetic_images(limit=10000)
        ground_truth_records = []
        coco_images = []; coco_categories = []; coco_annotations = []
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as archive:
            for record in images:
                source = Path(record['image_path'])
                if source.exists():
                    archive.write(source, f'dataset/images/{source.name}')
                ground_truth = json.loads(record['ground_truth_json'])
                ground_truth_records.append(ground_truth)
                if ground_truth:
                    coco_images.append({'id': record['id'], 'file_name': source.name, 'width': record['width'], 'height': record['height']})
            archive.writestr('dataset/annotations/ground_truth.json', json.dumps(ground_truth_records, indent=2))
            archive.writestr('dataset/annotations/instances.json', json.dumps({'images': coco_images, 'categories': coco_categories, 'annotations': coco_annotations}, indent=2))
            archive.writestr('dataset/dataset_info.json', json.dumps({'family': 'Industrial Quality Inspection', 'image_count': len(images), 'generator_version': GENERATOR_VERSION}, indent=2))
            archive.writestr('dataset/metadata/generation_config.json', json.dumps({'generator_version': GENERATOR_VERSION}, indent=2))
            archive.writestr('dataset/metadata/generation_report.json', json.dumps({'image_count': len(images), 'valid_count': sum(int(r['valid']) for r in images)}, indent=2))
        return str(output_path)
