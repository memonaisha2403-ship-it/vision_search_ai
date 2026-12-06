import io
import json
import zipfile
import hashlib
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from config import UPLOAD_DIR, INDEXED_DIR
from database.db import connect

SUPPORTED_FORMATS = {'jpg', 'jpeg', 'png', 'webp'}
INITIAL_FAMILIES = [
    ('Industrial defects', 'Products and surfaces with manufacturing defects.'),
    ('Manufacturing products', 'Objects and assemblies produced by industrial processes.'),
    ('Electronic components', 'PCB boards, chips, connectors and electronic parts.'),
    ('Medical imaging', 'Permitted radiology, scan and medical visual records.'),
    ('Traffic and vehicles', 'Vehicles, roads, traffic scenes and transport infrastructure.'),
    ('Natural objects', 'Plants, animals, minerals and natural scenes.'),
    ('Retail products', 'Packaged goods and consumer retail items.'),
    ('Documents and charts', 'Forms, documents, diagrams and information graphics.'),
    ('Assembly and machinery', 'Machines, tools, assemblies and industrial equipment.')
]


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def perceptual_hash(image):
    resized = ImageOps.fit(image.convert('L'), (32, 32), method=Image.Resampling.LANCZOS)
    pixels = np.asarray(resized, dtype=np.float32)
    h = pixels.reshape(8, 4, 8, 4).mean(axis=(1, 3))
    average = h.mean()
    bits = ''.join('1' if value >= average else '0' for value in h.flatten())
    return ''.join(format(int(bits[i:i + 8], 2), '02x') for i in range(0, 64, 8))


def hamming_distance(hash_a, hash_b):
    if not hash_a or not hash_b:
        return 64
    return sum(a != b for a, b in zip(hash_a, hash_b))


def image_quality(image):
    gray = np.asarray(ImageOps.fit(image.convert('L'), (256, 256), method=Image.Resampling.BILINEAR), dtype=np.float32)
    laplacian = np.abs(gray[:-2, 1:-1] * 4 - gray[:-2, :-2] - gray[:-2, 2:] - gray[2:, 1:-1] - gray[1:-1, :-2] - gray[1:-1, 2:])
    variance = float(laplacian.var())
    score = min(100.0, max(0.0, variance / 2.5))
    status = 'good' if score >= 12 else 'review'
    return round(score, 2), status


def seed_initial_families():
    with connect() as conn:
        for name, description in INITIAL_FAMILIES:
            conn.execute(
                'INSERT OR IGNORE INTO image_families(id,name,description,tags) VALUES(?,?,?,?)',
                (str(uuid.uuid5(uuid.NAMESPACE_DNS, name)), name, description, json.dumps([]))
            )


def process_upload(uploaded_file, family_id=None, dataset_id=None, source_name='Local upload', source_url='', attribution='', license_status='unknown'):
    name = getattr(uploaded_file, 'name', 'image')
    extension = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
    if extension not in SUPPORTED_FORMATS:
        raise ValueError(f'Unsupported image format: {extension or "unknown"}')

    data = bytes(uploaded_file.getbuffer())
    if len(data) > 20 * 1024 * 1024:
        raise ValueError('Image exceeds 20 MB limit')

    try:
        image = Image.open(io.BytesIO(data))
        image.verify()
        image = Image.open(io.BytesIO(data)).convert('RGB')
    except Exception as exc:
        raise ValueError(f'Corrupt or unreadable image: {exc}')

    sha256 = sha256_bytes(data)
    phash = perceptual_hash(image)
    with connect() as conn:
        duplicate = conn.execute('SELECT id,filename FROM images WHERE sha256=? LIMIT 1', (sha256,)).fetchone()
        if duplicate:
            return {'duplicate': True, 'image_id': duplicate['id'], 'filename': duplicate['filename']}

        for row in conn.execute('SELECT id,phash FROM images WHERE phash IS NOT NULL AND phash!=\'\'').fetchall():
            if hamming_distance(phash, row['phash']) <= 5:
                return {'duplicate': True, 'image_id': row['id'], 'filename': conn.execute('SELECT filename FROM images WHERE id=?', (row['id'],)).fetchone()['filename']}

        width, height = image.size
        if width > 10000 or height > 10000:
            raise ValueError('Image dimensions exceed 10,000 pixels')

        quality_score, quality_status = image_quality(image)
        preview = ImageOps.contain(image, (640, 480), method=Image.Resampling.LANCZOS)
        image_id = str(uuid.uuid4())
        saved_path = UPLOAD_DIR / f'{image_id}.{extension}'
        saved_path.write_bytes(data)
        preview_path = INDEXED_DIR / f'{image_id}_preview.jpg'
        preview.save(preview_path, 'JPEG', quality=88)

        conn.execute(
            '''INSERT INTO images
             (id,filename,original_path,image_path,width,height,size_bytes,status,error,scan_status,sha256,phash,format,
              quality_status,quality_score,family_id,dataset_id,source_type,source_name,source_url,attribution,license_status,preview_path)
             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (image_id, name, str(saved_path), str(saved_path), width, height, len(data), 'uploaded', '', 'pending',
             sha256, phash, extension, quality_status, quality_score, family_id, dataset_id, 'local',
             source_name, source_url, attribution, license_status, str(preview_path))
        )
        conn.execute(
            'INSERT INTO image_sources(id,image_id,source_type,source_name,source_url,attribution,license_status) VALUES(?,?,?,?,?,?,?)',
            (str(uuid.uuid4()), image_id, 'local', source_name, source_url, attribution, license_status)
        )
        if dataset_id:
            conn.execute('INSERT OR IGNORE INTO dataset_images(dataset_id,image_id,position) VALUES(?,?,?)',
                         (dataset_id, image_id, 0))
    return {'duplicate': False, 'image_id': image_id, 'filename': name, 'width': width, 'height': height,
            'sha256': sha256, 'phash': phash, 'quality_score': quality_score, 'quality_status': quality_status}


def search_images(query='', family_id='', dataset_id='', tags=None, format_filter='', source='', license_status='', min_width=0, min_height=0, sort='relevance', limit=50, offset=0):
    tags = tags or []
    clauses = ['1=1']
    params = []
    if query:
        clauses.append('(i.filename LIKE ? OR i.attribution LIKE ? OR i.source_name LIKE ? OR i.original_path LIKE ?)')
        pattern = f'%{query}%'
        params.extend([pattern, pattern, pattern, pattern])
    if family_id:
        clauses.append('i.family_id=?')
        params.append(family_id)
    if dataset_id:
        clauses.append('i.dataset_id=?')
        params.append(dataset_id)
    if format_filter:
        clauses.append('i.format=?')
        params.append(format_filter.lower())
    if source:
        clauses.append('i.source_type=?')
        params.append(source)
    if license_status:
        clauses.append('i.license_status=?')
        params.append(license_status)
    if min_width:
        clauses.append('i.width>=?')
        params.append(min_width)
    if min_height:
        clauses.append('i.height>=?')
        params.append(min_height)

    for tag in tags:
        clauses.append('EXISTS (SELECT 1 FROM image_tags t WHERE t.image_id=i.id AND t.tag LIKE ?)')
        params.append(f'%{tag}%')

    order = 'i.created_at DESC'
    if sort == 'oldest':
        order = 'i.created_at ASC'
    elif sort == 'largest':
        order = '(i.width*i.height) DESC'
    elif sort == 'name':
        order = 'i.filename ASC'

    sql = f'''SELECT i.* FROM images i WHERE {' AND '.join(clauses)} ORDER BY {order} LIMIT ? OFFSET ?'''
    params.extend([limit, offset])
    with connect() as conn:
        rows = [dict(row) for row in conn.execute(sql, params).fetchall()]
    return rows


def import_zip(zip_file, family_id=None, dataset_id=None):
    imported = []
    duplicates = []
    rejected = []
    with zipfile.ZipFile(io.BytesIO(zip_file.getbuffer())) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            extension = member.filename.rsplit('.', 1)[-1].lower() if '.' in member.filename else ''
            if extension not in SUPPORTED_FORMATS:
                rejected.append({'filename': member.filename, 'reason': 'Unsupported format'})
                continue
            data = archive.read(member)
            class Uploaded:
                pass
            upload = Uploaded()
            upload.name = Path(member.filename).name
            upload.getbuffer = lambda data=data: memoryview(data)
            try:
                result = process_upload(upload, family_id=family_id, dataset_id=dataset_id, source_name='ZIP import')
                if result['duplicate']:
                    duplicates.append(result)
                else:
                    imported.append(result)
            except Exception as exc:
                rejected.append({'filename': member.filename, 'reason': str(exc)})
    return {'imported': imported, 'duplicates': duplicates, 'rejected': rejected}
