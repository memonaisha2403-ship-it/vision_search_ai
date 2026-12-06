# Phase 04 - Visual Question Generation

Phase 04 generates counting, localization, comparison, spatial and multi-object questions from trusted Phase 02/03 annotations.

## Run

```bash
cd /Users/aynul/visionsearch-ai
.venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8501
.venv/bin/uvicorn api:app --app-dir /Users/aynul/visionsearch-ai --host 127.0.0.1 --port 8000
.venv/bin/python -m pytest -q
```

## Core Rules

- Answers are independent calculations over object and defect geometry.
- No evaluated multimodal model establishes reference answers.
- Duplicate questions are blocked by canonical keys.
- Spatial questions require a separated axis relation.
- Equal-area comparisons are rejected.
- Validation records are persisted in `question_validation_logs`.
