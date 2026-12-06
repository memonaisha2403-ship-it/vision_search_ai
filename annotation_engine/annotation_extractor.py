import json

from database.db import connect


class AnnotationExtractor:
    def from_synthetic_image(self, image_id):
        with connect() as conn:
            image = conn.execute('SELECT * FROM synthetic_images WHERE id=?',(image_id,)).fetchone()
            if not image:
                return None
            objects = [dict(r) for r in conn.execute('SELECT * FROM synthetic_objects WHERE image_id=?',(image_id,)).fetchall()]
            defects = [dict(r) for r in conn.execute('SELECT * FROM synthetic_defects WHERE image_id=?',(image_id,)).fetchall()]
        return {'image': dict(image), 'objects': objects, 'defects': defects}
