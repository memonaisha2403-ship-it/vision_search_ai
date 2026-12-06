# CODEFORGE AI Architecture

## Workspace boundary

CODEFORGE AI is developed under `codeforge/` because the repository root is an
existing, tested VisionSearch application with its own API, dashboard,
dependencies, SQLite database, and Docker Compose deployment. This boundary
preserves those working features and avoids silently repurposing their data.

## Target components

- `backend/app/api`: FastAPI REST routers and request/response validation.
- `backend/app/core`: configuration, database session, and logging.
- `backend/app/models`: SQLAlchemy records for repositories, tasks, runs, and
  exports; SQLite locally with a configurable PostgreSQL URL.
- `backend/app/repository`: GitHub URL validation, bounded Git cloning,
  traversal-checked repository ZIP uploads, and the repository intelligence
  pipeline (`analyzer`, `symbols`, `dependencies`, `architecture`, `context`).
- `backend/app/task_engine`: deterministic code-intelligence findings and task
  discovery.
- `backend/app/opportunity_engine`: model-generated feature opportunities
  checked against analyzed files, symbols, and declared dependencies, with
  within-report distinctness scoring.
- `backend/app/solution_engine`: model-provider interface use and patch validation.
- `backend/app/testing_engine`: generated pytest artifacts and result parsing.
- `backend/app/execution_engine`: Docker-only execution with resource limits,
  network disabled, and strict path confinement.
- `backend/app/validation_engine`: transparent completeness and reproducibility
  checks.
- `backend/app/export_engine`: JSON and ZIP benchmark packages.
- `frontend`: React, TypeScript, and Tailwind dashboard using real API responses.

## Data flow

1. Validate a GitHub repository URL and clone a pinned revision into an
   application-owned workspace using bounded, non-interactive Git operations.
2. Inventory bounded repository files and manifests without importing or
   executing source; parse bounded Jupyter JSON for code-cell source while
   ignoring notebook outputs.
3. Use Python `ast` on Python modules and notebook code cells, Tree-sitter,
   GitPython, and NetworkX to report symbols,
   routes, dependencies and versions, tests, repository revision, and local
   module relationships. Extract bounded, secret-redacted context for later
   opportunity discovery.
4. Discover feature opportunities from repository intelligence; validate every
   cited file, symbol, and dependency, calculate textual distinctness, and
   persist the report with the pinned repository revision.
5. Discover tasks from recorded intelligence evidence; label deterministic
   results as static analysis, not as AI-generated conclusions.
6. Use the explicitly configured model provider for solution/test generation;
   never synthesize success when credentials or a provider are unavailable.
7. Apply and verify generated changes only in a disposable copy. Run untrusted
   tests only in a Docker container with network disabled and bounded resources.
8. Store actual outputs and validation criteria, then export only recorded
   artifacts.

## Security boundaries

- Never interpolate user input into a shell command; pass Git arguments as an
  argument vector and validate the repository host and URL form.
- Do not execute code during ingestion, analysis, patch generation, or export.
- Keep imported repositories outside the application source tree and enforce
  per-file, repository-size, and clone-time limits.
- Docker is mandatory for executing imported code. If Docker is missing, return
  an explicit unavailable error; never fall back to host execution.
- Run containers with no network, dropped capabilities, read-only root,
  non-root user, memory/CPU/PID limits, and a hard timeout where supported.
- Keep API tokens in environment configuration and never include them in logs or
  benchmark archives.

## Database and operations

Use SQLAlchemy 2 with SQLite for local development and PostgreSQL through
`DATABASE_URL` for deployments. Persist records and paths/metadata, not secrets.
The current startup creates the schema with SQLAlchemy `create_all`; a
versioned migration system must be added before evolving a production database.
When an older repository analysis report is read or used for task discovery, it
is regenerated from the stored checkout and persisted in the current report
schema. Missing or revision-mismatched checkouts return an explicit error.
Run API and frontend independently in development; Docker Compose is the
deployment path when a Docker runtime is available.

## Decisions and constraints

- A separate subproject is safer than renaming or replacing the existing root
  README, requirements, app, or Compose services.
- Ollama is the default local model provider and requires no hosted API key;
  Anthropic remains an optional hosted provider.
- Static analysis may produce evidence-backed task candidates without a model;
  model-dependent generation must report unavailable without a working local or
  hosted provider.
- Feature-opportunity scores measure textual distinctness within one generated
  report; they are not a measure of business value or implementation quality.
- Repository analysis is read-only and bounded. Unsupported grammars, malformed
  manifests, and parse failures appear as report warnings rather than causing
  source execution or silently fabricating findings.
- Screenshots and live deployment evidence must be captured from a running
  application. They are not fabricated during scaffolding.
