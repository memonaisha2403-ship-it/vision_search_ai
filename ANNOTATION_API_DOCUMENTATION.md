# Annotation API Documentation

- `POST /api/annotations/generate`
- `GET /api/annotations`
- `GET /api/annotations/{id}`
- `PUT /api/annotations/{id}`
- `GET /api/annotations/{id}/history`
- `GET /api/annotations/{id}/bounding-boxes`
- `GET /api/annotations/{id}/polygons`
- `GET /api/annotations/{id}/masks`
- `POST /api/annotations/{id}/validate`
- `GET /api/annotations/validation/{run_id}`
- `GET /api/ground-truth/{image_id}`
- `POST /api/ground-truth/verify`
- `POST /api/annotations/export/coco`
- `POST /api/annotations/export/yolo`
- `POST /api/annotations/export/json`

Set `VISUFORGE_API_KEY` to require `x-api-key` on `/api/*` routes.
