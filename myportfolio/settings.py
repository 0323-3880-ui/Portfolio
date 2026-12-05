"""Settings for the portfolio site.

Configuration belongs in environment variables (or a local ``.env`` file), never
in source control. See ``.env.example`` for the available settings.
"""

import os
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlparse

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [value.strip() for value in os.getenv(name, default).split(",") if value.strip()]


ENVIRONMENT = os.getenv("DJANGO_ENV", "development").lower()
DEBUG = env_bool("DJANGO_DEBUG", default=env_bool("DEBUG"))
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set. Copy .env.example to .env for local development.")

default_hosts = "localhost,127.0.0.1,[::1]" if DEBUG else ""
ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    default_hosts,
)

# Vercel provides the exact hostname for the active deployment. Adding only
# that host supports production and preview URLs without a broad *.vercel.app
# wildcard. Custom domains still belong in DJANGO_ALLOWED_HOSTS.
vercel_host = os.getenv("VERCEL_URL", "").strip().removeprefix("https://").removeprefix("http://").split("/")[0]
if vercel_host and vercel_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(vercel_host)

if not DEBUG and not ALLOWED_HOSTS:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must be set when DJANGO_DEBUG is false.")

SITE_NAME = os.getenv("SITE_NAME", "Aguiluz's Portfolio")
SITE_OWNER = os.getenv("SITE_OWNER", "Aguiluz's Portfolio")
SITE_ROLE = os.getenv("SITE_ROLE", "Designer & developer")
SITE_URL = os.getenv("SITE_URL", "http://localhost:8000").rstrip("/")
# When present, user-uploaded media is stored in Cloudinary instead of the
# Vercel filesystem. Keep the full URL secret and set it only in environment
# variables, never in source control.
CLOUDINARY_URL = os.getenv("CLOUDINARY_URL", "").strip()

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Authenticator-app TOTP and single-use recovery codes for staff access.
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "two_factor",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if not DEBUG:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "myportfolio.urls"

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
                "core.context_processors.site_details",
            ],
        },
    },
]

WSGI_APPLICATION = "myportfolio.wsgi.application"
ASGI_APPLICATION = "myportfolio.asgi.application"

# SQLite is intentionally frictionless for a first local run. Production uses a
# managed PostgreSQL URL (for example, one injected by Neon through Vercel).
# A serverless function cannot safely use a project-local SQLite file: its
# filesystem is read-only at runtime and is not durable between invocations.
database_url = os.getenv("DATABASE_URL", "").strip() or os.getenv("POSTGRES_URL", "").strip()


def postgres_database_config(url: str) -> dict:
    parsed = urlparse(url)
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname or not parsed.path:
        raise ImproperlyConfigured("DATABASE_URL must be a valid PostgreSQL connection URL.")

    try:
        port = str(parsed.port or 5432)
    except ValueError as error:
        raise ImproperlyConfigured("DATABASE_URL contains an invalid port.") from error

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname,
        "PORT": port,
        # Serverless functions should not retain database sockets between
        # invocations. This is also safe for Neon/PgBouncer pooled URLs.
        "CONN_MAX_AGE": 0,
        "DISABLE_SERVER_SIDE_CURSORS": True,
        "OPTIONS": dict(parse_qsl(parsed.query, keep_blank_values=True)),
    }


if database_url:
    DATABASES = {"default": postgres_database_config(database_url)}
elif os.getenv("DB_ENGINE", "sqlite").lower() == "mysql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.getenv("DB_NAME", "portfolio"),
            "USER": os.getenv("DB_USER", ""),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "127.0.0.1"),
            "PORT": os.getenv("DB_PORT", "3306"),
            "CONN_MAX_AGE": 60,
            "OPTIONS": {"charset": "utf8mb4"},
        }
    }
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = os.getenv("TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {"default": {"BACKEND": "core.storage.CloudinaryImageStorage"}}
if DEBUG:
    STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}
else:
    STORAGES["staticfiles"] = {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
FILE_UPLOAD_MAX_MEMORY_SIZE = 2_621_440
DATA_UPLOAD_MAX_MEMORY_SIZE = 10_485_760
FILE_UPLOAD_PERMISSIONS = 0o640

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# The administrator sign-in is handled by django-two-factor-auth.  Its setup
# flow issues an authenticator-app QR code and recovery codes; the admin site
# below refuses staff sessions that have not completed OTP verification.
LOGIN_URL = "two_factor:login"
LOGIN_REDIRECT_URL = "admin:index"
TWO_FACTOR_PATCH_ADMIN = False
TWO_FACTOR_LOGIN_TIMEOUT = 300

# Production-only browser and transport protections. HTTPS must terminate at the
# reverse proxy before enabling TRUST_X_FORWARDED_PROTO.
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", default=not DEBUG)
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 4
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31_536_000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
if env_bool("TRUST_X_FORWARDED_PROTO"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

ADMINS = [(email, email) for email in env_list("DJANGO_ADMINS")]
SERVER_EMAIL = os.getenv("SERVER_EMAIL", "webmaster@localhost")
