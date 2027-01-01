import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env_lista(nombre, defecto=""):
    return [v.strip() for v in os.environ.get(nombre, defecto).split(",") if v.strip()]


# Seguro por defecto: hay que pedir el modo de desarrollo explícitamente.
DEBUG = os.environ.get("DJANGO_DEBUG") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Define DJANGO_SECRET_KEY (o DJANGO_DEBUG=1 en desarrollo).")
    SECRET_KEY = "clave-solo-para-desarrollo-no-usar-en-produccion"

ALLOWED_HOSTS = env_lista("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_lista("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "axes",
    "apps.usuarios",
    "apps.publicaciones",
    "apps.solicitudes",
    "apps.panel",
    "apps.grupos",
    "apps.menciones",
    "apps.verificacion",
    "apps.explorar",
    "apps.moderacion",
    "apps.notificaciones",
    "apps.operacion",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "config.middleware.IPDelProxy",
    "config.middleware.PoliticaDeContenido",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Todo requiere sesión salvo lo marcado con @login_not_required.
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "config.middleware.LimitesDeUso",
    "apps.operacion.cambios.MarcarCambios",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.panel.context_processors.pendientes",
                "apps.notificaciones.context_processors.sin_leer",
                "apps.operacion.cambios.contexto",
            ],
        },
    },
]

if os.environ.get("DB_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            **{k: os.environ.get(f"DB_{k}", "") for k in ("NAME", "USER", "PASSWORD", "HOST", "PORT")},
            # Reutiliza las conexiones en lugar de abrir una por petición.
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE") or 60),
            "CONN_HEALTH_CHECKS": True,
        }
    }
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "usuarios.Usuario"
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{n}"}
    for n in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]

# Bloqueo por intentos fallidos (misma cuenta desde la misma IP).
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_USERNAME_FORM_FIELD = "username"
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = "usuarios/bloqueado.html"

# Máximo de cuentas nuevas por hora desde una misma dirección IP.
REGISTROS_POR_HORA = int(os.environ.get("REGISTROS_POR_HORA") or 20)

# Correo, solo para recuperar contraseñas. Sin EMAIL_HOST los mensajes se imprimen en la consola (solo para desarrollo).
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT") or 587)
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
EMAIL_BACKEND = f"django.core.mail.backends.{'smtp' if EMAIL_HOST else 'console'}.EmailBackend"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "CodePulse <no-responder@localhost>")
PASSWORD_RESET_TIMEOUT = 60 * 60 * 2
CORREO_EN_SEGUNDO_PLANO = not DEBUG
# Sin forma de enviar correos en producción, no se ofrece el enlace de recuperación.
RECUPERAR_POR_CORREO = bool(EMAIL_HOST) or DEBUG

# Datos que aparecen en el aviso de privacidad.
RESPONSABLE_DATOS = os.environ.get("RESPONSABLE_DATOS", "[nombre del responsable]")
CORREO_PRIVACIDAD = os.environ.get("CORREO_PRIVACIDAD", "[correo de contacto]")
DIRECCION_RESPONSABLE = os.environ.get("DIRECCION_RESPONSABLE", "[domicilio del responsable]")

DETRAS_DE_PROXY = os.environ.get("DJANGO_DETRAS_DE_PROXY") == "1"

# Caché compartida entre procesos: Redis si existe; si no, la base de datos.
REDIS_URL = os.environ.get("REDIS_URL", "")
if REDIS_URL:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": REDIS_URL}}
    SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
elif not DEBUG:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "cache"}}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "loggers": {"django.request": {"handlers": ["consola"], "level": "ERROR", "propagate": False}},
}

LOGIN_URL = "usuarios:entrar"
LOGIN_REDIRECT_URL = "publicaciones:inicio"
LOGOUT_REDIRECT_URL = "usuarios:entrar"

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = True

# Fotos subidas. No se publican como archivos: las entrega una vista con permisos.
MEDIA_ROOT = Path(os.environ.get("DJANGO_MEDIA_ROOT") or BASE_DIR / "media")

# Con nginx, Django solo revisa el permiso y nginx entrega el archivo.
FOTOS_X_ACCEL = os.environ.get("FOTOS_X_ACCEL", "")  # por ejemplo "/fotos-privadas/"

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedStaticFilesStorage"
    },
}

# Almacenamiento externo (S3 o compatible), necesario si hay más de un servidor.
if os.environ.get("S3_BUCKET"):
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": os.environ["S3_BUCKET"],
            "endpoint_url": os.environ.get("S3_ENDPOINT_URL") or None,
            "region_name": os.environ.get("S3_REGION") or None,
            "default_acl": None,  # El depósito debe ser privado.
        },
    }

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "1") == "1"
    SECURE_HSTS_SECONDS = 3600
    SECURE_REDIRECT_EXEMPT = [r"^salud/$"]
    # Solo si un proxy de confianza termina HTTPS y envía esta cabecera.
    if DETRAS_DE_PROXY:
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
