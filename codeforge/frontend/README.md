# CODEFORGE AI frontend

The React/TypeScript/Tailwind dashboard calls the FastAPI application for
repository imports, static analysis, benchmark tasks, solution/test
generation, Docker execution, validation, and ZIP/JSON exports. It displays
empty states and API errors rather than sample statistics or fake outcomes.

Run the API from the workspace root with:

```bash
.venv/bin/uvicorn backend.app.main:app --app-dir codeforge --host 127.0.0.1 --port 8001
```

In another terminal:

```bash
cd codeforge/frontend
npm install
npm run dev
```

The Vite development proxy forwards API requests to `127.0.0.1:8001`; override
with `CODEFORGE_API_TARGET` if necessary. To verify a production build, run
`npm run build`. The frontend has not been built in the current environment
because Node.js/npm were not available during this implementation.
