import hashlib
from pathlib import Path

import numpy as np
from PIL import Image


class SegmentationAnnotation:
    @staticmethod
    def create_binary_mask(width, height, polygons=None, bbox=None):
        mask = np.zeros((height, width), dtype=np.uint8)
        if bbox:
            x1, y1, x2, y2 = [int(max(0, round(v))) for v in bbox]
            x2 = min(width, x2); y2 = min(height, y2)
            if x2 > x1 and y2 > y1:
                mask[y1:y2, x1:x2] = 1
        if polygons:
            from PIL import ImageDraw
            rendered = Image.fromarray(mask * 255, mode='L')
            draw = ImageDraw.Draw(rendered)
            for polygon in polygons:
                points = [(int(x), int(y)) for x, y in polygon]
                if len(points) >= 3:
                    draw.polygon(points, fill=255)
            mask = np.asarray(rendered)
            mask = (mask > 127).astype(np.uint8)
        return mask

    @staticmethod
    def save_mask(mask, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(mask.astype(np.uint8) * 255, mode='L').save(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return str(path), digest

    @staticmethod
    def validate(mask, width, height):
        if mask.shape != (height, width):
            return [f'Mask dimensions {mask.shape} do not match {(height, width)}']
        values = set(np.unique(mask).tolist())
        if not values.issubset({0, 1}):
            return ['Mask contains labels outside binary values 0 and 1']
        if 1 not in values:
            return ['Binary mask is empty']
        return []
