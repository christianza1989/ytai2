from celery import Celery
import os

celery = Celery(__name__,
                broker=os.environ.get('CELERY_BROKER_URL'),
                backend=os.environ.get('CELERY_RESULT_BACKEND'))

celery.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Europe/Vilnius',
    enable_utc=True,
)

# Load Celery Beat configuration
celery.config_from_object('celery_config')
