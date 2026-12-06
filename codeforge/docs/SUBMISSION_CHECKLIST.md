# CODEFORGE AI Submission Checklist

## Completed in this workspace

- [x] Isolated CODEFORGE AI source tree; existing VisionSearch application left intact.
- [x] FastAPI backend, OpenAPI documentation, persistence models, and API-key option.
- [x] GitHub repository import and bounded local ZIP upload.
- [x] Versioned repository intelligence JSON using Python AST, Tree-sitter,
  GitPython, and NetworkX: language/framework/dependency versions, API routes,
  models/schemas, test inventory, local import graph, revision metadata, and
  bounded redacted code context, including notebook code cells without outputs.
- [x] Python and TypeScript sample repositories with focused analyzer tests.
- [x] Evidence-backed task discovery, duplicate prevention, and configurable
  Ollama/Anthropic model providers.
- [x] Live local-model feature-opportunity discovery and batch generation of
  five commit-pinned benchmark tasks with deduplication.
- [x] Notebook cell-level solution generation that preserves the source
  repository and removes stale outputs only from edited cells.
- [x] Ollama local chat and task generation verified without a hosted API key.
- [x] Model reference patch/test generation paths with schema and path checks.
- [x] Docker-only, no-network, resource-limited test-runner implementation.
- [x] Actual-result-based execution records and transparent validation score.
- [x] JSON and ZIP export endpoints with task and report artifacts.
- [x] Responsive React dashboard wired to persisted API data.
- [x] Backend tests and Python 3.11/3.12 GitHub Actions workflow.
- [x] Captured actual backend pytest output in
  [backend-test-log.txt](../reports/backend-test-log.txt).
- [x] Installation, architecture, demonstration, and risk documentation.

## Required before claiming submission readiness

- [x] Install frontend dependencies and verify `npm run build`.
- [ ] Launch the API and frontend together; verify all dashboard sections in a browser.
- [ ] Build `codeforge-python-runner:latest` and verify an actual positive and failing
  test run inside Docker with network disabled and limits enforced.
- [ ] Verify real local-model pytest generation for notebook-based feature tasks;
  confirm no secrets appear in API responses or exports.
- [ ] Test GitHub import against a permitted public repository and inspect the pinned
  commit and static analysis output.
- [ ] Test an uploaded ZIP from a local repository and confirm archive traversal and
  symlink entries are rejected.
- [ ] Run a complete real workflow and retain its test output, execution report,
  coverage report, validation report, and exported package.
- [ ] Capture screenshots from the actual running UI; do not generate mock evidence.
- [ ] Add reviewed sample benchmark packages from a real validated run.
- [ ] Add database migrations, deployment hardening, monitoring, rate limits, and
  reviewed runner images before public production exposure.
- [ ] Review license, attribution, model/data handling, and repository consent for
  the hackathon submission.

## Current environment limitations

The workspace baseline tests and CODEFORGE backend tests can run with the existing
Python 3.12 environment. A local Ollama model is installed; local chat, feature discovery, five-task
generation, and notebook reference-patch generation have been verified. Docker
Desktop installation needs administrator
approval and is pending manual installation, so no Docker sandbox execution or
runner-image build has been performed. The frontend production build is verified,
but a full browser walkthrough, live deployment, screenshot, or validated sample
package is not claimed.
