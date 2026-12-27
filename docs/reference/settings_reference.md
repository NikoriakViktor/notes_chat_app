---
title: "Django settings.py: основні налаштування з прикладами"
description: "Що означають налаштування Django: SECRET_KEY, DEBUG, ALLOWED_HOSTS, INSTALLED_APPS, база даних, статика, CSRF і HTTPS. Приклади зі справжнього проєкту."
---

# Django settings.py: основні налаштування з прикладами

**Коротко.** `settings.py` – це звичайний Python-файл із налаштуваннями проєкту. Перед запуском на сервері обов'язкові чотири речі: власний `SECRET_KEY`, `DEBUG = False`, список `ALLOWED_HOSTS` і адреса бази. Секрети й те, що відрізняється між комп'ютером і сервером, бери зі змінних середовища.

Повний розбір всіх налаштувань у `notes_project/settings.py`.

---

## Критичні налаштування

| Змінна | Default (dev) | Production | Де встановлюється |
|--------|--------------|-----------|------------------|
| `SECRET_KEY` | `django-insecure-...` | Унікальний 50+ символів | `.env` → `os.environ` |
| `DEBUG` | `False` (`DJANGO_DEBUG=0`); `True` лише з `DJANGO_DEBUG=1` | `False` | `DJANGO_DEBUG` у `.env` → `os.environ` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` (+ `nginx,web` у Docker) | Конкретні домени, ніколи `'*'` | `DJANGO_ALLOWED_HOSTS` у `.env` → `os.environ` (+ `WEB_HOST`, `NGROK_DOMAIN`) |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS` | вимкнено (`DJANGO_SECURE=0`) | `DJANGO_SECURE=1` | `DJANGO_SECURE`, `DJANGO_HSTS_SECONDS` у `.env` |
| `SECURE_SSL_REDIRECT` | `False` | `True` лише якщо redirect не робить nginx | `DJANGO_SSL_REDIRECT` у `.env` |
| `DATABASE_URL` | PostgreSQL URL (обов'язково, з `docker-compose.yml`) | PostgreSQL URL | `.env` → `os.environ` |
| `REDIS_URL` | Не встановлено | `redis://redis:6379/0` | `.env` → `os.environ` |

---

## INSTALLED_APPS — порядок важливий

```python
INSTALLED_APPS = [
    "daphne",                  # ← ПЕРШИЙ: runserver працює через ASGI
    "unfold",                  # оформлення адмінки: до django.contrib.admin
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "crispy_forms",            # форми Bootstrap 5
    "crispy_bootstrap5",
    "debug_toolbar",           # панель налагодження
    "channels",                # WebSocket
    "rest_framework",          # REST API
    "notes_app",               # застосунок книги
]
```

**Чому `daphne` першим:** він override Django команду `runserver` щоб запускатись через ASGI.
Без цього `python manage.py runserver` запускає WSGI і WebSocket не працює.

---

## База даних

```python
from notes_project.database_url import database_from_url

_DATABASE_URL = os.environ.get("DATABASE_URL")
if not _DATABASE_URL:
    raise Exception("DATABASE_URL не встановлено. Запускай через docker compose.")

# notes_project/database_url.py: розбирає адресу разом із параметрами після ?, як-от sslmode
DATABASES = {"default": database_from_url(_DATABASE_URL)}
```

> ⚠️ **Важливо:** SQLite-fallback відсутній. Запуск Django без `DATABASE_URL` негайно підіймає
> `Exception`. Це навмисне рішення — проєкт вимагає PostgreSQL.
> Якщо ти бачиш цю помилку, запускай через `docker compose up` або встанови `DATABASE_URL`.
> Дивись [Помилки Django](django_errors.md#notes-chat-app).

**DATABASE_URL формат:** `postgres://user:password@host:5432/dbname`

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
                    "socket_timeout": None,        # КРИТИЧНО: без цього TimeoutError
                    "socket_connect_timeout": 5,
                    "health_check_interval": 30,   # перевіряє Redis кожні 30 сек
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
# Celery використовує Redis DB 1, щоб не конфліктувати з
# Channels channel layer (DB 0)
_CELERY_REDIS = _REDIS_URL.replace("/0", "/1") if _REDIS_URL else "redis://localhost:6379/1"

CELERY_BROKER_URL      = _CELERY_REDIS   # черга задач
CELERY_RESULT_BACKEND  = _CELERY_REDIS   # результати задач
CELERY_TIMEZONE        = TIME_ZONE
CELERY_TASK_SERIALIZER  = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT   = ["json"]

CELERY_BEAT_SCHEDULE = {
    "send-reminders-every-minute": {
        "task": "notes_app.tasks.send_reminder_notifications",
        "schedule": 60.0,   # кожні 60 секунд
    },
}
```

| Змінна | Значення | Призначення |
|--------|---------|-------------|
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | черга задач (DB 1, відокремлено від Channels) |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/1` | збереження результатів задач |
| `CELERY_BEAT_SCHEDULE` | `send_reminder_notifications`, 60 сек | Celery Beat розклад |

**Docker-сервіси:**

- `celery-worker` — `celery -A notes_project worker -l info --concurrency=2`
- `celery-beat` — `celery -A notes_project beat -l info` (завжди 1 екземпляр)

**Email у dev:**

```python
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
# Email виводиться у stdout контейнера web — не надсилається реально
```

---

## Static Files

```python
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'   # collectstatic кладе сюди

STATICFILES_DIRS = [BASE_DIR / "static"]   # спільні CSS проєкту; <app>/static/ Django знаходить сам
```

**Як статика роздається:**

- Dev: Django сам роздає (auto, бо `DEBUG=True`)
- Production: nginx → `/staticfiles/` volume (без Django)

---

## CSRF і security

```python
# ALLOWED_HOSTS — лише явно дозволені домени (не '*'):
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")
    if host.strip()
]
# WEB_HOST — ім'я контейнера, за яким Selenium звертається до live server у тестах.
if os.environ.get("WEB_HOST"):
    ALLOWED_HOSTS.append(os.environ["WEB_HOST"])

# Для ngrok (HTTPS): домен додається і в CSRF_TRUSTED_ORIGINS, і в ALLOWED_HOSTS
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

# Production HTTPS — вмикається через env (DJANGO_SECURE=1 на сервері з SSL):
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE
CSRF_COOKIE_SECURE = _SECURE
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "3600")) if _SECURE else 0
SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"
```

| Env | Значення за замовчуванням | Що робить |
|-----|---------------------------|-----------|
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` (у `docker-compose.yml`: `localhost,127.0.0.1,[::1],nginx,web`) | список хостів через кому → `ALLOWED_HOSTS`; чужий `Host` → 400 |
| `DJANGO_SECURE` | `0` | `1` → `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS |
| `DJANGO_HSTS_SECONDS` | `3600` | `SECURE_HSTS_SECONDS`, лише при `DJANGO_SECURE=1`; після перевірки — `31536000` |
| `DJANGO_SSL_REDIRECT` | `0` | `1` → `SECURE_SSL_REDIRECT`; не потрібно, якщо HTTP → HTTPS робить nginx |

Локально `DJANGO_SECURE=0`: cookie з прапорцем `Secure` не надсилаються по `http://localhost`.
Документація: [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [`SECURE_HSTS_SECONDS`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-hsts-seconds), [`SECURE_SSL_REDIRECT`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-ssl-redirect), [`SECURE_PROXY_SSL_HEADER`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header), [Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

---

## Auth і Session

```python
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/notes/'
LOGOUT_REDIRECT_URL = '/accounts/login/'
```

Ці два значення – стандартні, у settings.py їх можна не писати:

```python
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 1209600   # 2 тижні в секундах
```

---

## Crispy Forms

```python
CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'
```

---

## Logging

У `settings.py` проєкту журнал не налаштовано, тож діє стандартний: з `DEBUG = True` помилки видно в консолі, без нього – ні. Щоб бачити їх на сервері, додай:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},   # помилки 500 з traceback, попередження
}
```

---

## Інтернаціоналізація

```python
LANGUAGE_CODE = 'uk'      # українська
TIME_ZONE = 'UTC'         # час показуємо в UTC; для Києва – "Europe/Kyiv"
USE_I18N = True
USE_TZ = True             # Timezone-aware datetimes у БД
```

**USE_TZ = True** — всі datetime у БД зберігаються в UTC.
`timezone.now()` повертає UTC datetime; при відображенні конвертується у TIME_ZONE.

---

## DEFAULT_AUTO_FIELD

```python
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
# → PRIMARY KEY автоматично BigInteger (64-bit) замість Integer (32-bit)
# Запобігає переповненню при мільярдах записів
```

---

## Швидка довідка — що де встановлюється

```
.env файл:
  SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS, DATABASE_URL, REDIS_URL,
  DJANGO_SECURE, DJANGO_HSTS_SECONDS, DJANGO_SSL_REDIRECT, CSRF_TRUSTED_ORIGINS,
  NGROK_DOMAIN, NGROK_AUTHTOKEN, SEED_DEMO_DATA

settings.py (читає з os.environ):
  всі вищезазначені + INSTALLED_APPS, MIDDLEWARE, CHANNEL_LAYERS, CELERY_*, STATIC_ROOT, ...

docker-compose.yml (передає у контейнер):
  DATABASE_URL, REDIS_URL, SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS,
  DJANGO_SECURE, DJANGO_HSTS_SECONDS, DJANGO_SSL_REDIRECT,
  CSRF_TRUSTED_ORIGINS, NGROK_DOMAIN, SEED_DEMO_DATA, WEB_HOST (лише сервіс selenium-tests),
  DJANGO_SETTINGS_MODULE (для celery-worker і celery-beat)
```

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| `ALLOWED_HOSTS = ['*']` | будь-який `Host` приймається, підроблені абсолютні посилання | `DJANGO_ALLOWED_HOSTS=your-domain.com,www.your-domain.com` |
| `DEBUG=True` у production | traceback з налаштуваннями й змінними видно всім | `DJANGO_DEBUG=0` (значення за замовчуванням) |
| `SESSION_COOKIE_SECURE = True` прямо в `settings.py` | локально по `http://` не вдається увійти | `DJANGO_SECURE=1` лише на сервері з HTTPS |
| одразу `SECURE_HSTS_SECONDS = 31536000` | якщо HTTPS зламається, браузери рік не відкриють сайт по HTTP | старт з `DJANGO_HSTS_SECONDS=3600` |
| `DJANGO_SSL_REDIRECT=1`, коли redirect уже робить nginx | зайвий шар redirect; за проксі без `SECURE_PROXY_SSL_HEADER` — нескінченний цикл | redirect в одному місці |
