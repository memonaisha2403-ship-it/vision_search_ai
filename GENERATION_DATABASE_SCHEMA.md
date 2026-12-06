# Generation Database Schema

Phase 02 tables:

- `generation_jobs`: batch lifecycle and progress
- `generation_configs`: reusable named configurations
- `synthetic_images`: generated files and validation state
- `synthetic_objects`: rendered object metadata
- `synthetic_defects`: injected defect metadata
- `image_annotations`: JSON, COCO and YOLO annotation records
- `generator_versions`: generator release IDs
- `generation_logs`: job events and errors

Existing Phase 01 tables are preserved. Synthetic records use foreign keys and cascade where appropriate.
