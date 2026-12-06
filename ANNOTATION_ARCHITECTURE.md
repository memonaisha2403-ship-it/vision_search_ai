# Annotation Architecture

Phase 03 extracts trusted object and defect metadata from Phase 02. XYXY coordinates are internal; XYWH and normalized center XYWH are exports. Annotation objects are persisted independently and manual changes create immutable version rows.

Exports use real database records and real synthetic image files. No multimodal model establishes reference labels.
