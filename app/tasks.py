import os

from app.celery_app import celery
from app.services import processor


@celery.task(name="process_meeting")
def process_meeting_task(meeting_id: int, audio_path: str | None = None) -> None:
    """Background task: transcribe (if needed) and extract notes for a meeting."""
    try:
        processor.run(meeting_id, audio_path)
    finally:
        # Clean up the uploaded audio once we're done with it.
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)


def enqueue(meeting_id: int, audio_path: str | None = None) -> None:
    """Kick off processing — via Celery, or inline when SYNC_PROCESSING is set."""
    from app.config import settings

    if settings.sync_processing:
        process_meeting_task.run(meeting_id, audio_path)
    else:
        process_meeting_task.delay(meeting_id, audio_path)
