"""Entry point for production web servers such as gunicorn: `gunicorn momentum.wsgi`."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "momentum.settings")

application = get_wsgi_application()
