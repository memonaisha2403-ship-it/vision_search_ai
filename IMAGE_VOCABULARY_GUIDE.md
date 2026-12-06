# Object Vocabulary Guide

## Catalog

The curated object catalog is stored in `services/object_vocabulary.py` and currently has **1,214 unique labels** across workspace, furniture, kitchen, food, bathroom, clothing, tools, industrial parts, electronics, office/document, medical/lab, vehicles, construction, agriculture, sports, instruments, nature, retail, safety, home, hospitality, marine/aviation and raw materials.

Aliases include Hindi and Gujarati terms for common items such as mouse, bottle, laptop, chair and keyboard.

## Scan Profiles

- Fast (97): common classes for regular scans and batches.
- Expanded (1,214): full catalog; Grounding DINO receives chunks of at most 12 phrases to avoid tokenizer truncation.
- Custom: image scanner accepts a comma-separated custom prompt set.

Expanded inference is computationally expensive. At the configured chunk size, a full image requires 102 model passes; detailed tiling multiplies this. Use a GPU or limit Expanded runs to selected images.

## Safe Extension

Add canonical noun phrases to `_BASE_PHRASES`, run catalog uniqueness tests, and add aliases in `ALIASES`. Do not add a candidate to the catalog and claim it will always be detected; results depend on image evidence, prompt wording, threshold and model limitations.
