# Visuforge AI Owner Handover

## Scope

Visuforge combines Phase 01 image discovery, Phase 02 synthetic industrial image generation, Phase 03 grounded annotations, and Phase 04 deterministic visual questions.

## Local Development

```bash
cd /Users/aynul/visionsearch-ai
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m pytest -q
.venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Run the API separately:

```bash
.venv/bin/uvicorn api:app --app-dir . --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8501/`; API docs: `http://127.0.0.1:8000/docs`.

## Object Scanning Profiles

- Fast profile: 97 common object classes, recommended for multi-image upload batches.
- Expanded profile: 1,214 unique classes, sent as 12 labels per Grounding DINO inference prompt.
- Full catalog costs approximately 102 detector passes per image and per scale. Deep multi-scale scans run additional crops. Expanded mode is best for selected images, not large batches on CPU.
- Adjust `DINO_LABEL_BATCH_SIZE` from 1 to 24 in `.env`; a smaller number may improve prompt clarity but increases inference calls. A larger number reduces calls but may be truncated by model token limits; 12 is the tested default.
- Detection remains model-dependent. A catalog entry is a candidate prompt, not a guarantee of detection.

## VS Code Python Interpreter

Select the project interpreter at `.venv/bin/python` (macOS/Linux) or `.venv\\Scripts\\python.exe` (Windows). If the editor reports missing `torch` or `transformers` while tests/inference work, it is commonly analyzing with a different Python environment.

## Data and Exports

- SQLite: `database/visionsearch.db`
- User images: `data/uploads/`
- Synthetic images and labels: `data/synthetic_phase02/`
- Export artifacts: `data/exports/`
- Back up the database and data directories together.

## Security and Deployment

Set `VISUFORGE_API_KEY` before exposing API routes. Do not expose the local Streamlit service directly to the public internet without authentication, TLS, reverse proxy, backups and monitoring. Never commit `.env`.

Docker Compose source is included. Docker and Node.js were unavailable in the authoring environment, so container and React builds still require owner-side verification. Current persistence is SQLite; PostgreSQL migration is not implemented.

## Handover Acceptance Checklist

- [ ] Create a clean Python 3.12 environment and install requirements.
- [ ] Run `pytest -q` and record output.
- [ ] Launch Streamlit and FastAPI; verify health and docs.
- [ ] Upload licensed sample photographs and try Fast and Expanded detection.
- [ ] Check model cache/download status and CPU/GPU resource use.
- [ ] Generate a small synthetic batch, annotations and questions.
- [ ] Validate annotations and questions; inspect all evidence.
- [ ] Download JSON/COCO/YOLO/benchmark exports and inspect contents.
- [ ] Configure API key and test unauthorized/authorized requests.
- [ ] Run Docker/Compose and frontend production build on a machine with Docker/Node.
