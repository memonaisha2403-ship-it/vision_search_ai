from dataclasses import dataclass


@dataclass
class DefectAnnotation:
    defect_id: str
    source_defect_id: str
    affected_object_id: str | None
    defect_class: str
    severity: str
    bbox: list[float]
    provenance: str

    def to_dict(self):
        return {'defect_id': self.defect_id, 'source_defect_id': self.source_defect_id, 'affected_object_id': self.affected_object_id, 'defect_class': self.defect_class, 'severity': self.severity, 'bbox': self.bbox, 'provenance': self.provenance}
