# Final Summary — சொல்ல மறந்த கதை (Solla Marantha Kadhai)

## 1. What Is This Project?
**Solla Marantha Kadhai** ("The Story That Was Forgotten to Be Told") is a full-stack **Tamil AI Learning Platform** covering **Phases 1 through 7**. It combines deterministic Tamil linguistic rules, persistent spaced-repetition learning analytics, real-time multiplayer battles, voice synthesis/recognition, and Google Gemini AI tutoring into one unified web application and Progressive Web App (PWA).

---

## 2. What Technologies We Are Using

| Layer | Technology / Service | Purpose |
|---|---|---|
| **Web Framework** | Python 3.10+, Flask 3.0 | Monolith backend, Jinja2 templates, REST APIs |
| **Real-Time** | Flask-SocketIO + `simple-websocket` | Live WebSocket multiplayer quiz battle rooms |
| **AI Layer** | Google Gemini API (`GEMINI_API_KEY`, `gemini-2.5-flash`) | Tutoring, grammar explanation, story generation, conversation simulation, writing feedback, debate, emotion registers, literature analysis, learner profiling |
| **Grammar NLP** | Custom `TamilGrammarEngine` (`backend/grammar/engine.py`) | Deterministic verb-class conjugation (44 verified verbs), sandhi stems, statement/question/dialogue synthesis |
| **Database** | Supabase PostgreSQL (`pg8000`) + SQLite fallback | Unified `backend/services/db.py` wrapper with `schema.sql` & idempotent `seed.py` |
| **Voice** | `gTTS` (`ta`) + Browser Web Speech API (`ta-IN`) | SHA-256 cached Tamil MP3 audio + client-side speech recognition for pronunciation coaching |
| **Frontend** | HTML5, Vanilla CSS, Vanilla JS, PWA | Shared `base.html` template, XSS-safe rendering, Service Worker + IndexedDB offline mode |
| **Deployment** | Gunicorn (`gthread`) + Render.com | Production WSGI + WebSocket-capable single-worker deployment (`Procfile`, `render.yaml`) |
| **Testing** | `pytest` | Grammar regression, DB/Auth, API routes, SM-2 spaced repetition, SocketIO multiplayer |

---

## 3. Complete Phase Overview (Phases 1–7)

### Phase 1 — Core Tamil Grammar Engine & Base UI
- Rule-based sentence generator supporting **Noun + Verb + Tense** (`present`, `past`, `future`) + **Person/Gender** (`first`, `male`, `female`, `neutral`, `plural`) + **Sentence Type** (`statement`, `question`, `dialogue`).
- Explicit lookup table of 44 verified Tamil verbs (including `குடி`, `படி`, `பார்`, `சாப்பிடு`, `எழுது`, `போ`, `வா`) with strict `UnsupportedVerbError` handling so unsupported verbs never silently output wrong conjugations.

### Phase 2 — Unified Database, Vocabulary, Saved Sentences & Auth
- Portable `backend/services/db.py` (`query_one`, `query_all`, `execute`, `executemany`) supporting Supabase PostgreSQL (`DATABASE_URL`) and zero-config local SQLite (`tamil_nlp.db`).
- Idempotent `backend/seed.py` seeding 62 nouns, 44 verbs, grammar rules, dialogue templates, badges, verified classical literature, and demo/teacher/guest accounts.
- Password-hashed user authentication (`/api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/me`) plus seamless guest mode.

### Phase 3 — Tamil Voice (gTTS Cache & Speech Input)
- `/tts` generates and caches Tamil MP3 files by SHA-256 text hash in `backend/audio_cache/` with automatic cache cleanup and empty/oversize (`>500` chars) validation.
- Browser Web Speech API (`ta-IN`) integration for voice-filled sentence generation and pronunciation coaching.

### Phase 4 — Google Gemini AI Layer & Graceful Degradation
- Shared `backend/services/gemini_service.py` with `ask_gemini()`, `parse_ai_json()`, and per-user rate limiting (30 requests/hour).
- Powers `/variations`, `/chat` (Amma AI Tutor), `/check_grammar`, and `/generate_quiz`.
- When `GEMINI_API_KEY` is missing or set to the placeholder, AI routes return HTTP 200 `{ "ai_available": false, "message": "..." }` so all non-AI features continue working without errors.

### Phase 5 — Platform Modules, Gamification, Teacher Dashboard & PWA
- **Dialogue Library** (`/dialogues`, `/api/dialogues`) across school, college, office, interview, and daily life.
- **Daily Word** (`/api/daily_word`), **Quiz Engine** (`/quiz`, `/generate_quiz`, `/api/submit_quiz`), **Gamification** (points, streaks, badges, `/api/leaderboard`).
- **Teacher Dashboard** (`/teacher`, `/api/teacher/assignments`, `/api/teacher/evaluate`) with Gemini auto-grading.
- **PWA** (`manifest.json`, `sw.js`, `icon-192.png`, `icon-512.png`).

### Phase 6 — Intelligent Personalised Learning Engine (`backend/ai_learner/`)
- **7 Database Tables:** `learner_profiles`, `grammar_weakness_log`, `learning_paths`, `mistake_memory`, `daily_goals`, `learning_heatmap`, `achievement_predictions`.
- **10 Modules:** `profiler.py` (runs off the request thread in a background thread), `difficulty.py`, `weakness_detector.py`, `path_generator.py`, `memory_system.py` (SM-2 spaced repetition), `recommender.py`, `scheduler.py`, `heatmap.py` (full 365-day activity series), `daily_goals.py`, `predictor.py`.
- **Automatic Mistake Feeding:** Wrong quiz answers, grammar errors, conversation mistakes, and writing issues automatically populate `grammar_weakness_log` and `mistake_memory` for spaced-repetition review (`/revision`).

### Phase 7 — Advanced Tamil AI Feature Suite (10 Modules)
1. **AI Story Generator** (`/story`, `/api/story/generate`, `/api/story/continue`)
2. **Conversation Simulator** (`/conversation`, `/api/conversation/start`, `/api/conversation/reply`)
3. **Pronunciation Coach** (`/pronunciation`, `/api/pronunciation/evaluate` via Web Speech API `ta-IN` + word alignment)
4. **Tamil Writing Assistant** (`/writing`, `/api/writing/analyse` — 5-dimension feedback)
5. **AI Debate Mode** (`/debate`, `/api/debate/turn`)
6. **Tamil Literature Explorer** (`/literature`, `/api/literature`, `/api/literature/analyse` — verified Thirukkural, Sangam, and Proverb corpus)
7. **Emotion-Aware Tamil Generator** (`/emotion`, `/api/emotion/transform` — 6 registers: formal, friendly, respectful, angry, village, Chennai slang)
8. **AI Speaking Avatar** (`/avatar` — animated SVG lip-sync teacher `ஆசிரியர் அம்மா 🌺` synced to `/tts`)
9. **Real-Time Multiplayer Quiz Battle** (`/battle`, REST + Flask-SocketIO `join_battle`, `start_battle`, `submit_answer`)
10. **Offline Mode** (`frontend/static/js/offline_ai.js` + `sw.js` + IndexedDB bundle cache + `/api/offline/sync` replay queue)

---

## 4. Project Hierarchy

```text
Solla_marandha_kadhai/
├── backend/
│   ├── app.py                     # Flask + Flask-SocketIO monolith entrypoint
│   ├── config.py                  # Environment configuration (GEMINI_API_KEY, DATABASE_URL, SECRET_KEY)
│   ├── requirements.txt           # Pinned Python dependencies
│   ├── schema.sql                 # Portable PostgreSQL & SQLite DDL + indexes
│   ├── seed.py                    # Idempotent starter data seeder
│   ├── grammar/
│   │   ├── __init__.py
│   │   └── engine.py              # TamilGrammarEngine (44 verified verbs)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth.py                # Register, login, logout, hashed passwords, guest mode
│   │   ├── db.py                  # Unified pg8000 (Supabase) + SQLite wrapper
│   │   ├── gamification.py        # Points, streaks, badges, leaderboard
│   │   ├── gemini_service.py      # Google Gemini REST client, parse_ai_json(), rate limiter
│   │   └── gtts_service.py        # SHA-256 cached Tamil MP3 TTS
│   ├── ai_learner/                # Phase 6 personalised learning engine (10 modules)
│   └── routes/
│       ├── core.py                # Pages, Auth, Phases 1–5 APIs
│       ├── learner.py             # Phase 6 APIs
│       └── advanced.py            # Phase 7 APIs + SocketIO multiplayer events
├── frontend/
│   ├── templates/                 # Jinja2 base.html + 24 page templates
│   └── static/
│       ├── css/style.css
│       ├── js/app_common.js       # XSS escaping, theme, TTS, offline status
│       ├── js/offline_ai.js       # IndexedDB cache + offline sync queue
│       ├── manifest.json
│       ├── sw.js
│       ├── icon-192.png
│       └── icon-512.png
├── tests/
│   ├── test_grammar.py
│   ├── test_db_and_auth.py
│   ├── test_routes.py
│   ├── test_phase6_sm2.py
│   └── test_phase7_modules.py
├── .env.example                   # Environment template with GEMINI_API_KEY placeholder
├── Procfile                       # Gunicorn production command
├── render.yaml                    # Render.com service configuration
├── requirements.txt               # Root requirements for Render
├── runtime.txt                    # Python 3.11 runtime pin
└── README.md
```

---

## 5. Production Environment Variables

Configure these in `.env` (local) or Render Dashboard (production):

```env
SECRET_KEY=<strong-random-secret>
DATABASE_URL=<supabase-postgresql-url>
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
ALLOWED_ORIGINS=https://your-production-domain.onrender.com
```
