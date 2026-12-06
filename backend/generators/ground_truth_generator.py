import json


class GroundTruthGenerator:
    def build(self, image_id, seed, version, width, height, config, objects, defects):
        ground_truth = {
            'image_id': image_id,
            'image_width': width,
            'image_height': height,
            'seed': seed,
            'generator_version': version,
            'family': config.get('family_name', 'Industrial Quality Inspection'),
            'config': config,
            'objects': objects,
            'defects': defects,
            'object_count': len(objects),
            'defect_count': len(defects)
        }

        coco = {
            'images': [{'id': image_id, 'width': width, 'height': height, 'file_name': f'{image_id}.{config.get("image_format", "png")}'}],
            'categories': [],
            'annotations': []
        }
        category_ids = {}
        for record in objects:
            category = record['category']
            if category not in category_ids:
                category_ids[category] = len(category_ids) + 1
            coco['categories'].append({'id': category_ids[category], 'name': category})
            x1, y1, x2, y2 = record['bbox']
            coco['annotations'].append({'id': len(coco['annotations']) + 1, 'image_id': image_id, 'category_id': category_ids[category], 'bbox': [x1, y1, x2-x1, y2-y1], 'area': (x2-x1)*(y2-y1), 'iscrowd': 0})
        coco['categories'] = list({item['id']: item for item in coco['categories']}.values())

        yolo = []
        for record in objects:
            category = record['category']
            category_index = list(category_ids).index(category) if category in category_ids else 0
            x1, y1, x2, y2 = record['bbox']
            cx = ((x1+x2)/2) / width
            cy = ((y1+y2)/2) / height
            bw = (x2-x1) / width
            bh = (y2-y1) / height
            yolo.append(f'{category_index} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}')
        for defect in defects:
            x1, y1, x2, y2 = defect['bbox']
            cx = ((x1+x2)/2) / width
            cy = ((y1+y2)/2) / height
            bw = (x2-x1) / width
            bh = (y2-y1) / height
            yolo.append(f'{len(category_ids)} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}')

        return ground_truth, coco, '\n'.join(yolo)
