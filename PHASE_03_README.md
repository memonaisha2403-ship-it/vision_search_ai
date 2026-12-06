# Phase 03 - Ground Truth & Annotation Intelligence

Phase 03 adds trusted Phase 02 annotation extraction, geometry validation, versioned manual reviews, audit history, segmentation primitives and COCO/YOLO/JSON exports.

## Launch

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
uvicorn api:app --host 127.0.0.1 --port 8000
```

## Docker

```bash
docker compose up --build
```

UI: `http://localhost:8501`
API: `http://localhost:8000/docs`
Health: `http://localhost:8000/health`
