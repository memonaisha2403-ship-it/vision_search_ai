from pathlib import Path
import numpy as np
from PIL import Image
from database.db import connect
from services.clip_service import ClipService
from services.image_indexer import load_embeddings
from services.object_vocabulary import normalize_query_terms

def parse_objects(query):
    terms = query.lower()
    found = normalize_query_terms(terms)
    if not found:
        cleaned = terms.replace('search', '').replace('find', '').replace('show', '').replace('all', '')
        found = [p.strip() for p in cleaned.replace('and', ',').replace('containing', '').split(',') if p.strip()]
    return found

def search(query, threshold=0.25, clip_weight=0.65):
    objects = parse_objects(query)
    clip = ClipService()
    clip_text = clip.text_embedding(query)
    embeddings = load_embeddings()
    with connect() as conn:
        images = {r['id']: dict(r) for r in conn.execute('SELECT * FROM images WHERE status=? OR status=?', ('uploaded', 'scanned')).fetchall()}
        detections = {}
        for r in conn.execute('SELECT * FROM detections').fetchall():
            detections.setdefault(r['image_id'], []).append(dict(r))
    ranked = []
    for image_id, emb in embeddings.items():
        if image_id not in images:
            continue
        clip_score = float(np.dot(clip_text, emb.T).item())
        dets = detections.get(image_id, [])
        evidence = [d for d in dets if d['confidence'] >= threshold]
        detection_score = 0.0
        exact = False
        if objects:
            detected_labels={d['label'].lower().strip() for d in evidence}
            matches=all(
                any(obj in label or label in obj for label in detected_labels)
                for obj in objects
            )
            exact = matches
            if exact:
                detection_score = sum(d['confidence'] for d in evidence) / max(len(evidence), 1)
        score = (clip_weight * clip_score) + ((1.0 - clip_weight) * detection_score)
        ranked.append((score, image_id, evidence, exact))
    ranked.sort(reverse=True)
    return [{'score': s, 'image': images[i], 'detections': d, 'detected_match': exact} for s, i, d, exact in ranked]
