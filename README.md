# PulseLine

PulseLine is a Flask application for multilingual healthcare discovery and call routing. It uses SQLite for the current MVP and supports Bengali, Hindi, and English. Use Python 3.12 or newer.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

On macOS or Linux, activate with `source .venv/bin/activate` and copy the example with `cp .env.example .env`.

Set a private random `SECRET_KEY` and replace the example admin credentials in `.env`. The Admin Portal account is environment-backed (`ADMIN_USERNAME` and `ADMIN_PASSWORD`); the database initializer does not seed an admin user. Start the app with:

`SESSION_COOKIE_SECURE=false` supports local and LAN HTTP. Set it to `true` when HTTPS is enabled in production so browsers only send session cookies over TLS.

```powershell
python app.py
```

The application is split into `frontend/` (templates and static assets) and `backend/` (Flask app, routes, services, database, scripts, and tests). Start from the repository root with `python app.py`, then open `http://127.0.0.1:5000/user/portal`. Seed the sample facilities when needed:

```powershell
python backend/db/seed_hospitals.py
```

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session signing key; set a strong private value for deployment. |
| `PORT` | HTTP port; defaults to `5000` locally and is supplied by most hosts. |
| `DATABASE_PATH` | SQLite file path; defaults to `instance/pulseline.sqlite3`. |
| `FLASK_DEBUG` | Enables Flask debug mode only for local development. |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Admin portal login credentials. |
| `GNANI_WEBHOOK_SECRET` | Optional Bearer token for Gnani webhook requests. |
| `PILOT_HELPLINE` | Pilot number shown in the user portal; currently left unset in the example. |
| `LLM_FALLBACK_URL`, `LLM_FALLBACK_API_KEY` | Optional JSON endpoint and Bearer key for the stage-demo voice fallback. |

On hosts with ephemeral filesystems, attach persistent storage and set `DATABASE_PATH` to a file on that storage so SQLite data survives restarts and redeploys.

## Local verification

```powershell
python -m unittest discover -s backend/tests -v
python backend/scripts/simulate_gnani_call.py
```

The simulation exercises webhook idempotency, patient phone preservation, tier routing, and provider pass/claim behavior without a live call.

## Deployment

The included `Procfile` runs the root WSGI entry point with `gunicorn app:app --bind 0.0.0.0:$PORT`; it delegates to `backend/app.py`. Configure the environment variables above in the host dashboard, especially `SECRET_KEY`, admin credentials, and a persistent `DATABASE_PATH`. The app creates its SQLite schema when it starts and serves templates and static files from `frontend/`.

Gunicorn runs on Unix-like deployment hosts; use `python app.py` for local development on Windows.
