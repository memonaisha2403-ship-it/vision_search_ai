# Phase 04 Architecture

Modules:

- `question_engine/answer_engine.py`
- `evidence_builder.py`
- `ambiguity_detector.py`
- `question_generator.py`
- `difficulty_engine.py`
- `validation_engine.py`
- `exporter.py`

Question types:

- counting
- localization
- object comparison
- spatial reasoning
- multi-object reasoning

All answers are calculated from annotation bounding boxes and generator labels. Duplicate questions are canonicalized from normalized templates and evidence object IDs. Ambiguous spatial questions are rejected unless a deterministic axis margin exists.
