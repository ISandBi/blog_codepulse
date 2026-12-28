import os

from django.core.wsgi import get_wsgi_application

from config.entorno import cargar_env

cargar_env()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()
