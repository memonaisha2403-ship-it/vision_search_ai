from pathlib import Path

from .bounding_box import BoundingBox


VALID_DEFECT_CLASSES = {
    'scratch', 'crack', 'dent', 'corrosion', 'surface corrosion', 'discoloration',
    'deformation', 'missing component', 'misalignment', 'broken component', 'incorrect assembly'
}


class AnnotationValidator:
    def validate(self, image_record, annotation_record, object_rows, defect_rows, polygon_rows=None, mask_rows=None):
        errors = []
        structural = True
        geometric = True
        provenance = True
        referential = True

        image_path = Path(image_record['image_path'])
        if not image_path.exists():
            structural = False
            errors.append({'code': 'missing_image', 'severity': 'critical', 'message': 'Image file does not exist'})

        width = int(image_record['width']); height = int(image_record['height'])

        if int(annotation_record.get('width') or 0) != width or int(annotation_record.get('height') or 0) != height:
            geometric = False
            errors.append({'code': 'dimension_mismatch', 'severity': 'high', 'message': 'Annotation dimensions do not match image'})

        object_ids = set()
        for row in object_rows:
            object_ids.add(row['id'])
            bbox = BoundingBox(row['bbox_x1'], row['bbox_y1'], row['bbox_x2'], row['bbox_y2'])
            bbox_errors = bbox.validate(width, height)
            if bbox_errors:
                geometric = False
                errors.append({'code': 'invalid_object_bbox', 'severity': 'high', 'message': '; '.join(bbox_errors), 'target_id': row['id']})
            if not row['class_name']:
                structural = False
                errors.append({'code': 'missing_object_class', 'severity': 'high', 'message': 'Object class is missing', 'target_id': row['id']})

        for row in defect_rows:
            if row['defect_class'] not in VALID_DEFECT_CLASSES:
                structural = False
                errors.append({'code': 'invalid_defect_class', 'severity': 'high', 'message': f"Invalid defect class: {row['defect_class']}", 'target_id': row['id']})
            bbox = BoundingBox(row['bbox_x1'], row['bbox_y1'], row['bbox_x2'], row['bbox_y2'])
            bbox_errors = bbox.validate(width, height)
            if bbox_errors:
                geometric = False
                errors.append({'code': 'invalid_defect_bbox', 'severity': 'high', 'message': '; '.join(bbox_errors), 'target_id': row['id']})
            affected = row.get('affected_object_id')
            if affected and affected not in object_ids:
                referential = False
                errors.append({'code': 'invalid_defect_reference', 'severity': 'high', 'message': 'Defect references a missing object', 'target_id': row['id']})
            if not row['provenance']:
                provenance = False
                errors.append({'code': 'missing_provenance', 'severity': 'high', 'message': 'Defect provenance is missing', 'target_id': row['id']})

        for row in polygon_rows or []:
            import json
            polygon = json.loads(row['polygon_json'])
            points = polygon if isinstance(polygon, list) else polygon.get('points', [])
            if len(points) < 3:
                geometric = False
                errors.append({'code': 'invalid_polygon', 'severity': 'high', 'message': 'Polygon needs at least three points', 'target_id': row['id']})

        for row in mask_rows or []:
            if int(row['width']) != width or int(row['height']) != height:
                geometric = False
                errors.append({'code': 'mask_dimension_mismatch', 'severity': 'high', 'message': 'Mask dimensions do not match image', 'target_id': row['id']})

        valid = not errors
        return {
            'valid': valid,
            'structurally_valid': structural,
            'geometrically_valid': geometric,
            'provenance_valid': provenance,
            'referential_valid': referential,
            'errors': errors
        }
