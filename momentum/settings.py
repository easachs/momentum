"""Django settings.

Values that differ between machines, and every secret, come from environment variables (or a local
.env file; see .env.example). Everything else is written out here. Tests layer `settings_test.py`
on top.

Reference: https://docs.djangoproject.com/en/5.2/ref/settings/
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# --- Core ---------------------------------------------------------------------------------------

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")

# Off unless explicitly enabled, so that forgetting to configure a server fails safe.
DEBUG = os.getenv("DEBUG") == "True"

# With DEBUG on, Django already allows localhost.
ALLOWED_HOSTS = [host for host in os.getenv("ALLOWED_HOSTS", "").split(",") if host]

ROOT_URLCONF = "momentum.urls"
WSGI_APPLICATION = "momentum.wsgi.application"

INSTALLED_APPS = [
    # Ours
    "core",
    "applications",
    "books",
    "habits",
    "nutrition",
    "social",
    "theme",
    # Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "tailwind",
    "widget_tweaks",
]

# Order matters: each request passes through these top to bottom, and each response bottom to top.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
]

if DEBUG:
    # Development-only tools, installed by requirements-dev.txt.
    INSTALLED_APPS += ["debug_toolbar", "django_browser_reload"]
    MIDDLEWARE = [
        "debug_toolbar.middleware.DebugToolbarMiddleware",
        *MIDDLEWARE,
        "django_browser_reload.middleware.BrowserReloadMiddleware",
    ]
    INTERNAL_IPS = ["127.0.0.1"]  # who gets to see the debug toolbar

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Shared templates. Each app's own templates/ folder is found through APP_DIRS.
        "DIRS": [BASE_DIR / "momentum" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            # What every template can use without a view passing it: request, user and messages.
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# --- Database -----------------------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DATABASE_NAME", "momentum"),
        "USER": os.getenv("DATABASE_USER", ""),
        "PASSWORD": os.getenv("DATABASE_PASSWORD", ""),
        "HOST": os.getenv("DATABASE_HOST", "localhost"),
        "PORT": os.getenv("DATABASE_PORT", ""),
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Authentication: Google sign-in only, via django-allauth --------------------------------------

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "root"
LOGOUT_REDIRECT_URL = "root"

# Turns off allauth's own email-and-password sign-up, sign-in and reset pages.
SOCIALACCOUNT_ONLY = True
ACCOUNT_EMAIL_VERIFICATION = "none"  # required by the line above; Google has already verified it
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*"]
ACCOUNT_DEFAULT_HTTP_PROTOCOL = "http" if DEBUG else "https"  # used to build the OAuth redirect URI

# Skip allauth's "are you sure?" pages when signing in and out.
SOCIALACCOUNT_LOGIN_ON_GET = True
ACCOUNT_LOGOUT_ON_GET = True

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APP": {
            "client_id": os.getenv("GOOGLE_CLIENT_ID"),
            "secret": os.getenv("GOOGLE_CLIENT_SECRET"),
        },
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
    }
}


# --- AI insights ----------------------------------------------------------------------------------

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# OpenAI retires models regularly. If insights stop working, check
# https://developers.openai.com/api/docs/deprecations and set a newer model here or in .env.
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.6-terra")


# --- Language and time ----------------------------------------------------------------------------

LANGUAGE_CODE = "en-us"
# Datetimes are stored in UTC. This zone decides what "today" means for streaks and due dates.
TIME_ZONE = "America/Denver"
USE_TZ = True


# --- Static files ---------------------------------------------------------------------------------

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "momentum" / "static"]

TAILWIND_APP_NAME = "theme"


# --- Email and logging ----------------------------------------------------------------------------

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
