# Phase 03 Architecture

## Modules

- `annotation_engine/base_annotation.py`
- `object_annotation.py`
- `defect_annotation.py`
- `bounding_box.py`
- `polygon_annotation.py`
- `segmentation_annotation.py`
- `coordinate_transform.py`
- `annotation_extractor.py`
- `annotation_validator.py`
- `ground_truth_builder.py`
- `annotation_exporter.py`
- `annotation_auditor.py`

## Data Flow

1. Read trusted Phase 02 synthetic image metadata.
2. Build immutable object and defect annotations.
3. Persist one current annotation project and versioned records.
4. Validate image, dimensions, references, geometry and provenance.
5. Review or manually correct annotations.
6. Preserve original/generated ground truth and audit every correction.
7. Export custom JSON, COCO or YOLO data.
