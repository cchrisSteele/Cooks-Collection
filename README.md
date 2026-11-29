# Cook's Collection

Personal recipe books with React, TypeScript, Flask and Turso SQLite.
See [DEVELOPMENT.md](DEVELOPMENT.md) for the evolving checklist.

## Setup (Windows PowerShell)

From the repository root, add your own Turso credentials to `.env` (never commit them):

```dotenv
DB_URL=
DB_TOKEN=
```

Backend:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m database
.\.venv\Scripts\python.exe app.py
```

For local development without Turso, set `$env:LOCAL_DB_PATH = 'dev.sqlite'` before initializing and starting the backend. This explicitly selects local SQLite. Use a new database for the initial migration; it is not an upgrade migration for existing incompatible tables.

Open another terminal from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite URL (normally http://localhost:5173). The Vite proxy routes `/api` to Flask on port 5000. Demo mode remains available. Do not expose the Flask development server publicly.

## Tests

From `backend` with dependencies installed:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

From `frontend`: `npm run build`.

## Deployment notes

Serve the API and frontend on the same HTTPS origin, configure `COOKIE_SECURE=1` and `APP_ORIGIN` to that origin. Use a production WSGI server and shared rate-limiting storage. The current backend uses the Turso Hrana HTTPS pipeline; live testing remains required. Existing `.env` credentials are blank. Do not put database secrets in Vite variables. Images currently use URL references, not uploads. The editor retains the existing modal layout.
