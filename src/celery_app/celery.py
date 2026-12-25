from celery import Celery
from celery.schedules import crontab

from config.settings import settings

celery_app = Celery(
    "online_cinema",
    broker=settings.celery_broker_url,
    backend=settings.celery_backend_url,
    include=["celery_app.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
)

celery_app.conf.beat_schedule = {
    "delete-expired-tokens-daily": {
        "task": "celery_app.tasks.task_delete_expired_tokens",
        "schedule": crontab(hour=0, minute=0),
    }
}
