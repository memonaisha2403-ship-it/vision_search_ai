# Phase 01 Database Schema

Existing `images` rows are extended with:

- `sha256`
- `phash`
- `format`
- `quality_status`
- `quality_score`
- `family_id`
- `dataset_id`
- `source_type`
- `source_name`
- `source_url`
- `attribution`
- `license_status`
- `preview_path`

New tables:

- `image_families`
- `image_tags`
- `datasets`
- `dataset_images`
- `image_sources`
- `image_processing_jobs`
- `search_history`

Indexes cover family, SHA-256, processing status, dataset membership, tags and sources.
