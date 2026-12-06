# CODEFORGE AI

CODEFORGE AI is an independent repository-to-benchmark application in this
workspace. It is intentionally isolated from the existing VisionSearch /
Visuforge application.

## Status and scope

The current implementation includes a FastAPI/SQLAlchemy service, GitHub
repository cloning, bounded ZIP repository uploads, static Python and Jupyter
code-cell AST analysis, Tree-sitter analysis for supported polyglot repositories,
dependency/version inventory, API/model/schema/test discovery, a NetworkX module graph, bounded
secret-redacted source context, evidence-backed task candidates, local Ollama
or Anthropic model-based task/patch/pytest generation, Docker-only test
execution, recorded validation reports, JSON/ZIP exports, and a React dashboard
that reads live API records.
The dashboard also includes an AI Studio chat for repository-grounded feature
ideas, code explanations, and benchmark-prompt drafting when a local Ollama
model or the Anthropic provider is ready.

There are important boundaries: static discovery currently emits Python
high-complexity and parse-error candidates; generative routes require an
available configured model; execution is unavailable unless Docker and the
configured runner image are available. Generated artifacts remain marked unverified until real sandbox
execution is recorded. Docker is not installed in the current development
environment, so no Docker sandbox run or runner-image build has been performed.
The React production build has been verified locally. This is a working
development baseline, not a claim that every hackathon acceptance criterion is
already production-ready.

## Local setup

From the existing workspace root:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r codeforge/requirements.txt
cp codeforge/.env.example codeforge/.env
```

The default model provider is local Ollama, so chat and AI generation do not
require a hosted API key. On macOS, install/start Ollama and download the
configured model:

```bash
brew install ollama
brew services start ollama
ollama pull qwen2.5-coder:3b
```

Set `MODEL_PROVIDER=anthropic` and
`ANTHROPIC_API_KEY` in `codeforge/.env` only if you prefer the hosted provider.
Do not commit `.env`. Keep Docker execution disabled until Docker is installed
and the runner image below has been built.

Start the API:

```bash
.venv/bin/uvicorn backend.app.main:app --app-dir codeforge --host 127.0.0.1 --port 8001
```

API health: `http://127.0.0.1:8001/health`. Interactive API documentation:
`http://127.0.0.1:8001/docs`.

In another terminal, start the frontend:

```bash
cd codeforge/frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5174`. The Vite proxy points to API port 8001; set
`CODEFORGE_API_TARGET` to use another backend address. If `CODEFORGE_API_KEY` is
configured on the API, enter it on Settings; the browser retains it only for
the current session.

## Docker test runner

Build the dedicated runner image:

```bash
docker build -f codeforge/docker/runner.Dockerfile \
  -t codeforge-python-runner:latest codeforge
```

Set `DOCKER_EXECUTION_ENABLED=true` only when the API host has access to a
working Docker daemon and the runner image. Imported source is mounted read-only
inside a non-root, no-network container with CPU, memory, process, and wall-clock
limits. The runner contains pinned pytest and pytest-cov; it does not install
arbitrary repository dependencies or run package installation scripts. Projects
requiring extra dependencies need a separately reviewed, prebuilt runner image.
If Docker cannot run, the API records an `unavailable` execution and does not
claim tests passed.

## Test and verification commands

```bash
.venv/bin/python -m pytest -q codeforge/backend/tests
.venv/bin/python -m pytest -q tests
.venv/bin/python -m compileall -q codeforge/backend
```

Frontend build, on a machine with Node/npm:

```bash
cd codeforge/frontend
npm run build
```

The backend tests also run in `.github/workflows/codeforge.yml` for Python 3.11
and 3.12.
The latest executed backend test output is recorded in
[backend-test-log.txt](reports/backend-test-log.txt). It is an application test
log, not evidence that repository tests ran inside Docker. There is no Docker
execution log because Docker is unavailable in this environment.

## Demonstration workflow

1. Import a GitHub repository or upload a repository ZIP from **Repositories**.
2. Select the pinned revision in **Analysis** and inspect the static report.
3. Use **Feature discovery** to generate five distinct, repository-evidenced
   opportunities. Reports are persisted against the pinned revision and show
   source evidence, requirements, dependencies, review notes, and textual
   distinctness scores. Choose **Generate benchmark tasks from these
   opportunities** to create and deduplicate one task per proposal.
4. Use **Task generation** to discover static candidates or request AI task
   text; inspect provenance and criteria in **Generated benchmarks**.
5. With a configured model, generate a reference solution, then
   generate a pytest suite under **Solutions** and **Test execution**.
6. Run the tests in Docker, inspect actual output, and validate the benchmark.
7. Export a JSON or ZIP from **Export center**.

Feature discovery uses `/api/opportunities/generate` and saves reports available
from `GET /api/opportunities?repository_id=...`. It requires the configured
model to be ready; unrecognized files fail validation, while unsupported symbol
and dependency citations are removed and marked for review. Evidence observations
come from redacted source excerpts when available. Generate one task per
opportunity with `POST /api/tasks/from-opportunities`.

Use **AI Studio** to ask general software questions or select an imported
repository for context-aware discussion. With Ollama, prompts and repository
context are sent to the local model service. With Anthropic, redacted code
excerpts are sent to Anthropic; only select repositories you are permitted to
share with that provider.

## Scoring and evidence

The 100-point validation score is explicit: task clarity/completeness (25),
concrete examples (10), reference patch (15), positive/negative/edge test
metadata (15), an actual passing run (15), line coverage up to 10 points at
80%, and two matching successful sandbox runs (10). Missing evidence earns no
points for that criterion. A score of 100 is required for `validated`; 70–99
is `needs_review`; lower scores are `incomplete`. This score is a transparent
workflow check, not an independent proof of task quality.

## Architecture and limitations

See [Architecture](docs/ARCHITECTURE.md) and
[Implementation plan and risks](docs/IMPLEMENTATION_PLAN.md). Screenshots,
live deployment proof, and sample passing sandbox logs must be captured from a
real running frontend/container; none are fabricated in this source tree.
Track remaining release gates in the
[submission checklist](docs/SUBMISSION_CHECKLIST.md).

Repository intelligence reports are available from
`GET /api/repositories/{id}/analysis` and include a versioned JSON schema,
repository revision and project versions, manifest dependencies, API routes,
models/schemas, test inventory, module graph, and redacted code context. Sample
repositories and focused analyzer tests are under `examples/` and
`backend/tests/test_repository_intelligence.py`.
Older saved reports are regenerated from their imported checkout when accessed
or used for task discovery; an unavailable or revision-mismatched checkout
returns an explicit error rather than serving stale analysis.

For detailed operator instructions, open the in-app **Guidance** page or read
the [operator guidebook](frontend/public/user-guide.html).
