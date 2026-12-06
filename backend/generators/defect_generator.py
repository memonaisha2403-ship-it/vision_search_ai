import uuid

from PIL import ImageDraw


DEFECT_TYPES = ['scratch', 'crack', 'dent', 'surface corrosion', 'missing component', 'misalignment', 'discoloration', 'deformation', 'broken component', 'incorrect assembly']


class DefectGenerator:
    def generate(self, image, rng, objects, defect_count, defect_scale=1.0):
        draw = ImageDraw.Draw(image, 'RGBA')
        defects = []
        if not objects:
            return defects

        for _ in range(max(0, defect_count)):
            affected = rng.choice(objects)
            defect_type = rng.choice(DEFECT_TYPES)
            x1, y1, x2, y2 = affected['bbox']
            width = max(4, int((x2-x1) * rng.uniform(0.08, 0.32) * defect_scale))
            height = max(4, int((y2-y1) * rng.uniform(0.05, 0.20) * defect_scale))
            cx = rng.uniform(x1, x2)
            cy = rng.uniform(y1, y2)
            dx1 = max(0, int(cx-width/2)); dy1 = max(0, int(cy-height/2))
            dx2 = min(image.width, int(cx+width/2)); dy2 = min(image.height, int(cy+height/2))
            severity = rng.choice(['minor', 'moderate', 'severe'])

            if defect_type == 'scratch':
                draw.line((dx1, dy1, dx2, dy2), fill=(238, 238, 220, 220), width=max(2, width//8))
                draw.line((dx1+2, dy1+2, dx2+2, dy2+2), fill=(55, 55, 55, 180), width=1)
            elif defect_type == 'crack':
                draw.line((dx1, dy1, (dx1+dx2)//2, (dy1+dy2)//2, dx2, dy2), fill=(20, 20, 20, 230), width=max(2, width//10))
            elif defect_type == 'dent':
                draw.ellipse((dx1, dy1, dx2, dy2), fill=(70, 72, 70, 150), outline=(30, 30, 30, 220), width=2)
            elif defect_type == 'surface corrosion':
                for px in range(dx1, dx2, max(3, width//8)):
                    for py in range(dy1, dy2, max(3, height//8)):
                        draw.ellipse((px, py, px+5, py+5), fill=(120, 92, 38, rng.randint(180, 235)))
            elif defect_type in ('discoloration', 'deformation'):
                draw.ellipse((dx1, dy1, dx2, dy2), fill=(180, 72, 58, 150) if defect_type == 'discoloration' else (20, 20, 20, 100))
            elif defect_type in ('missing component', 'broken component', 'incorrect assembly'):
                draw.rectangle((dx1, dy1, dx2, dy2), outline=(220, 50, 50, 255), width=max(2, width//10))
                draw.line((dx1, dy1, dx2, dy2), fill=(220, 50, 50, 220), width=2)
            else:
                draw.line((dx1, dy2, dx2, dy1), fill=(235, 145, 45, 220), width=max(2, width//9))

            defects.append({
                'id': str(uuid.uuid4()),
                'defect_type': defect_type,
                'affected_object_id': affected['id'],
                'severity': severity,
                'bbox': [dx1, dy1, dx2, dy2],
                'metadata': {'rendered': True, 'scale': defect_scale}
            })
        return defects
