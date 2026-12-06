class AnswerEngine:
    @staticmethod
    def count(objects, class_name=None):
        if class_name:
            objects=[o for o in objects if o['class_name'].lower()==class_name.lower()]
        return len(objects)

    @staticmethod
    def count_defects(defects, defect_class=None):
        if defect_class:
            defects=[d for d in defects if d['defect_class'].lower()==defect_class.lower()]
        return len(defects)

    @staticmethod
    def nearest(objects, target_id):
        target=next((o for o in objects if o['id']==target_id),None)
        if not target:
            return None
        tx=(target['bbox_x1']+target['bbox_x2'])/2
        ty=(target['bbox_y1']+target['bbox_y2'])/2
        candidates=[]
        for obj in objects:
            if obj['id']==target_id:
                continue
            ox=(obj['bbox_x1']+obj['bbox_x2'])/2
            oy=(obj['bbox_y1']+obj['bbox_y2'])/2
            distance=((tx-ox)**2+(ty-oy)**2)**0.5
            candidates.append((distance,obj))
        if not candidates:
            return None
        distance,obj=min(candidates,key=lambda item:item[0])
        ties=[o for d,o in candidates if abs(d-distance)<1e-6]
        if len(ties)==1:
            return obj
        return None

    @staticmethod
    def relation(objects, target_id, axis):
        target=next((o for o in objects if o['id']==target_id),None)
        if not target:
            return None
        tc=(target['bbox_x1']+target['bbox_x2'])/2 if axis=='left-right' else (target['bbox_y1']+target['bbox_y2'])/2
        left=[]
        right=[]
        for obj in objects:
            if obj['id']==target_id:
                continue
            oc=(obj['bbox_x1']+obj['bbox_x2'])/2 if axis=='left-right' else (obj['bbox_y1']+obj['bbox_y2'])/2
            if oc < tc:
                left.append(obj)
            elif oc > tc:
                right.append(obj)
        if left and not right:
            return 'left' if axis=='left-right' else 'above'
        if right and not left:
            return 'right' if axis=='left-right' else 'below'
        return None
