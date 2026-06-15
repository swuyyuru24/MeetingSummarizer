"""Orchestrates the meeting-processing pipeline.

    audio (optional) -> transcribe -> Claude extraction -> structured notes

Status transitions are committed as we go so the meeting page can show live
progress: queued -> transcribing -> extracting -> done | failed.
"""

from __future__ import annotations

import logging

from app.database import session_scope
from app.models import (
    ActionItem,
    Decision,
    FollowUp,
    Meeting,
    Participant,
    Topic,
)
from app.services import transcription
from app.services.agent import extract_insights

log = logging.getLogger(__name__)


def run(meeting_id: int, audio_path: str | None = None) -> None:
    """Process a single meeting end-to-end. Safe to call from Celery or inline."""
    with session_scope() as db:
        meeting = db.get(Meeting, meeting_id)
        if meeting is None:
            log.warning("process: meeting %s not found", meeting_id)
            return

        try:
            if audio_path:
                meeting.status = "transcribing"
                db.commit()
                meeting.raw_transcript = transcription.transcribe(audio_path)

            transcript = meeting.raw_transcript or ""
            meeting.status = "extracting"
            db.commit()

            notes = extract_insights(transcript)
            _apply_notes(db, meeting, notes)
            meeting.status = "done"
        except Exception as exc:  # noqa: BLE001 - record failure for the UI
            log.exception("Failed to process meeting %s", meeting_id)
            meeting.status = "failed"
            meeting.error = str(exc)


def _apply_notes(db, meeting: Meeting, notes: dict) -> None:
    """Persist the structured notes onto the meeting and its child rows."""
    meeting.summary = notes.get("summary")

    # Only auto-title if the user didn't provide one.
    if (not meeting.title or meeting.title == "Untitled meeting") and notes.get("title"):
        meeting.title = notes["title"]

    for item in notes.get("action_items", []):
        db.add(
            ActionItem(
                meeting_id=meeting.id,
                assignee=item.get("assignee"),
                description=item.get("description", ""),
                deadline=item.get("deadline"),
            )
        )
    for item in notes.get("decisions", []):
        db.add(
            Decision(
                meeting_id=meeting.id,
                description=item.get("description", ""),
                decided_by=item.get("decided_by"),
            )
        )
    for item in notes.get("topics", []):
        db.add(
            Topic(
                meeting_id=meeting.id,
                name=item.get("name", ""),
                summary=item.get("summary"),
            )
        )
    for item in notes.get("follow_ups", []):
        db.add(
            FollowUp(
                meeting_id=meeting.id,
                description=item.get("description", ""),
                owner=item.get("owner"),
            )
        )
    for item in notes.get("participants", []):
        db.add(
            Participant(
                meeting_id=meeting.id,
                name=item.get("name", ""),
                speaking_time=item.get("speaking_time"),
            )
        )
