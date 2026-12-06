# Repository intelligence fixtures

These small, locally maintained fixtures demonstrate that CODEFORGE analyzes
repository structure and manifests dynamically rather than depending on a
specific imported project:

- `sample-python-service/`: FastAPI routes, SQLAlchemy model, Pydantic schema,
  `pyproject.toml` versions, pytest inventory, and a deliberately branch-rich
  function that produces a real static task candidate.
- `sample-python-task/`: dependency-free Python code and pytest tests intended
  for upload, task discovery, and the restricted pytest runner.
- `sample-typescript-service/`: Express-compatible routes, TypeScript symbols,
  npm dependency and lockfile versions, and Vitest inventory.

Run the analyzer tests from the workspace root:

```bash
.venv/bin/python -m pytest -q codeforge/backend/tests/test_repository_intelligence.py
```

Fixtures are parsed as data; the analyzer never imports, installs, or executes
their source code. To try task discovery or ZIP upload, use
`sample-python-task/`; `score_band` is a deterministic candidate. The service
fixture is for intelligence coverage and includes third-party dependencies
that are not installed into the restricted runner.
