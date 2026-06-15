from celery import Celery

from app.config import settings

celery = Celery(
    "meetingsummarizer",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery.conf.update(task_track_started=True, task_serializer="json")

# Ensure tasks are registered when the worker imports this module.
import app.tasks  # noqa: E402,F401
