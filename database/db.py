import sqlite3
from contextlib import contextmanager
from config import DB_PATH

SCHEMA = '''
CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY, name TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS images (id TEXT PRIMARY KEY, filename TEXT, original_path TEXT, image_path TEXT, width INTEGER, height INTEGER, size_bytes INTEGER, status TEXT, error TEXT, scan_status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS detections (id INTEGER PRIMARY KEY AUTOINCREMENT, image_id TEXT, label TEXT, confidence REAL, x1 REAL, y1 REAL, x2 REAL, y2 REAL, model TEXT, FOREIGN KEY(image_id) REFERENCES images(id));
CREATE TABLE IF NOT EXISTS object_records (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 image_id TEXT NOT NULL,
 object_id TEXT NOT NULL,
 object_name TEXT NOT NULL,
 canonical_label TEXT NOT NULL,
 synonyms TEXT,
 bbox_x1 REAL NOT NULL,
 bbox_y1 REAL NOT NULL,
 bbox_x2 REAL NOT NULL,
 bbox_y2 REAL NOT NULL,
 center_x REAL,
 center_y REAL,
 width REAL,
 height REAL,
 confidence REAL,
 color TEXT,
 attributes_json TEXT,
 visibility TEXT,
 scene_region TEXT,
 detection_method TEXT,
 detection_model TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(image_id) REFERENCES images(id)
);
CREATE INDEX IF NOT EXISTS idx_object_records_image ON object_records(image_id);
CREATE INDEX IF NOT EXISTS idx_object_records_label ON object_records(canonical_label);
CREATE INDEX IF NOT EXISTS idx_object_records_conf ON object_records(confidence);
CREATE TABLE IF NOT EXISTS embeddings (image_id TEXT PRIMARY KEY, embedding BLOB, model TEXT, dimension INTEGER, FOREIGN KEY(image_id) REFERENCES images(id));
CREATE TABLE IF NOT EXISTS synthetic_scenes (scene_id TEXT PRIMARY KEY, image_path TEXT, width INTEGER, height INTEGER, seed INTEGER, metadata_json TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS scene_objects (object_id TEXT PRIMARY KEY, scene_id TEXT, category TEXT, color TEXT, x_min REAL, y_min REAL, x_max REAL, y_max REAL, center_x REAL, center_y REAL, rotation REAL, visible INTEGER);
CREATE TABLE IF NOT EXISTS visual_tasks (task_id TEXT PRIMARY KEY, scene_id TEXT, category TEXT, difficulty TEXT, question TEXT, answer TEXT, metadata_json TEXT);
CREATE TABLE IF NOT EXISTS ground_truth (task_id TEXT PRIMARY KEY, scene_id TEXT, answer TEXT, computation TEXT, metadata_json TEXT);
CREATE TABLE IF NOT EXISTS validation_results (task_id TEXT PRIMARY KEY, valid INTEGER, reasons TEXT, checked_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS model_evaluations (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT, provider TEXT, model TEXT, raw_response TEXT, normalized_answer TEXT, correct INTEGER, category TEXT, difficulty TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS image_families (
 id TEXT PRIMARY KEY,
 name TEXT NOT NULL UNIQUE,
 description TEXT,
 tags TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS image_tags (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 image_id TEXT NOT NULL,
 tag TEXT NOT NULL,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(image_id, tag),
 FOREIGN KEY(image_id) REFERENCES images(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS datasets (
 id TEXT PRIMARY KEY,
 name TEXT NOT NULL,
 description TEXT,
 license_status TEXT DEFAULT 'unknown',
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS dataset_images (
 dataset_id TEXT NOT NULL,
 image_id TEXT NOT NULL,
 position INTEGER DEFAULT 0,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(dataset_id, image_id),
 FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE,
 FOREIGN KEY(image_id) REFERENCES images(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS image_sources (
 id TEXT PRIMARY KEY,
 image_id TEXT NOT NULL,
 source_type TEXT NOT NULL,
 source_name TEXT,
 source_url TEXT,
 attribution TEXT,
 license_status TEXT DEFAULT 'unknown',
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(image_id) REFERENCES images(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS image_processing_jobs (
 id TEXT PRIMARY KEY,
 image_id TEXT,
 job_type TEXT NOT NULL,
 status TEXT NOT NULL,
 progress REAL DEFAULT 0,
 message TEXT,
 error TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 completed_at TEXT
);
CREATE TABLE IF NOT EXISTS search_history (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 query TEXT,
 filters_json TEXT,
 result_count INTEGER DEFAULT 0,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS generation_configs (
 id TEXT PRIMARY KEY,
 name TEXT NOT NULL,
 family_id TEXT,
 config_json TEXT NOT NULL,
 active INTEGER DEFAULT 1,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS generation_jobs (
 id TEXT PRIMARY KEY,
 name TEXT,
 status TEXT NOT NULL,
 family_id TEXT,
 config_id TEXT,
 seed INTEGER,
 generator_version TEXT,
 count INTEGER DEFAULT 0,
 completed_count INTEGER DEFAULT 0,
 failed_count INTEGER DEFAULT 0,
 progress REAL DEFAULT 0,
 cancel_requested INTEGER DEFAULT 0,
 config_json TEXT,
 error TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 started_at TEXT,
 completed_at TEXT,
 FOREIGN KEY(config_id) REFERENCES generation_configs(id)
);
CREATE TABLE IF NOT EXISTS synthetic_images (
 id TEXT PRIMARY KEY,
 job_id TEXT,
 image_path TEXT NOT NULL,
 annotation_path TEXT,
 width INTEGER NOT NULL,
 height INTEGER NOT NULL,
 image_format TEXT NOT NULL,
 sha256 TEXT,
 phash TEXT,
 seed INTEGER,
 generator_version TEXT,
 config_json TEXT,
 ground_truth_json TEXT,
 valid INTEGER DEFAULT 0,
 validation_report TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(job_id) REFERENCES generation_jobs(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS synthetic_objects (
 id TEXT PRIMARY KEY,
 image_id TEXT NOT NULL,
 category TEXT NOT NULL,
 shape TEXT,
 material TEXT,
 color TEXT,
 bbox_x1 REAL NOT NULL,
 bbox_y1 REAL NOT NULL,
 bbox_x2 REAL NOT NULL,
 bbox_y2 REAL NOT NULL,
 rotation REAL,
 scale REAL,
 visibility REAL,
 metadata_json TEXT,
 FOREIGN KEY(image_id) REFERENCES synthetic_images(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS synthetic_defects (
 id TEXT PRIMARY KEY,
 image_id TEXT NOT NULL,
 defect_type TEXT NOT NULL,
 affected_object_id TEXT,
 severity TEXT,
 bbox_x1 REAL NOT NULL,
 bbox_y1 REAL NOT NULL,
 bbox_x2 REAL NOT NULL,
 bbox_y2 REAL NOT NULL,
 metadata_json TEXT,
 FOREIGN KEY(image_id) REFERENCES synthetic_images(id) ON DELETE CASCADE,
 FOREIGN KEY(affected_object_id) REFERENCES synthetic_objects(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS image_annotations (
 id TEXT PRIMARY KEY,
 image_id TEXT NOT NULL,
 format TEXT NOT NULL,
 annotation_json TEXT NOT NULL,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(image_id) REFERENCES synthetic_images(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS generator_versions (
 id TEXT PRIMARY KEY,
 version TEXT NOT NULL UNIQUE,
 description TEXT,
 active INTEGER DEFAULT 1,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS generation_logs (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 job_id TEXT,
 level TEXT,
 message TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(job_id) REFERENCES generation_jobs(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_generation_jobs_status ON generation_jobs(status);
CREATE INDEX IF NOT EXISTS idx_synthetic_images_job ON synthetic_images(job_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_objects_image ON synthetic_objects(image_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_defects_image ON synthetic_defects(image_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_defects_type ON synthetic_defects(defect_type);
CREATE INDEX IF NOT EXISTS idx_image_annotations_image ON image_annotations(image_id);
CREATE INDEX IF NOT EXISTS idx_images_status ON images(scan_status);
CREATE INDEX IF NOT EXISTS idx_dataset_images_dataset ON dataset_images(dataset_id);
CREATE INDEX IF NOT EXISTS idx_image_tags_tag ON image_tags(tag);
CREATE INDEX IF NOT EXISTS idx_sources_image ON image_sources(image_id);

CREATE TABLE IF NOT EXISTS annotation_projects (
 id TEXT PRIMARY KEY,
 name TEXT NOT NULL,
 description TEXT,
 status TEXT NOT NULL DEFAULT 'active',
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS annotations (
 id TEXT PRIMARY KEY,
 project_id TEXT,
 image_id TEXT NOT NULL,
 source_type TEXT NOT NULL,
 source_reference TEXT,
 status TEXT NOT NULL DEFAULT 'draft',
 structural_status TEXT NOT NULL DEFAULT 'unverified',
 geometric_status TEXT NOT NULL DEFAULT 'unverified',
 provenance_status TEXT NOT NULL DEFAULT 'generator_verified',
 semantic_status TEXT NOT NULL DEFAULT 'unverified',
 width INTEGER,
 height INTEGER,
 annotation_json TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(project_id) REFERENCES annotation_projects(id) ON DELETE SET NULL,
 FOREIGN KEY(image_id) REFERENCES synthetic_images(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS annotation_objects (
 id TEXT PRIMARY KEY,
 annotation_id TEXT NOT NULL,
 source_object_id TEXT,
 class_name TEXT NOT NULL,
 bbox_x1 REAL NOT NULL,
 bbox_y1 REAL NOT NULL,
 bbox_x2 REAL NOT NULL,
 bbox_y2 REAL NOT NULL,
 confidence REAL,
 provenance TEXT NOT NULL,
 metadata_json TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS annotation_defects (
 id TEXT PRIMARY KEY,
 annotation_id TEXT NOT NULL,
 source_defect_id TEXT,
 affected_object_id TEXT,
 defect_class TEXT NOT NULL,
 severity TEXT,
 bbox_x1 REAL NOT NULL,
 bbox_y1 REAL NOT NULL,
 bbox_x2 REAL NOT NULL,
 bbox_y2 REAL NOT NULL,
 provenance TEXT NOT NULL,
 metadata_json TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS annotation_polygons (
 id TEXT PRIMARY KEY,
 annotation_id TEXT NOT NULL,
 target_type TEXT NOT NULL,
 target_id TEXT NOT NULL,
 polygon_json TEXT NOT NULL,
 area REAL,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS annotation_masks (
 id TEXT PRIMARY KEY,
 annotation_id TEXT NOT NULL,
 target_type TEXT NOT NULL,
 target_id TEXT NOT NULL,
 mask_format TEXT NOT NULL,
 mask_path TEXT,
 width INTEGER NOT NULL,
 height INTEGER NOT NULL,
 class_id INTEGER,
 metadata_json TEXT,
 sha256 TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS annotation_versions (
 id TEXT PRIMARY KEY,
 annotation_id TEXT NOT NULL,
 version INTEGER NOT NULL,
 change_type TEXT NOT NULL,
 change_json TEXT NOT NULL,
 author TEXT DEFAULT 'system',
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE,
 UNIQUE(annotation_id, version)
);
CREATE TABLE IF NOT EXISTS annotation_reviews (
 id TEXT PRIMARY KEY,
 annotation_id TEXT NOT NULL,
 reviewer TEXT,
 decision TEXT NOT NULL,
 notes TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS ground_truth_records (
 id TEXT PRIMARY KEY,
 image_id TEXT NOT NULL,
 annotation_id TEXT,
 provenance TEXT NOT NULL,
 verification_status TEXT NOT NULL DEFAULT 'unverified',
 ground_truth_json TEXT NOT NULL,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(image_id) REFERENCES synthetic_images(id) ON DELETE CASCADE,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS annotation_validation_runs (
 id TEXT PRIMARY KEY,
 annotation_id TEXT,
 image_id TEXT,
 status TEXT NOT NULL,
 structurally_valid INTEGER,
 geometrically_valid INTEGER,
 provenance_valid INTEGER,
 referential_valid INTEGER,
 report_json TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE,
 FOREIGN KEY(image_id) REFERENCES synthetic_images(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS annotation_validation_errors (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 run_id TEXT NOT NULL,
 code TEXT NOT NULL,
 severity TEXT NOT NULL,
 message TEXT NOT NULL,
 target_type TEXT,
 target_id TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(run_id) REFERENCES annotation_validation_runs(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS annotation_audit_logs (
 id TEXT PRIMARY KEY,
 annotation_id TEXT,
 action TEXT NOT NULL,
 actor TEXT NOT NULL,
 details_json TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS dataset_exports (
 id TEXT PRIMARY KEY,
 annotation_project_id TEXT,
 export_format TEXT NOT NULL,
 file_path TEXT,
 status TEXT NOT NULL,
 export_json TEXT,
 sha256 TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(annotation_project_id) REFERENCES annotation_projects(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_annotations_image ON annotations(image_id);
CREATE INDEX IF NOT EXISTS idx_annotations_project ON annotations(project_id);
CREATE INDEX IF NOT EXISTS idx_annotation_objects_annotation ON annotation_objects(annotation_id);
CREATE INDEX IF NOT EXISTS idx_annotation_defects_annotation ON annotation_defects(annotation_id);
CREATE INDEX IF NOT EXISTS idx_annotation_masks_annotation ON annotation_masks(annotation_id);
CREATE INDEX IF NOT EXISTS idx_ground_truth_image ON ground_truth_records(image_id);
CREATE INDEX IF NOT EXISTS idx_validation_run_annotation ON annotation_validation_runs(annotation_id);
CREATE INDEX IF NOT EXISTS idx_audit_annotation ON annotation_audit_logs(annotation_id);

CREATE TABLE IF NOT EXISTS visual_questions (
 id TEXT PRIMARY KEY,
 image_id TEXT NOT NULL,
 annotation_id TEXT,
 question_type TEXT NOT NULL,
 difficulty TEXT NOT NULL,
 template_key TEXT NOT NULL,
 question_text TEXT NOT NULL,
 reference_answer TEXT NOT NULL,
 answer_json TEXT NOT NULL,
 evidence_json TEXT NOT NULL,
 seed INTEGER,
 provenance TEXT NOT NULL DEFAULT 'independent_metadata',
 status TEXT NOT NULL DEFAULT 'draft',
 canonical_key TEXT NOT NULL,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(image_id) REFERENCES synthetic_images(id) ON DELETE CASCADE,
 FOREIGN KEY(annotation_id) REFERENCES annotations(id) ON DELETE SET NULL,
 UNIQUE(canonical_key)
);
CREATE TABLE IF NOT EXISTS question_validation_logs (
 id TEXT PRIMARY KEY,
 question_id TEXT NOT NULL,
 valid INTEGER NOT NULL,
 status TEXT NOT NULL,
 errors_json TEXT NOT NULL,
 evidence_json TEXT,
 checked_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(question_id) REFERENCES visual_questions(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_visual_questions_image ON visual_questions(image_id);
CREATE INDEX IF NOT EXISTS idx_visual_questions_type ON visual_questions(question_type);
CREATE INDEX IF NOT EXISTS idx_visual_questions_status ON visual_questions(status);
CREATE INDEX IF NOT EXISTS idx_question_validation_question ON question_validation_logs(question_id);
'''

@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.execute('PRAGMA foreign_keys=ON')
        image_columns={row['name'] for row in conn.execute('PRAGMA table_info(images)')}
        migrations={
            'sha256': 'TEXT',
            'phash': 'TEXT',
            'format': 'TEXT',
            'quality_status': 'TEXT DEFAULT \'pending\'',
            'quality_score': 'REAL',
            'family_id': 'TEXT',
            'dataset_id': 'TEXT',
            'source_type': 'TEXT DEFAULT \'local\'',
            'source_name': 'TEXT',
            'source_url': 'TEXT',
            'attribution': 'TEXT',
            'license_status': 'TEXT DEFAULT \'unknown\'',
            'preview_path': 'TEXT'
        }
        for column, definition in migrations.items():
            if column not in image_columns:
                conn.execute(f'ALTER TABLE images ADD COLUMN {column} {definition}')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_images_family ON images(family_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_images_sha ON images(sha256)')
