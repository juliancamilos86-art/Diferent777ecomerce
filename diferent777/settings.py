"""
Configuracion del proyecto Diferent 777 (tienda de ropa).

Todas las claves y datos sensibles se leen de variables de entorno
(nunca se escriben directamente aqui). En local se cargan desde un
archivo .env (ver .env.example); en Render se configuran como
"Environment Variables" en el dashboard del servicio.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "si")


# --------------------------------------------------------------------------
# Seguridad
# --------------------------------------------------------------------------
DEBUG = env_bool("DJANGO_DEBUG", False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "clave-insegura-solo-para-desarrollo-local"
    else:
        raise ImproperlyConfigured(
            "Falta DJANGO_SECRET_KEY. Define la variable de entorno en Render (o en tu .env local)."
        )

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Un host que empieza con "." (ej: ".onrender.com") se convierte en comodin para CSRF.
CSRF_TRUSTED_ORIGINS = [
    f"https://*{h}" if h.startswith(".") else f"https://{h}"
    for h in ALLOWED_HOSTS
    if h not in ("localhost", "127.0.0.1")
]
for _origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(","):
    if _origin.strip():
        CSRF_TRUSTED_ORIGINS.append(_origin.strip())

# --------------------------------------------------------------------------
# Aplicaciones instaladas
# --------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",

    # Terceros
    "cloudinary",
    "cloudinary_storage",
    "axes",

    # Apps propias del proyecto (cada una es un modulo MVC independiente)
    "core",
    "catalog",
    "orders",
    "accounts",
    "payments",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Cabeceras extra: Permissions-Policy y otras (v30)
    "core.seguridad.CabecerasSeguridadMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Debe ir de ultimo (v29, django-axes)
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "diferent777.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Plantillas globales del sitio (base.html, navbar, footer) viven en
        # /templates. Cada app ademas tiene sus propias plantillas en
        # <app>/templates/<app>/ siguiendo la convencion de Django.
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "orders.context_processors.cart_summary",
                "core.context_processors.site_settings",
            ],
            # Filtros de formato de precio ({{ x|cop }}) disponibles en todas las plantillas.
            "builtins": ["core.templatetags.shop"],
        },
    },
]

WSGI_APPLICATION = "diferent777.wsgi.application"

# --------------------------------------------------------------------------
# Base de datos (DATABASE_URL: Neon / Render Postgres; sin ella usa SQLite local)
# --------------------------------------------------------------------------
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
        conn_health_checks=True,  # v31: revisa que la conexion siga viva (Neon cierra las inactivas)
    )
}

# --------------------------------------------------------------------------
# Validacion de contrasenas
# --------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --------------------------------------------------------------------------
# Internacionalizacion
# --------------------------------------------------------------------------
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------
# Archivos estaticos (CSS, JS) - servidos con whitenoise en produccion
# Archivos de media (imagenes) -> Cloudinary cuando hay credenciales
# --------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

CLOUDINARY_STORAGE = {
    "CLOUD_NAME": os.environ.get("CLOUDINARY_CLOUD_NAME"),
    "API_KEY": os.environ.get("CLOUDINARY_API_KEY"),
    "API_SECRET": os.environ.get("CLOUDINARY_API_SECRET"),
}
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

_USE_CLOUDINARY = bool(os.environ.get("CLOUDINARY_CLOUD_NAME"))
STORAGES = {
    "default": {
        "BACKEND": (
            "cloudinary_storage.storage.MediaCloudinaryStorage"
            if _USE_CLOUDINARY
            else "django.core.files.storage.FileSystemStorage"
        )
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:home"
LOGOUT_REDIRECT_URL = "core:home"

# --------------------------------------------------------------------------
# Datos propios del negocio (usados en context_processor core.site_settings)
# Todo se configura por variable de entorno: nada de datos de otro negocio
# queda escrito en el codigo. Lo que este vacio simplemente no se muestra.
# --------------------------------------------------------------------------
SITE_NAME = os.environ.get("SITE_NAME", "Diferent 777")
SITE_TAGLINE = os.environ.get("SITE_TAGLINE", "Ropa con actitud. Estilo que se nota.")
SITE_WHATSAPP_NUMBER = os.environ.get("SITE_WHATSAPP_NUMBER", "").lstrip("+").replace(" ", "")
SITE_WHATSAPP_MESSAGE = os.environ.get("SITE_WHATSAPP_MESSAGE", "Hola Diferent 777, quiero más información sobre su ropa")
SITE_PHONE = os.environ.get("SITE_PHONE", "")
SITE_FACEBOOK_URL = os.environ.get("SITE_FACEBOOK_URL", "")
SITE_INSTAGRAM_URL = os.environ.get("SITE_INSTAGRAM_URL", "")
SITE_TIKTOK_URL = os.environ.get("SITE_TIKTOK_URL", "")
SITE_ADDRESS = os.environ.get("SITE_ADDRESS", "")

# URL base del sitio (callbacks de pago, sitemap, enlaces absolutos)
SITE_URL = os.environ.get("SITE_URL", "http://localhost:8000").rstrip("/")

# --------------------------------------------------------------------------
# Pasarelas de pago (claves reales SIEMPRE por variable de entorno)
# --------------------------------------------------------------------------
WOMPI_PUBLIC_KEY = os.environ.get("WOMPI_PUBLIC_KEY", "")
WOMPI_PRIVATE_KEY = os.environ.get("WOMPI_PRIVATE_KEY", "")
WOMPI_INTEGRITY_SECRET = os.environ.get("WOMPI_INTEGRITY_SECRET", "")
WOMPI_EVENTS_SECRET = os.environ.get("WOMPI_EVENTS_SECRET", "")
WOMPI_SANDBOX = env_bool("WOMPI_SANDBOX", True)

SISTECREDITO_API_KEY = os.environ.get("SISTECREDITO_API_KEY", "")
SISTECREDITO_BASE_URL = os.environ.get("SISTECREDITO_BASE_URL", "")
ADDI_API_KEY = os.environ.get("ADDI_API_KEY", "")

# --------------------------------------------------------------------------
# Seguridad adicional en produccion
# --------------------------------------------------------------------------
if not DEBUG:
    # Render termina el HTTPS en su proxy: sin esta linea Django no sabe que la
    # peticion ya era segura y entra en un bucle de redirecciones.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", 60 * 60 * 24 * 365))  # v30: 1 ano
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "orders": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "payments": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}

# --------------------------------------------------------------------------
# Proteccion contra fuerza bruta (v29, django-axes)
# Aplica al login de clientes (/cuenta/entrar/) y al del admin (/admin/).
# Tras AXES_FAILURE_LIMIT intentos fallidos con el mismo usuario, ese usuario
# queda bloqueado AXES_COOLOFF_MINUTES minutos (respuesta 429). Un login
# correcto reinicia el contador. Se bloquea por usuario y no por IP: en Render
# todas las visitas llegan desde el proxy, y bloquear por IP dejaria fuera a
# todos los clientes a la vez.
# Desbloquear a mano:  python manage.py axes_reset_username <usuario>
# Apagarlo en una emergencia: variable de entorno AXES_ENABLED=False en Render.
# --------------------------------------------------------------------------
import sys as _sys  # noqa: E402
from datetime import timedelta as _timedelta  # noqa: E402

_CORRIENDO_PRUEBAS = len(_sys.argv) > 1 and _sys.argv[1] == "test"

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AXES_ENABLED = env_bool("AXES_ENABLED", not _CORRIENDO_PRUEBAS)
AXES_FAILURE_LIMIT = int(os.environ.get("AXES_FAILURE_LIMIT", "5"))
AXES_COOLOFF_TIME = _timedelta(minutes=int(os.environ.get("AXES_COOLOFF_MINUTES", "15")))
AXES_LOCKOUT_PARAMETERS = ["username"]
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = "accounts/bloqueado.html"
AXES_HTTP_RESPONSE_CODE = 429
# Aviso de axes que no aplica aqui: se bloquea por usuario a proposito (ver arriba).
SILENCED_SYSTEM_CHECKS = list(globals().get("SILENCED_SYSTEM_CHECKS", [])) + ["axes.W006"]

# --------------------------------------------------------------------------
# Ruta del admin (v30)
# Por defecto sigue siendo /admin/. Para esconderla de los bots, define en
# Render la variable DJANGO_ADMIN_URL (ej: gestion-d777-8k2q) y el admin pasa
# a /gestion-d777-8k2q/ ; /admin/ deja de existir (404).
# Solo letras, numeros, guiones y "_"; si el valor no sirve se usa "admin".
# --------------------------------------------------------------------------
import re as _re  # noqa: E402

_ruta_admin = os.environ.get("DJANGO_ADMIN_URL", "").strip().strip("/")
if not _re.fullmatch(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*", _ruta_admin or ""):
    _ruta_admin = "admin"
ADMIN_URL = _ruta_admin + "/"

# --------------------------------------------------------------------------
# Rendimiento (v31)
# Cache en memoria del proceso. Guarda 60 s los datos que salen en todas las
# paginas (ver core/rendimiento.py). En las pruebas automaticas se apaga.
# --------------------------------------------------------------------------
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "d777",
        "OPTIONS": {"MAX_ENTRIES": 2000},
    }
}
CONTEXTO_CACHE_SEGUNDOS = 0 if _CORRIENDO_PRUEBAS else int(os.environ.get("CONTEXTO_CACHE_SEGUNDOS", "60"))
