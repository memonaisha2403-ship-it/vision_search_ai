# Annotation Specification

Annotation coordinates use XYXY absolute pixels internally. XYWH and normalized center XYWH are exported views.

Valid annotations require:

- image and object/defect references
- provenance source
- image dimensions
- nonzero bounding geometry
- coordinates within final image bounds
- valid semantic class
- no duplicate object or defect identity

Manual edits create a new annotation version. Original/generated records are never overwritten silently.
