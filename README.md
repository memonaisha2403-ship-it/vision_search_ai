# VisionSearch AI

VisionSearch AI is a runnable Streamlit prototype for real CLIP + Grounding DINO image search and an independently validated synthetic visual-task benchmark for everyday desk objects.

## Features

- Multi-image upload, local storage, SQLite persistence, lazy/cached model loading
- CLIP semantic ranking and Grounding DINO text-conditioned detections
- AND-object filtering and detection-thresholded annotations
- Procedural synthetic workspace scenes with fixed seeds and JSON ground truth
- Counting, identification, localization, spatial, comparison, color and multi-object questions
- Independent ground-truth computation and validation reports
- Provider-independent OpenAI-compatible model evaluation interface
- CSV, JSON and benchmark ZIP exports
- 1,214-label object vocabulary with fast and expanded scan profiles
- Deep scene detection in tokenizer-safe 12-label prompt batches
- Phase 01-04 owner documentation and deployment checklists

## macOS setup

```bash
cd /Users/aynul/visionsearch-ai
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

## Windows setup (PowerShell)

```powershell
cd C:\path\to\visionsearch-ai
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

## Windows Command Prompt

```bat
cd C:\path\to\visionsearch-ai
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).

## First-run model downloads

CLIP (`openai/clip-vit-base-patch32`) and Grounding DINO (`IDEA-Research/grounding-dino-tiny`) download into the Hugging Face cache on first scan. Allow 5–15 minutes depending on network and hardware. Both use CUDA when detected, otherwise CPU. Model status and errors are shown in Settings and the Scanner page. No fake detections are displayed when loading fails.

## Object Vocabulary Profiles

The catalog contains 1,214 unique object labels. Fast scans use 97 common object classes. Expanded scans run the full catalog in 12-label prompts. A full-catalog scan needs about 102 Grounding DINO passes per image before any tiled detail scan, so use Fast for batches and Expanded for selected complex images. See [IMAGE_VOCABULARY_GUIDE.md](IMAGE_VOCABULARY_GUIDE.md).

## Live model evaluation

Add values to `.env`:

```dotenv
VISION_API_PROVIDER=openai
VISION_API_KEY=your-key
VISION_API_MODEL=gpt-4o-mini
```

Restart Streamlit. If provider/key are absent, evaluation is explicitly disabled.

## Testing

```bash
pytest -q
```

## Owner Handover

See [OWNER_HANDOVER.md](OWNER_HANDOVER.md) for clean setup, operational limits, backup guidance, deployment boundaries and the release acceptance checklist. See [FEATURE_GUIDE.md](FEATURE_GUIDE.md) for a feature map.

## Quick testing flow

1. Open **Synthetic Image Studio**, generate 100 scenes with seed `2026`.
2. Open **Visual Task Factory** and generate tasks.
3. Open **Ground Truth Validation** and run validation.
4. Upload 10 images, then open **Image Scanner** and scan them.
5. Open **Intelligent Search**, try `mouse`, `keyboard`, `water bottle`, or `mouse and keyboard`.
6. Open **Analytics and Reports** and create the benchmark ZIP.

## Data locations

- Uploaded originals: `data/uploads`
- Annotated previews: `data/annotated`
- Synthetic scenes: `data/synthetic`
- Exports: `data/exports`
- SQLite database: `database/visionsearch.db`

Never commit `.env` or downloaded model weights/API keys.
