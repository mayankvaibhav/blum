from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "blum_algo_platform",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.domains.brokers.tasks",
        "app.domains.execution.tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    beat_schedule={
        "renew-dhan-tokens-every-6h": {
            "task": "brokers.renew_dhan_tokens",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        "live-nifty-signal-cycle-5m": {
            "task": "execution.run_live_nifty_cycle",
            "schedule": crontab(minute="*/5", hour="3-10", day_of_week="mon-fri"),
        },
    },
)
