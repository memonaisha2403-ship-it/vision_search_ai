# Deployment

## Docker Compose

1. Copy `.env.example` to `.env`.
2. Set `VISUFORGE_API_KEY` for optional API protection.
3. Run `docker compose up --build`.
4. Open the UI and API documentation endpoints.

Persistent volumes store SQLite data, uploads and exports. Add TLS and identity/authentication before internet exposure.
