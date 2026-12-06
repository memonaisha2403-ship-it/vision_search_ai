# CODEFORGE AI Implementation Plan

## Existing workspace analysis

The workspace already contains a runnable VisionSearch/Visuforge visual
benchmark application: a Streamlit UI, FastAPI API with image/synthetic-task
routes, a React/Vite frontend, SQLite persistence, and Python generation,
annotation, and validation modules. Its root `README.md`, `requirements.txt`,
`docker-compose.yml`, database, and frontend belong to that product and must be
preserved. The clean baseline Git tree has 31 passing tests.

Available at inspection: Python 3.12, FastAPI, Pydantic, and pytest. SQLAlchemy,
GitPython, and Anthropic SDK were not installed; Docker, Node, and npm were not
found on PATH. The CODEFORGE dependency manifest will declare the required
packages without changing the existing root dependency set.

## Proposed architecture and dependencies

The isolated application uses FastAPI/Pydantic, SQLAlchemy 2, SQLite locally
(PostgreSQL by URL), Git for bounded GitHub cloning, Python AST/static analysis,
and a configurable Ollama-local or Anthropic model provider. Pytest validates application
logic. Imported code execution is Docker-only and fail-closed; React,
TypeScript, Tailwind, Vite, and Docker Compose are independent frontend and
deployment components.

## Phases

1. **Project architecture and setup** — isolate project, define architecture,
   configuration, dependency/runtime boundaries, and delivery plan.
2. **Backend foundation and database** — FastAPI app, SQLAlchemy records,
   health/configuration, migrations or create-all strategy, focused tests.
3. **Repository ingestion** — validated GitHub URLs, bounded clone, duplicate
   handling, repository listing and stored revision.
4. **Repository intelligence** — bounded static inventory, polyglot symbols,
   routes, dependencies/versions, tests, module graph, commit provenance, and
   redacted code context in a versioned JSON report; bounded Jupyter code-cell
   analysis without execution.
5. **Opportunity and task generation** — feature opportunities checked against
   repository evidence, then one distinct benchmark task per opportunity.
6. **Reference solutions** — model-generated patch artifacts, notebook cell
   replacements, safe application to copies, and patch integrity validation.
7. **Test generation** — validated pytest artifact generation and honest result
   recording.
8. **Sandbox execution** — Docker-only no-network resource-limited test runner;
   no host-execution fallback.
9. **Benchmark validation** — completeness, reproducibility, ambiguity,
   test-result checks and transparent score.
10. **Dashboard** — responsive repository, task, solution, execution,
    validation, export, and settings views backed only by API data.
11. **Integrated workflow** — wire generation through export and verify
    cross-module state and error handling.
12. **Release readiness** — tests, operational docs, demo workflow, submission
    checklist, and only genuine screenshots/results.

## Risks and mitigations

- **Existing app collision:** all CODEFORGE files remain under `codeforge/`.
- **Untrusted repository content:** never execute at ingestion; isolate execution
  in a locked-down Docker container and fail when Docker is unavailable.
- **Clone abuse/SSRF/resource exhaustion:** constrain accepted GitHub URL shape,
  clone depth/time/size, and request bounds.
- **Model cost, availability, and nondeterminism:** explicit provider
  configuration, structured output validation, provenance, and explicit errors.
- **Generated patch/test quality:** validate paths, apply patches to disposable
  copies, run actual tests in the sandbox, and separate generation from success.
- **Unavailable toolchain:** run current Python checks; defer Docker and React
  build verification until those runtimes are installed.
- **Incomplete acceptance evidence:** do not label workflows, screenshots, or
  benchmark validation complete until real executions pass.

## Current phase gate

## Implementation status

- **Phase 01 — complete:** independent project structure, architecture,
  dependency manifest, environment example, and implementation plan.
- **Phase 02 — implemented:** FastAPI service, SQLAlchemy/SQLite/PostgreSQL
  configuration, core records, auth option, health/config endpoints, and tests.
- **Phase 03 — implemented:** bounded GitHub shallow clone and path-safe ZIP
  upload with duplicate handling.
- **Phase 04 — implemented:** language/dependency inventory, Python AST symbols,
  complexity estimates, Tree-sitter symbols and route discovery, package
  versions, test inventory, NetworkX import graph, Git revision metadata, and
  bounded redacted code context. Jupyter reports include bounded Python-cell
  AST symbols and redacted excerpts; notebook outputs are excluded. Sample
  Python, TypeScript, and notebook tests exercise the JSON report.
- **Phase 05 — implemented:** deterministic finding-backed candidates and
  structured tasks from the configured Ollama or Anthropic model.
- **Phase 06 — implemented:** model-generated patches, approved-file checks,
  Python syntax validation, and stored diff artifacts.
- **Phase 07 — implemented:** model-generated pytest suites with schema,
  scenario, and syntax validation.
- **Phase 08 — implemented, not runtime-verified:** Docker-only runner with
  networking disabled, non-root user, read-only workspace, and limits. Docker
  and the execution image were unavailable in this environment.
- **Phase 09 — implemented:** persisted reports and transparent checks; no task
  receives successful execution points without recorded sandbox evidence.
- **Phase 10 — implemented and build-verified:** responsive API-backed
  React/TypeScript/Tailwind dashboard.
- **Phase 11 — implemented, backend integration-tested:** import, analysis,
  task generation/deduplication, unavailable execution recording, validation,
  and ZIP export.
- **Phase 12 — in progress:** real local Ollama chat and task generation have
  been exercised; sandbox execution still requires Docker Desktop and the
  runner image. Browser walkthrough and submission evidence remain pending.
- **Feature opportunity workflow — implemented and live-verified:** persisted
  reports contain five model-generated proposals with source excerpts,
  confidence notes, distinctness scores, and commit provenance; a batch route
  creates and deduplicates one task per opportunity.
- **Notebook task artifacts — implemented:** notebook solutions replace
  bounded code cells while preserving unrelated cells; test generation sends
  redacted code-cell context and omits notebook outputs.

The project is not submission-ready until the pending checks in the
submission checklist have been completed. Do not treat generated-but-unexecuted
artifacts as validated benchmarks.
