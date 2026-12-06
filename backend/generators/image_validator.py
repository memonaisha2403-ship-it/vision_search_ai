import hashlib
import json
from PIL import Image


class ImageValidator:
    def validate(self, image_path, width, height, ground_truth):
        reasons = []
        try:
            image = Image.open(image_path)
            image.verify()
        except Exception as exc:
            return {'valid': False, 'reasons': [f'Image cannot be opened: {exc}']}

        try:
            image = Image.open(image_path)
            if image.size != (width, height):
                reasons.append(f'Dimension mismatch: {image.size} != {(width, height)}')
        except Exception as exc:
            reasons.append(str(exc))

        objects = ground_truth.get('objects', [])
        defects = ground_truth.get('defects', [])
        if not objects:
            reasons.append('Ground truth contains no objects')

        for record in objects + defects:
            bbox = record.get('bbox', [])
            if len(bbox) != 4:
                reasons.append('Annotation is missing a four-value bounding box')
                continue
            x1, y1, x2, y2 = bbox
            if x1 < 0 or y1 < 0 or x2 > width or y2 > height or x2 <= x1 or y2 <= y1:
                reasons.append('Bounding box is outside image bounds')

        if defects:
            for defect in defects:
                if not defect.get('defect_type'):
                    reasons.append('Defect label is missing')

        return {'valid': not reasons, 'reasons': reasons}
