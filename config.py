from pathlib import Path
import os
from dotenv import load_dotenv
from services.object_vocabulary import CANDIDATE_VOCABULARY, FAST_VOCABULARY, VOCABULARY_COUNT

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
DB_PATH = ROOT / 'database' / 'visionsearch.db'
UPLOAD_DIR = ROOT / 'data' / 'uploads'
INDEXED_DIR = ROOT / 'data' / 'indexed'
ANNOTATED_DIR = ROOT / 'data' / 'annotated'
SYNTHETIC_DIR = ROOT / 'data' / 'synthetic'
EXPORT_DIR = ROOT / 'data' / 'exports'
REPORT_DIR = ROOT / 'reports'
for p in (DB_PATH.parent, UPLOAD_DIR, INDEXED_DIR, ANNOTATED_DIR, SYNTHETIC_DIR, EXPORT_DIR, REPORT_DIR):
    p.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE_MB = int(os.getenv('MAX_UPLOAD_SIZE_MB', '20'))
MAX_UPLOAD_IMAGES = int(os.getenv('MAX_UPLOAD_IMAGES', '100'))
CLIP_MODEL = os.getenv('CLIP_MODEL', 'openai/clip-vit-base-patch32')
GROUNDING_DINO_MODEL = os.getenv('GROUNDING_DINO_MODEL', 'IDEA-Research/grounding-dino-tiny')
VISION_API_PROVIDER = os.getenv('VISION_API_PROVIDER', '')
VISION_API_KEY = os.getenv('VISION_API_KEY', '')
VISION_API_MODEL = os.getenv('VISION_API_MODEL', '')
DINO_LABEL_BATCH_SIZE = max(1, min(24, int(os.getenv('DINO_LABEL_BATCH_SIZE', '12'))))
