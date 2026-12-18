"""Punto de entrada ASGI (no se usa en Render con Gunicorn, queda como base)."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ventas_project.settings")

application = get_asgi_application()
