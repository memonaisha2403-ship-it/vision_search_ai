def count_category(objects, category):
    return sum(o['category']==category and o['visible'] for o in objects)

def identify_at_left(objects, target_category):
    targets=[o for o in objects if o['category']==target_category and o['visible']]
    if not targets: return []
    target=min(targets,key=lambda o:o['center_x'])
    return sorted([o for o in objects if o['visible'] and o['center_x'] < target['center_x']],key=lambda o:target['center_x']-o['center_x'])

def spatial_relation(objects, category_a, category_b):
    a=next((o for o in objects if o['category']==category_a and o['visible']),None)
    b=next((o for o in objects if o['category']==category_b and o['visible']),None)
    if not a or not b: return None
    if abs(a['center_x']-b['center_x'])>abs(a['center_y']-b['center_y']):
        return 'right' if a['center_x']>b['center_x'] else 'left'
    return 'below' if a['center_y']>b['center_y'] else 'above'

def nearest_object(objects, category):
    target=next((o for o in objects if o['category']==category and o['visible']),None)
    if not target: return None
    candidates=[o for o in objects if o['object_id']!=target['object_id'] and o['visible']]
    if not candidates: return None
    nearest=min(candidates,key=lambda o:(o['center_x']-target['center_x'])**2+(o['center_y']-target['center_y'])**2)
    return nearest['category']

def objects_above(objects, target_category):
    target=next((o for o in objects if o['category']==target_category and o['visible']),None)
    if not target: return 0
    return sum(o['visible'] and o['center_y'] < target['center_y'] for o in objects)
