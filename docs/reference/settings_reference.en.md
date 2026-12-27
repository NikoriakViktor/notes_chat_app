---
title: "Django settings.py explained, with examples"
description: "What Django settings mean: SECRET_KEY, DEBUG, ALLOWED_HOSTS, INSTALLED_APPS, the database, static files, CSRF and HTTPS. Examples from a real project."
---

# Django settings.py explained, with examples

**In short.** `settings.py` is an ordinary Python file with the project settings. Four things are required before you run on a server: your own `SECRET_KEY`, `DEBUG = False`, the `ALLOWED_HOSTS` list and the database address. Read secrets, and whatever differs between your computer and the server, from environment variables.

A complete breakdown of all settings in `notes_project/settings.py`.

---

## Critical settings

| Variable | Default (dev) | Production | Where it is set |
|--------|--------------|-----------|------------------|
| `SECRET_KEY` | `django-insecure-...` | Unique, 50+ characters | `.env` → `os.environ` |
| `DEBUG` | `False` (`DJANGO_DEBUG=0`); `True` only with `DJANGO_DEBUG=1` | `False` | `DJANGO_DEBUG` in `.env` → `os.environ` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` (+ `nginx,web` in Docker) | Specific domains, never `'*'` | `DJANGO_ALLOWED_HOSTS` in `.env` → `os.environ` (+ `WEB_HOST`, `NGROK_DOMAIN`) |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS` | off (`DJANGO_SECURE=0`) | `DJANGO_SECURE=1` | `DJANGO_SECURE`, `DJANGO_HSTS_SECONDS` in `.env` |
| `SECURE_SSL_REDIRECT` | `False` | `True` only if nginx doesn't redirect | `DJANGO_SSL_REDIRECT` in `.env` |
| `DATABASE_URL` | PostgreSQL URL (required, from `docker-compose.yml`) | PostgreSQL URL | `.env` → `os.environ` |
| `REDIS_URL` | Not set | `redis://redis:6379/0` | `.env` → `os.environ` |

---

## INSTALLED_APPS — order matters

```python
INSTALLED_APPS = [
    "daphne",                  # ← FIRST: runserver works through ASGI
    "unfold",                  # admin theme: before django.contrib.admin
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "crispy_forms",            # Bootstrap 5 forms
    "crispy_bootstrap5",
    "debug_toolbar",           # debug panel
    "channels",                # WebSocket
    "rest_framework",          # REST API
    "notes_app",               # the book's app
]
```

**Why `daphne` comes first:** it overrides Django's `runserver` command so that it runs via ASGI.
Without this, `python manage.py runserver` starts WSGI and WebSocket does not work.

---

## Database

```python
from notes_project.database_url import database_from_url

_DATABASE_URL = os.environ.get("DATABASE_URL")
if not _DATABASE_URL:
    raise Exception("DATABASE_URL не встановлено. Запускай через docker compose.")

# notes_project/database_url.py: parses the address with the parameters after ?, such as sslmode
DATABASES = {"default": database_from_url(_DATABASE_URL)}
```

> ⚠️ **Important:** there is no SQLite fallback. Starting Django without `DATABASE_URL` immediately raises
> an `Exception`. This is a deliberate decision — the project requires PostgreSQL.
> If you see this error, run via `docker compose up` or set `DATABASE_URL`.
> See [Django errors](django_errors.md#notes-chat-app).

**DATABASE_URL format:** `postgres://user:password@host:5432/dbname`

---

## Channel Layers (WebSocket)

```python
_REDIS_URL = os.environ.get('REDIS_URL')

if _REDIS_URL:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {
                "hosts": [{
                    "address": _REDIS_URL,
                    "socket_timeout": None,        # CRITICAL: without this, TimeoutError
                    "socket_connect_timeout": 5,
                    "health_check_interval": 30,   # checks Redis every 30 sec
                }],
            },
        }
    }
else:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        }
    }

ASGI_APPLICATION = 'notes_project.asgi.application'
```

---

## Celery (Background Tasks)

```python
# Celery uses Redis DB 1 so it does not conflict with
# the Channels channel layer (DB 0)
_CELERY_REDIS = _REDIS_URL.replace("/0", "/1") if _REDIS_URL else "redis://localhost:6379/1"

CELERY_BROKER_URL      = _CELERY_REDIS   # task queue
CELERY_RESULT_BACKEND  = _CELERY_REDIS   # task results
CELERY_TIMEZONE        = TIME_ZONE
CELERY_TASK_SERIALIZER  = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT   = ["json"]

CELERY_BEAT_SCHEDULE = {
    "send-reminders-every-minute": {
        "task": "notes_app.tasks.send_reminder_notifications",
        "schedule": 60.0,   # every 60 seconds
    },
}
```

| Variable | Value | Purpose |
|--------|---------|-------------|
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | task queue (DB 1, separated from Channels) |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/1` | storing task results |
| `CELERY_BEAT_SCHEDULE` | `send_reminder_notifications`, 60 sec | Celery Beat schedule |

**Docker services:**

- `celery-worker` — `celery -A notes_project worker -l info --concurrency=2`
- `celery-beat` — `celery -A notes_project beat -l info` (always 1 instance)

**Email in dev:**

```python
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
# Email is printed to the web container's stdout — it is not actually sent
```

---

## Static Files

```python
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'   # collectstatic puts files here

STATICFILES_DIRS = [BASE_DIR / "static"]   # project-wide CSS; Django finds <app>/static/ itself
```

**How static files are served:**

- Dev: Django serves them itself (automatically, because `DEBUG=True`)
- Production: nginx → `/staticfiles/` volume (without Django)

---

## CSRF and security

```python
# ALLOWED_HOSTS — only explicitly allowed domains (not '*'):
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")
    if host.strip()
]
# WEB_HOST — the container name Selenium uses to reach the live server in tests.
if os.environ.get("WEB_HOST"):
    ALLOWED_HOSTS.append(os.environ["WEB_HOST"])

# For ngrok (HTTPS): the domain is added to both CSRF_TRUSTED_ORIGINS and ALLOWED_HOSTS
_ngrok_domain = os.environ.get('NGROK_DOMAIN', '')
_extra_csrf_origins = [
    origin.strip()
    for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
CSRF_TRUSTED_ORIGINS = _extra_csrf_origins
if _ngrok_domain:
    CSRF_TRUSTED_ORIGINS.append(f'https://{_ngrok_domain}')
    ALLOWED_HOSTS.append(_ngrok_domain)

# Production HTTPS — switched on via env (DJANGO_SECURE=1 on a server with SSL):
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE
CSRF_COOKIE_SECURE = _SECURE
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "3600")) if _SECURE else 0
SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"
```

| Env | Default | What it does |
|-----|---------------------------|-----------|
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` (in `docker-compose.yml`: `localhost,127.0.0.1,[::1],nginx,web`) | comma-separated host list → `ALLOWED_HOSTS`; a foreign `Host` → 400 |
| `DJANGO_SECURE` | `0` | `1` → `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS |
| `DJANGO_HSTS_SECONDS` | `3600` | `SECURE_HSTS_SECONDS`, only with `DJANGO_SECURE=1`; after checking, `31536000` |
| `DJANGO_SSL_REDIRECT` | `0` | `1` → `SECURE_SSL_REDIRECT`; not needed if nginx does HTTP → HTTPS |

Locally `DJANGO_SECURE=0`: cookies with the `Secure` flag are not sent over `http://localhost`.
Documentation: [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [`SECURE_HSTS_SECONDS`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-hsts-seconds), [`SECURE_SSL_REDIRECT`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-ssl-redirect), [`SECURE_PROXY_SSL_HEADER`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header), [Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

---

## Auth and Session

```python
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/notes/'
LOGOUT_REDIRECT_URL = '/accounts/login/'
```

These two values are the defaults, so settings.py does not need them:

```python
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 1209600   # 2 weeks in seconds
```

---

## Crispy Forms

```python
CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'
```

---

## Logging

The project's `settings.py` does not configure logging, so the default applies: with `DEBUG = True` errors appear in the console, without it they do not. To see them on a server, add:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},   # 500 errors with a traceback, warnings
}
```

---

## Internationalization

```python
LANGUAGE_CODE = 'uk'      # Ukrainian
TIME_ZONE = 'UTC'         # times are shown in UTC; for Kyiv use "Europe/Kyiv"
USE_I18N = True
USE_TZ = True             # Timezone-aware datetimes in the DB
```

**USE_TZ = True** — all datetimes are stored in the DB in UTC.
`timezone.now()` returns a UTC datetime; on display it is converted to TIME_ZONE.

---

## DEFAULT_AUTO_FIELD

```python
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
# → PRIMARY KEY is automatically BigInteger (64-bit) instead of Integer (32-bit)
# Prevents overflow with billions of records
```

---

## Quick reference — what is set where

```
.env file:
  SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS, DATABASE_URL, REDIS_URL,
  DJANGO_SECURE, DJANGO_HSTS_SECONDS, DJANGO_SSL_REDIRECT, CSRF_TRUSTED_ORIGINS,
  NGROK_DOMAIN, NGROK_AUTHTOKEN, SEED_DEMO_DATA

settings.py (reads from os.environ):
  all of the above + INSTALLED_APPS, MIDDLEWARE, CHANNEL_LAYERS, CELERY_*, STATIC_ROOT, ...

docker-compose.yml (passes into the container):
  DATABASE_URL, REDIS_URL, SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS,
  DJANGO_SECURE, DJANGO_HSTS_SECONDS, DJANGO_SSL_REDIRECT,
  CSRF_TRUSTED_ORIGINS, NGROK_DOMAIN, SEED_DEMO_DATA, WEB_HOST (selenium-tests service only),
  DJANGO_SETTINGS_MODULE (for celery-worker and celery-beat)
```

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| `ALLOWED_HOSTS = ['*']` | any `Host` is accepted, forged absolute links | `DJANGO_ALLOWED_HOSTS=your-domain.com,www.your-domain.com` |
| `DEBUG=True` in production | a traceback with settings and variables is visible to everyone | `DJANGO_DEBUG=0` (the default) |
| `SESSION_COOKIE_SECURE = True` hard-coded in `settings.py` | you can't log in locally over `http://` | `DJANGO_SECURE=1` only on a server with HTTPS |
| `SECURE_HSTS_SECONDS = 31536000` from day one | if HTTPS breaks, browsers won't open the site over HTTP for a year | start with `DJANGO_HSTS_SECONDS=3600` |
| `DJANGO_SSL_REDIRECT=1` while nginx already redirects | an extra redirect layer; behind a proxy without `SECURE_PROXY_SSL_HEADER`, an endless loop | redirect in one place |
