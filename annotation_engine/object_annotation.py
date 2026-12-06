from dataclasses import dataclass
from .base_annotation import BaseAnnotation


@dataclass
class ObjectAnnotation(BaseAnnotation):
    object_id: str
    source_object_id: str
    class_name: str
    bbox: list[float]
    provenance: str

    def validate(self):
        return not self.object_id or not self.class_name or len(self.bbox) != 4

    def to_dict(self):
        return {'object_id': self.object_id, 'source_object_id': self.source_object_id, 'class_name': self.class_name, 'bbox': self.bbox, 'provenance': self.provenance}
