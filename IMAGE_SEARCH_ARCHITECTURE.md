# Image Search Architecture

Phase 01 uses the existing SQLite-backed upload pipeline as its source of truth.

## Flow

1. Upload or ZIP import
2. Format and corruption validation
3. SHA-256 and perceptual duplicate checks
4. Preview generation and quality analysis
5. Metadata, family, source and dataset persistence
6. Metadata and tag search
7. Streamlit or REST API presentation

## Core Modules

- `services/visuforge_service.py`: processing, duplicate detection, search and ZIP import
- `database/db.py`: schema and migration
- `api.py`: provider-independent REST API
- `app.py`: Streamlit dashboard and management UI

## External Providers

External providers must implement a provider adapter that returns locally downloaded image bytes plus source URL, attribution and license status. Raw website scraping is not used.
