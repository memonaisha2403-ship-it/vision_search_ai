# Phase 04 Audit

## Existing Architecture

- Phase 01: SQLite image discovery, families, datasets and uploads.
- Phase 02: deterministic procedural industrial image generation.
- Phase 03: annotation records, validation runs, versions and COCO/YOLO/JSON exports.
- Frontend: Streamlit, not React.
- Backend: FastAPI.
- Database: SQLite with migration-safe `CREATE TABLE IF NOT EXISTS` startup initialization.

## Integration Constraints

- Phase 04 remains additive.
- Questions use Phase 02/03 object and defect metadata as trusted evidence.
- No multimodal model is used to calculate or verify answers.
- Existing SQLite foreign-key and transaction conventions are reused.
- PostgreSQL and Redis/Celery are deployment targets, not present in the local implementation.
