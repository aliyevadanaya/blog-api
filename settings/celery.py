import os

from celery import Celery
from decouple import config

ENV_ID = config("BLOG_ENV_ID", cast=str)

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    f"settings.env.{ENV_ID}",
)

app = Celery("blog_api")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()