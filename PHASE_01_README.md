# Visuforge AI - Phase 01

Phase 01 adds real uploaded-image discovery and dataset preparation to the existing VisionSearch AI application.

## Features

- Multi-file and ZIP uploads
- SHA-256 exact duplicate detection
- Perceptual 32-bit pHash duplicate detection
- Image dimensions, format, size and quality checks
- Configurable image families
- Dataset grouping and JSON export
- Tagging, source attribution and license status
- Metadata search with filters and pagination
- Search history
- Grid/list gallery views
- Provider-independent external search hooks

External image providers are not connected automatically. No scraped or falsely licensed images are indexed.

## Launch

```powershell
cd C:\path\to\visionsearch-ai
.venv\Scripts\Activate.ps1
streamlit run app.py
```

API:

```powershell
uvicorn api:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation.

## Test

```powershell
pytest -q
```
