# Phase 01 Test Report

Automated tests cover:

- Successful image upload metadata extraction
- Exact and perceptual duplicate detection
- Unsupported format rejection
- Corrupt image rejection
- Family assignment and metadata search
- Existing project regression tests

Run:

```powershell
pytest -q
```

Real-file acceptance testing should record PASS, FAIL or NOT TESTED for each user-submitted image after opening it in the Streamlit application.
