class EvidenceBuilder:
    @staticmethod
    def build(objects=None, defects=None, relation=None):
        objects = objects or []
        defects = defects or []
        evidence_objects=[]
        for obj in objects:
            evidence_objects.append({
                'object_id':obj['id'],
                'class_name':obj['class_name'],
                'bbox':[obj['bbox_x1'],obj['bbox_y1'],obj['bbox_x2'],obj['bbox_y2']],
                'center':[(obj['bbox_x1']+obj['bbox_x2'])/2,(obj['bbox_y1']+obj['bbox_y2'])/2]
            })
        return {
            'objects':evidence_objects,
            'defects':[{'defect_id':d['id'],'defect_class':d['defect_class'],'bbox':[d['bbox_x1'],d['bbox_y1'],d['bbox_x2'],d['bbox_y2']],'severity':d['severity']} for d in defects],
            'relation':relation
        }
