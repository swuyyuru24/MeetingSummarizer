# Notetaker

AI-powered meeting notetaker, Fireflies-style. Upload a recording or paste a
transcript and get a clean, structured, searchable record of the conversation:
summary, action items, decisions, topics, follow-ups, speaker talk-time, and a
"chat with this meeting" Q&A.

## What it does

- **Paste a transcript** or **upload audio** (mp3/m4a/wav/…). Audio is
  transcribed with OpenAI Whisper.
- An **Anthropic Claude** call (forced tool use) extracts structured notes into
  an exact schema — no brittle JSON parsing.
- Processing runs **asynchronously** (Celery + Redis) so the upload returns
  instantly; the meeting page live-refreshes through
  `queued → transcribing → extracting → done`.
- **Ask this meeting** — a Q&A box answers questions using the transcript as
  context.
- **Search** across every meeting's title, summary, and transcript.

## Tech stack

| Layer          | Tech                                  |
|----------------|---------------------------------------|
| Web app        | Flask + Jinja templates (server-rendered) |
| Database       | PostgreSQL via SQLAlchemy 2.0         |
| Async queue    | Celery + Redis                        |
| Transcription  | OpenAI Whisper API                    |
| Extraction/Q&A | Anthropic Claude (tool use)           |

Requires **Python 3.10+** (the models use PEP 604 `X | None` annotations).

## Project structure

```
app/
├── __init__.py            # Flask application factory
├── config.py              # Pydantic settings (env-driven)
├── database.py            # SQLAlchemy engine + session_scope()
├── models.py              # Meeting + child tables
├── forms.py               # WTForms (transcript / audio / ask)
├── routes.py              # All views (notebook, upload, detail, ask, search)
├── celery_app.py          # Celery instance
├── tasks.py               # Background processing task + enqueue()
├── services/
│   ├── transcription.py   # Whisper integration
│   ├── agent.py           # Claude extraction + Q&A
│   └── processor.py       # Orchestrates the pipeline
├── static/styles.css      # UI styles
└── templates/             # base, notebook, upload, meeting_detail, search
wsgi.py                    # Entry point (flask run / gunicorn)
```

## Running locally

```bash
python3.10 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then fill in ANTHROPIC_API_KEY (+ OPENAI_API_KEY for audio)
```

**Fastest path (no Redis/Postgres):** process inline and use SQLite.

```bash
export SYNC_PROCESSING=true
export DATABASE_URL="sqlite:////tmp/meetings.db"
flask --app wsgi run --debug
# open http://localhost:5000
```

**Full setup (async):** point `DATABASE_URL` at Postgres and `REDIS_URL` at
Redis, then run the web app and a Celery worker in separate terminals:

```bash
flask --app wsgi run --debug
celery -A app.celery_app.celery worker --loglevel=info
```

## Configuration

All settings come from environment variables (see `.env.example`):

| Var | Purpose |
|-----|---------|
| `ANTHROPIC_API_KEY` | Required — note extraction & Q&A |
| `OPENAI_API_KEY`    | Required only for audio uploads (Whisper) |
| `ANTHROPIC_MODEL`   | Default `claude-haiku-4-5`; use `claude-sonnet-4-6` / `claude-opus-4-8` for higher quality |
| `DATABASE_URL`      | Postgres (or SQLite for local dev) |
| `REDIS_URL`         | Celery broker/result backend |
| `SYNC_PROCESSING`   | `true` to process inline without Celery |

## Routes

| Route | Description |
|-------|-------------|
| `GET /notebook` | All meetings, newest first |
| `GET/POST /upload` | Paste a transcript or upload audio |
| `GET /meetings/<id>` | Meeting notes (live-refreshes while processing) |
| `POST /meetings/<id>/ask` | Ask a question about the meeting |
| `POST /meetings/<id>/delete` | Delete a meeting |
| `POST /action-items/<id>/toggle` | Mark an action item done/pending |
| `GET /search?q=` | Search across all meetings |

## Not included

Live meeting auto-join (the "bot joins your Zoom/Meet call" feature) is **not**
implemented — upload the recording instead. The capture point would plug into
`services/transcription.py`, feeding recorded audio to the same `transcribe()`
function the upload path already uses.
