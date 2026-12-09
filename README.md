# சொல்ல மறந்த கதை · Solla Marantha Kadhai

**Solla Marantha Kadhai** is a production-ready, full-stack Tamil AI learning platform built with Python Flask, Flask-SocketIO, Supabase PostgreSQL (with automatic local SQLite fallback), Google Gemini AI, gTTS, and a PWA frontend.

## Tech Stack
- **Backend:** Python 3.10+, Flask 3.0, Flask-SocketIO, Gunicorn
- **Frontend:** HTML5 (Jinja2), Vanilla CSS, Vanilla JavaScript, PWA (`manifest.json`, `sw.js`, IndexedDB)
- **Database:** Supabase PostgreSQL (`pg8000`) with automatic SQLite fallback (`backend/tamil_nlp.db`)
- **AI Engine:** Google Gemini REST API (`GEMINI_API_KEY`, default `gemini-2.5-flash`) with graceful degradation
- **Voice & Speech:** gTTS (`ta`) with SHA-256 MP3 caching + Browser Web Speech API (`ta-IN`)

## Quick Start (Local Development)
```powershell
python -m venv backend\venv
backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
copy .env.example backend\.env
# Set GEMINI_API_KEY and optional DATABASE_URL in backend\.env
backend\venv\Scripts\python.exe backend\app.py
```
Open `http://127.0.0.1:5000`.

## Running Tests
```powershell
backend\venv\Scripts\python.exe -m pytest tests -v
```

## Production Deployment (Render)
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn --chdir backend --worker-class gthread --threads 4 -w 1 app:app`
- **Environment Variables:** `SECRET_KEY`, `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `ALLOWED_ORIGINS`

See [FINAL_SUMMARY.md](FINAL_SUMMARY.md) for the complete architecture, tech stack, and Phase 1–7 overview.
