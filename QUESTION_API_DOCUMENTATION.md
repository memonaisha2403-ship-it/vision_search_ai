# Phase 04 Question API

- `POST /api/questions/generate?image_id=...`
- `POST /api/questions/batch?seed=2026&limit=100&question_count=20`
- `GET /api/questions`
- `GET /api/questions/statistics`
- `GET /api/questions/{question_id}`
- `POST /api/questions/{question_id}/validate`
- `GET /api/questions/{question_id}/validation`
- `POST /api/questions/export/json`
- `POST /api/questions/export/zip`

The API returns independent reference answers and evidence object/defect IDs. API-key middleware applies when `VISUFORGE_API_KEY` is set.
