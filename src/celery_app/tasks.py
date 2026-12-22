import asyncio

from celery_app.celery import celery_app
from celery_app.services import delete_expired_tokens_manager


@celery_app.task
def task_delete_expired_tokens() -> None:
    asyncio.run(delete_expired_tokens_manager())
