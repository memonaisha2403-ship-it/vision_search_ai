import uuid

import numpy as np
from PIL import Image, ImageDraw


OBJECT_TYPES = ['circular component', 'rectangular component', 'metal plate', 'screw', 'bolt', 'nut', 'gear', 'mechanical assembly', 'electronic component', 'circuit board']
COLORS = {
    'steel': (150, 155, 160), 'aluminum': (190, 194, 196), 'black': (42, 46, 48),
    'copper': (178, 112, 63), 'green': (43, 115, 78), 'blue': (66, 103, 145)
}


class ObjectGenerator:
    def generate(self, image, rng, count, difficulty):
        draw = ImageDraw.Draw(image, 'RGBA')
        width, height = image.size
        objects = []
        placed = []

        for index in range(count):
            category = rng.choice(OBJECT_TYPES)
            material = rng.choice(list(COLORS))
            color = COLORS[material]
            base = min(width, height)
            obj_w = rng.randint(max(24, base // 10), max(36, base // 4))
            obj_h = rng.randint(max(20, base // 12), max(32, base // 4))
            if category in ('circular component', 'nut'):
                obj_w = obj_h = rng.randint(max(30, base // 10), max(42, base // 5))

            for _ in range(40):
                x1 = rng.randint(max(8, width // 40), max(9, width - obj_w - 8))
                y1 = rng.randint(max(8, height // 40), max(9, height - obj_h - 8))
                x2, y2 = x1 + obj_w, y1 + obj_h
                overlap = sum(1 for bx1, by1, bx2, by2 in placed if not (x2 < bx1 or x1 > bx2 or y2 < by1 or y1 > by2))
                if difficulty != 'hard' and overlap:
                    continue
                break

            rotation = rng.choice([0, 0, 0, 15, -15, 30, -30])
            shape = 'circle' if category in ('circular component', 'nut', 'bolt') else 'rectangle'
            shape_image = Image.new('RGBA', (obj_w + 20, obj_h + 20), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shape_image)
            box = (10, 10, 10 + obj_w, 10 + obj_h)

            if shape == 'circle':
                sd.ellipse(box, fill=(*color, 255), outline=(28, 32, 35, 255), width=max(2, base // 180))
                if category in ('nut', 'gear'):
                    radius = min(obj_w, obj_h) // 5
                    sd.ellipse((box[2]//2-radius+10, box[3]//2-radius+10, box[2]//2+radius+10, box[3]//2+radius+10), fill=(30, 34, 36, 255))
            elif category == 'gear':
                sd.ellipse(box, fill=(*color, 255), outline=(28, 32, 35, 255), width=2)
                sd.ellipse((box[0]+obj_w//3, box[1]+obj_h//3, box[2]-obj_w//3, box[3]-obj_h//3), fill=(35, 38, 40, 255))
            elif category == 'circuit board':
                sd.rounded_rectangle(box, 6, fill=(35, 120, 76, 255), outline=(20, 50, 38, 255), width=3)
                for px in range(box[0]+8, box[2]-8, max(10, obj_w//5)):
                    sd.ellipse((px, box[1]+8, px+5, box[1]+13), fill=(210, 180, 70, 255))
            else:
                sd.rounded_rectangle(box, 5, fill=(*color, 255), outline=(38, 42, 44, 255), width=max(2, base // 200))

            if rotation:
                shape_image = shape_image.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
            paste_x = int(x1 - 10)
            paste_y = int(y1 - 10)
            image.paste(shape_image, (paste_x, paste_y), shape_image)

            bounds = shape_image.getbbox()
            if bounds:
                final_x1 = max(0, paste_x + bounds[0])
                final_y1 = max(0, paste_y + bounds[1])
                final_x2 = min(width, paste_x + bounds[2])
                final_y2 = min(height, paste_y + bounds[3])
            else:
                final_x1, final_y1, final_x2, final_y2 = x1, y1, x2, y2

            object_id = str(uuid.uuid4())
            objects.append({
                'id': object_id,
                'category': category,
                'shape': shape,
                'material': material,
                'color': material,
                'bbox': [final_x1, final_y1, final_x2, final_y2],
                'rotation': float(rotation),
                'scale': round(obj_w / max(base, 1), 4),
                'visibility': 1.0,
                'metadata': {'size': [obj_w, obj_h]}
            })
            placed.append((final_x1, final_y1, final_x2, final_y2))

        return objects
