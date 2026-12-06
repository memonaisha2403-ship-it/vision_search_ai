class AmbiguityDetector:
    @staticmethod
    def spatial_axis(objects, axis, target_id):
        target=next((o for o in objects if o['id']==target_id),None)
        if not target:
            return True, 'Target object is missing'
        tc=(target['bbox_x1']+target['bbox_x2'])/2 if axis=='left-right' else (target['bbox_y1']+target['bbox_y2'])/2
        candidates=[]
        for obj in objects:
            if obj['id']==target_id:
                continue
            oc=(obj['bbox_x1']+obj['bbox_x2'])/2 if axis=='left-right' else (obj['bbox_y1']+obj['bbox_y2'])/2
            if abs(oc-tc) >= max(12.0,(target['bbox_x2']-target['bbox_x1'])*0.10 if axis=='left-right' else (target['bbox_y2']-target['bbox_y1'])*0.10):
                candidates.append(obj)
        if len(candidates)==1:
            return False, ''
        if len(candidates)==0:
            return True, 'No unambiguous spatial candidate'
        return True, 'Multiple objects qualify for a directional relation'

    @staticmethod
    def duplicate_signature(question_type, canonical_key):
        return f'{question_type}:{canonical_key}'
