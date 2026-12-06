import io
import uuid
import sqlite3
import numpy as np
from PIL import Image
from database.db import connect

SUPPORTED = {'jpg', 'jpeg', 'png', 'webp'}

def save_upload(uploaded_file, max_mb=20):
    ext = uploaded_file.name.rsplit('.', 1)[-1].lower() if '.' in uploaded_file.name else ''
    if ext not in SUPPORTED:
        raise ValueError(f'Unsupported file type: {ext or "unknown"}')
    data = uploaded_file.getbuffer()
    if len(data) > max_mb * 1024 * 1024:
        raise ValueError(f'File exceeds {max_mb} MB limit')
    try:
        image = Image.open(io.BytesIO(data)).convert('RGB')
        image.verify()
        image = Image.open(io.BytesIO(data)).convert('RGB')
    except Exception as exc:
        raise ValueError(f'Corrupt or unreadable image: {exc}')
    if image.width > 10000 or image.height > 10000:
        raise ValueError('Image dimensions exceed 10,000 pixels')
    image_id = str(uuid.uuid4())
    from config import UPLOAD_DIR
    path = UPLOAD_DIR / f'{image_id}.{ext}'
    path.write_bytes(data)
    with connect() as conn:
        conn.execute('INSERT INTO images (id,filename,original_path,image_path,width,height,size_bytes,status,scan_status) VALUES (?,?,?,?,?,?,?, ?,?)',
                     (image_id, uploaded_file.name, str(path), str(path), image.width, image.height, len(data), 'uploaded', 'pending'))
    return image_id, path

def embedding_exists(image_id):
    with connect() as conn:
        row = conn.execute('SELECT embedding FROM embeddings WHERE image_id=?', (image_id,)).fetchone()
    return row is not None

def save_embedding(image_id, embedding):
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO embeddings (image_id,embedding,model,dimension) VALUES (?,?,?,?)',
                     (image_id, embedding.astype('float32').tobytes(), 'clip', int(embedding.size)))

def load_embeddings():
    from config import CLIP_MODEL
    with connect() as conn:
        rows = conn.execute('SELECT image_id, embedding, dimension FROM embeddings').fetchall()
    result = {}
    for row in rows:
        arr = np.frombuffer(row['embedding'], dtype='float32')
        result[row['image_id']] = arr.reshape(1, -1)
    return result
