import json
import time
import uuid
from pathlib import Path

from PIL import Image, ImageDraw

from config import FAST_VOCABULARY, ANNOTATED_DIR
from database.db import connect
from services.grounding_dino_service import GroundingDinoService
from services.object_vocabulary import normalize_query_terms


def iou(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union else 0.0


def merge_duplicate_detections(detections, iou_threshold=0.55):
    kept = []
    ordered = sorted(detections, key=lambda item: item['confidence'], reverse=True)
    for candidate in ordered:
        duplicate = False
        for existing in kept:
            if candidate['label'].lower() == existing['label'].lower() and iou(candidate['bbox'], existing['bbox']) >= iou_threshold:
                duplicate = True
                break
        if not duplicate:
            kept.append(candidate)
    return kept


def estimate_color(image, bbox):
    x1, y1, x2, y2 = [int(max(0, value)) for value in bbox]
    if x2 <= x1 or y2 <= y1:
        return 'unknown'
    crop = image.crop((x1, y1, x2, y2)).resize((16, 16)).convert('RGB')
    pixels = list(crop.getdata())
    if not pixels:
        return 'unknown'
    r = sum(p[0] for p in pixels) / len(pixels)
    g = sum(p[1] for p in pixels) / len(pixels)
    b = sum(p[2] for p in pixels) / len(pixels)
    maximum = max(r, g, b)
    minimum = min(r, g, b)
    if maximum - minimum < 24:
        if maximum < 55:
            return 'black'
        if maximum > 205:
            return 'white'
        return 'grey'
    if r > g * 1.25 and r > b * 1.25:
        return 'red'
    if g > r * 1.15 and g > b * 1.10:
        return 'green'
    if b > r * 1.15 and b > g * 1.10:
        return 'blue'
    if r > 150 and g > 120 and b < 100:
        return 'yellow'
    return 'mixed'


def scene_region(center_x, center_y, width, height):
    if center_x < width / 3:
        horizontal = 'left'
    elif center_x > 2 * width / 3:
        horizontal = 'right'
    else:
        horizontal = 'center'
    if center_y < height / 3:
        vertical = 'top'
    elif center_y > 2 * height / 3:
        vertical = 'bottom'
    else:
        vertical = 'middle'
    return f'{vertical}-{horizontal}'


class DeepSceneAnalyzer:
    def __init__(self):
        self.dino = GroundingDinoService()

    def analyze(self, image_id, detailed=True, threshold=0.20, progress=None, vocabulary=None):
        start = time.time()
        with connect() as conn:
            row = conn.execute('SELECT * FROM images WHERE id=?', (image_id,)).fetchone()
        if not row:
            raise ValueError('Image not found')
        image_path = Path(row['image_path'])
        if not image_path.exists():
            raise FileNotFoundError('The original uploaded image is missing')

        image = Image.open(image_path).convert('RGB')
        width, height = image.size
        detections = []
        labels = list(vocabulary or FAST_VOCABULARY)

        if progress:
            progress(0.15, 'Running whole-image object detection')
        full = self.dino.detect(
            image, labels, threshold,
            progress=lambda fraction: progress(0.15 + fraction * 0.25, f'Whole image: vocabulary batches {fraction:.0%}') if progress else None
        )
        detections.extend({'label': d['label'], 'confidence': d['confidence'], 'bbox': d['bbox'], 'method': 'whole-image'} for d in full)

        if detailed:
            if progress:
                progress(0.45, 'Running overlapping crop detection')
            tile_width = max(320, width // 2)
            tile_height = max(320, height // 2)
            y_starts=list(range(0, max(1, height - tile_height + 1), max(1, tile_height // 2)))
            x_starts=list(range(0, max(1, width - tile_width + 1), max(1, tile_width // 2)))
            if max(0, height-tile_height) not in y_starts:
                y_starts.append(max(0, height-tile_height))
            if max(0, width-tile_width) not in x_starts:
                x_starts.append(max(0, width-tile_width))
            tile_positions=[(top,left) for top in sorted(set(y_starts)) for left in sorted(set(x_starts))]
            tile_total=max(1,len(tile_positions))
            for tile_index,(top,left) in enumerate(tile_positions):
                    right = min(width, left + tile_width)
                    bottom = min(height, top + tile_height)
                    if right - left < 160 or bottom - top < 160:
                        continue
                    crop = image.crop((left, top, right, bottom))
                    detections_in_crop=self.dino.detect(
                        crop, labels, threshold,
                        progress=lambda fraction, tile_index=tile_index: progress(0.45 + ((tile_index+fraction)/tile_total)*0.30, f'Crop {tile_index+1}/{tile_total}: vocabulary batches {fraction:.0%}') if progress else None
                    )
                    for det in detections_in_crop:
                        x1, y1, x2, y2 = det['bbox']
                        detections.append({
                            'label': det['label'],
                            'confidence': det['confidence'],
                            'bbox': [x1 + left, y1 + top, x2 + left, y2 + top],
                            'method': 'overlapping-tile'
                        })

        detections = merge_duplicate_detections(detections)
        if progress:
            progress(0.75, 'Indexing object metadata')

        with connect() as conn:
            conn.execute('DELETE FROM object_records WHERE image_id=?', (image_id,))
            records = []
            for index, det in enumerate(detections, start=1):
                x1, y1, x2, y2 = [float(value) for value in det['bbox']]
                x1, x2 = max(0, min(x1, width)), max(0, min(x2, width))
                y1, y2 = max(0, min(y1, height)), max(0, min(y2, height))
                if x2 <= x1 or y2 <= y1:
                    continue
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2
                box_width = x2 - x1
                box_height = y2 - y1
                name = det['label'].strip()
                color = estimate_color(image, [x1, y1, x2, y2])
                attributes = {'color': color, 'visibility': 'visible'}
                object_id = f'{image_id}_{index:04d}'
                conn.execute(
                    '''INSERT INTO object_records
                    (image_id,object_id,object_name,canonical_label,synonyms,bbox_x1,bbox_y1,bbox_x2,bbox_y2,
                     center_x,center_y,width,height,confidence,color,attributes_json,visibility,scene_region,detection_method,detection_model)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (image_id, object_id, name, name.lower(), json.dumps([name.lower()]), x1, y1, x2, y2,
                     center_x, center_y, box_width, box_height, det['confidence'], color,
                     json.dumps(attributes), 'visible', scene_region(center_x, center_y, width, height),
                     det['method'], 'IDEA-Research/grounding-dino-tiny')
                )
                records.append({
                    'object_id': object_id, 'object_name': name, 'canonical_label': name.lower(),
                    'confidence': det['confidence'], 'bbox': [x1, y1, x2, y2], 'color': color,
                    'scene_region': scene_region(center_x, center_y, width, height),
                    'detection_method': det['method']
                })

        if progress:
            progress(1.0, 'Completed')
        return {
            'image_id': image_id,
            'image_path': str(image_path),
            'width': width,
            'height': height,
            'objects': records,
            'processing_seconds': round(time.time() - start, 2)
        }

    def targeted_search(self, image_id, query, threshold=0.15, detailed=True):
        with connect() as conn:
            row = conn.execute('SELECT * FROM images WHERE id=?', (image_id,)).fetchone()
        if not row:
            raise ValueError('Image not found')

        terms = normalize_query_terms(query)
        if not terms:
            terms = [term.strip() for term in query.lower().replace('find', '').replace('show', '').replace('images containing', '').replace('all', '').split('and') if term.strip()]
        phrases = []
        for term in terms:
            cleaned = term.strip(' ?,.')
            if cleaned:
                phrases.extend([cleaned, cleaned.rstrip('s')])
        phrases = list(dict.fromkeys(phrase for phrase in phrases if phrase))

        image = Image.open(row['image_path']).convert('RGB')
        detections = []
        for phrase in phrases:
            try:
                detections.extend(self.dino.detect(image, [phrase], threshold))
                if detailed:
                    width, height = image.size
                    tile_width = max(320, width // 2)
                    tile_height = max(320, height // 2)
                    for top in range(0, height, max(tile_height // 2, 1)):
                        for left in range(0, width, max(tile_width // 2, 1)):
                            right = min(width, left + tile_width)
                            bottom = min(height, top + tile_height)
                            crop = image.crop((left, top, right, bottom))
                            for det in self.dino.detect(crop, [phrase], threshold):
                                x1, y1, x2, y2 = det['bbox']
                                detections.append({'label': det['label'], 'confidence': det['confidence'], 'bbox': [x1 + left, y1 + top, x2 + left, y2 + top]})
                            if right == width and bottom == height:
                                break
                        if bottom == height:
                            break
            except Exception:
                continue

        detections = merge_duplicate_detections([
            {'label': d['label'], 'confidence': d['confidence'], 'bbox': d['bbox'], 'method': 'targeted-query'}
            for d in detections
        ])

        records = []
        with connect() as conn:
            for det in detections:
                x1, y1, x2, y2 = det['bbox']
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2
                name = det['label']
                color = estimate_color(image, det['bbox'])
                object_id = f'{image_id}_{uuid.uuid4().hex[:10]}'
                conn.execute(
                    '''INSERT INTO object_records
                    (image_id,object_id,object_name,canonical_label,synonyms,bbox_x1,bbox_y1,bbox_x2,bbox_y2,
                     center_x,center_y,width,height,confidence,color,attributes_json,visibility,scene_region,detection_method,detection_model)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (image_id, object_id, name, name.lower(), json.dumps([name.lower(), query.lower()]), x1, y1, x2, y2,
                     center_x, center_y, x2-x1, y2-y1, det['confidence'], color,
                     json.dumps({'color': color, 'visibility': 'visible', 'target_query': query}), 'visible',
                     scene_region(center_x, center_y, image.width, image.height), 'targeted-grounding-dino',
                     'IDEA-Research/grounding-dino-tiny')
                )
                records.append({'object_id': object_id, 'object_name': name, 'canonical_label': name.lower(), 'confidence': det['confidence'], 'bbox': det['bbox'], 'color': color})

        return records


def annotate_object_records(image_path, records, output_name):
    image = Image.open(image_path).convert('RGB')
    draw = ImageDraw.Draw(image)
    for index, record in enumerate(records, start=1):
        x1, y1, x2, y2 = record['bbox']
        label = f"{record['object_name']} #{index} {record['confidence']:.2f}"
        draw.rectangle([x1, y1, x2, y2], outline='#12D9FF', width=4)
        text_box = draw.textbbox((x1, y1), label)
        draw.rectangle([text_box[0], text_box[1]-2, text_box[2]+4, text_box[3]+2], fill='#020B2D')
        draw.text((x1+2, y1), label, fill='white')
    dest = ANNOTATED_DIR / output_name
    image.save(dest, quality=95)
    return str(dest)
