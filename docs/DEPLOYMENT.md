# ExamCheck deployment and local run guide

## Production target

The frontend is configured for a standard Node server with SvelteKit's Node adapter. Its server build is created in `frontend/build` and starts with `node build` (or `pnpm start` from `frontend`). The API client uses same-origin `/api` paths, so production routing should send `/api/*` to FastAPI and all other requests to the SvelteKit server. Keep the frontend and API behind one HTTPS origin where possible; this preserves the current API and authentication flow.

The backend must run as a separate Python service. Give it persistent storage for both its SQLite database and uploaded/rendered booklets. The current database and file storage use local paths, so an ephemeral serverless filesystem will lose exam data and scans. PaddleOCR and any local vision/Ollama services must be installed or hosted where the backend worker can reach them. Keep API keys and `SECRET_KEY` in the deployment environment, never in the frontend bundle or repository.

SvelteKit requires an adapter for its deployment target; the project now uses `@sveltejs/adapter-node`. The adapter produces a Node server artifact and honors `HOST` and `PORT` at runtime. See the [SvelteKit adapter guide](https://svelte.dev/docs/kit/adapters) and [Node adapter guide](https://svelte.dev/docs/kit/adapter-node).

## Run locally in VS Code

Open two terminals.

**Terminal 1 — backend:**

```powershell
cd D:\vnit\examcheck\backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

If the virtual environment does not exist yet:

```powershell
cd D:\vnit\examcheck\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — frontend:**

```powershell
cd D:\vnit\examcheck\frontend
pnpm install
pnpm dev
```

Open `http://localhost:5173/product` for the public product page or `http://localhost:5173/login` to sign in. In development, the Vite server proxies `/api` to `http://127.0.0.1:8000`.

## Build and run the frontend production server

```powershell
cd D:\vnit\examcheck\frontend
pnpm install --frozen-lockfile
pnpm run build
$env:HOST = "0.0.0.0"
$env:PORT = "3000"
pnpm start
```

`pnpm start` runs the generated SvelteKit Node server. Put a reverse proxy or platform routing rule in front of it so `/api/*` reaches the backend service. Set backend environment variables in the backend service, including a strong `SECRET_KEY`, the desired `DATABASE_URL` and `STORAGE_ROOT`, OCR/LLM provider settings, and provider credentials. For multi-instance production, move SQLite and local booklet storage to services designed for shared persistent access before scaling horizontally.

## Deployment checklist

- Deploy the `frontend` Node server and `backend` FastAPI service.
- Route `/api/*` through the same public host to FastAPI; route other paths to the frontend.
- Configure HTTPS, a strong backend `SECRET_KEY`, and production `DEBUG=false`.
- Mount durable volumes for the database (if using SQLite) and `STORAGE_ROOT`; back them up.
- Install PaddleOCR's runtime dependencies and configure the required OCR/LLM providers on the backend.
- Verify health at `/api/health`, sign-in for each role, PDF upload/OCR, grading, professor review, and student result access in the deployed environment.

No hosting provider or deployment credentials are configured in this workspace, so this repository is prepared to build and run on a Node host but has not been published to a public URL.
