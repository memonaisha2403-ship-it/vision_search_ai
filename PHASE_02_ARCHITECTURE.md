# Visuforge AI - Phase 02 Architecture

## Scope

Phase 02 extends the existing Phase 01 image platform with a reproducible synthetic image generation engine for industrial quality inspection.

## Existing Integration

Phase 02 reuses:

- SQLite database connection and migrations
- Existing uploaded/image storage conventions
- Phase 01 Streamlit navigation and dark interface
- FastAPI application
- Phase 01 source attribution and family concepts

## Backend Modules

- `backend/generators/base_generator.py`: shared generator interface
- `procedural_generator.py`: scene orchestration
- `object_generator.py`: industrial component geometry
- `defect_generator.py`: scratch, dent, crack and assembly defects
- `background_generator.py`: workbench and inspection surfaces
- `lighting_generator.py`: brightness, contrast and shadows
- `variation_generator.py`: difficulty and visual variation
- `ground_truth_generator.py`: JSON, COCO and YOLO annotations
- `image_validator.py`: file, dimension and annotation validation
- `batch_generator.py`: batch jobs and partial recovery
- `seed_manager.py`: deterministic seed derivation
- `backend/services/generation_service.py`: database/API orchestration

## Ground Truth Ownership

Ground truth is created from generation parameters and rendering coordinates, not inferred with a model. Coordinates are converted to final image pixels and normalized for exported formats.
