# MeetingSummarizer

AI-powered meeting summarizer that transcribes audio, extracts structured insights, and tracks action items across meetings.

## What It Does

Upload a meeting recording or paste a transcript — the app transcribes it, runs an LLM agent loop to extract structured data, and gives you:

- **Summary** — concise overview of what was discussed
- **Action Items** — who needs to do what, with deadlines
- **Decisions** — what was decided and by whom
- **Key Topics** — main themes discussed
- **Follow-ups** — unresolved questions and next steps
- **Speaker Attribution** — who said what

## Architecture

```
Audio Upload → Whisper API (transcription)
                    ↓
              Redis + Celery (async queue)
                    ↓
              LLM Agent Loop (Claude/OpenAI)
              ├── Extract summary
              ├── Identify speakers
              ├── Extract action items
              ├── Flag decisions
              └── Detect follow-ups
                    ↓
              PostgreSQL (structured storage)
                    ↓
              React Frontend (browse/search)
```

## Tech Stack

| Layer | Tech |
|-------|------|
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Queue | Redis + Celery |
| Transcription | OpenAI Whisper API |
| AI/Agent | Claude API (Anthropic) |
| Frontend | React, Vite |
| Infra | Docker, docker-compose |

## Project Structure

```
MeetingSummarizer/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── routes/
│   │   │   ├── meetings.py      # Meeting CRUD + upload
│   │   │   └── search.py        # Search across meetings
│   │   ├── services/
│   │   │   ├── transcription.py # Whisper API integration
│   │   │   ├── agent.py         # LLM agent loop
│   │   │   └── processor.py     # Orchestrates pipeline
│   │   ├── tasks.py             # Celery async tasks
│   │   └── config.py            # Settings
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Upload.jsx       # Upload audio/transcript
│   │   │   ├── MeetingList.jsx  # Browse all meetings
│   │   │   ├── MeetingDetail.jsx# View summary + action items
│   │   │   └── Search.jsx       # Search across meetings
│   │   └── App.jsx
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## Database Schema

```sql
-- Core meeting record
meetings (id, title, date, duration, status, raw_transcript, summary, created_at)

-- Extracted structured data
action_items (id, meeting_id, assignee, description, deadline, status)
decisions (id, meeting_id, description, decided_by)
topics (id, meeting_id, name, summary)
follow_ups (id, meeting_id, description, owner)
participants (id, meeting_id, name, speaking_time)
```

## API Endpoints

```
POST   /api/meetings/upload      # Upload audio file
POST   /api/meetings/transcript  # Paste raw transcript
GET    /api/meetings             # List all meetings
GET    /api/meetings/:id         # Get meeting with all extracted data
GET    /api/meetings/:id/status  # Poll processing status
GET    /api/search?q=            # Search across meetings
PATCH  /api/action-items/:id     # Update action item status
```

## Implementation Plan

### Phase 1 — MVP (Week 1)
- [ ] FastAPI backend with meeting upload endpoint
- [ ] Whisper API integration for audio transcription
- [ ] LLM agent loop for structured extraction
- [ ] PostgreSQL models and storage
- [ ] Celery + Redis async processing pipeline
- [ ] Basic React frontend: upload, list, detail views
- [ ] Docker setup

### Phase 2 — Polish (Week 2)
- [ ] Search across meetings (full-text search)
- [ ] Action item tracking (mark complete/pending)
- [ ] Speaker diarization improvements
- [ ] Cross-meeting context ("what did we decide about X?")
- [ ] Email/webhook delivery of summaries
- [ ] Deploy to Render/Railway

## Running Locally

```bash
docker-compose up --build
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

## Environment Variables

```
OPENAI_API_KEY=         # For Whisper transcription
ANTHROPIC_API_KEY=      # For Claude agent loop
DATABASE_URL=           # PostgreSQL connection
REDIS_URL=              # Redis for Celery
```
