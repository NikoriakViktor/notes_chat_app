---
title: "Django settings для production: DEBUG, ALLOWED_HOSTS, CSRF"
description: "На сервері DEBUG має бути False, ALLOWED_HOSTS – містити твій домен, а SECRET_KEY – надходити зі змінної середовища."
---

# Django settings для production: DEBUG, ALLOWED_HOSTS, CSRF

**Коротко.** На сервері `DEBUG` має бути `False`, `ALLOWED_HOSTS` – містити твій домен, а `SECRET_KEY` – надходити зі змінної середовища. З HTTPS увімкни захищені cookie й HSTS, а зовнішню адресу додай у `CSRF_TRUSTED_ORIGINS`.

Що вже є: вхід, права й групи в коді. Що додає ця сторінка: **налаштування безпеки** в `settings.py` — що вимкнено для локальної розробки і що вмикати на сервері.

> Django має безліч security налаштувань. Більшість "вимкнені" за замовчуванням
> щоб не ламати localhost розробку. У production їх треба увімкнути.

---

## Таблиця: кожна настройка і що захищає

| Настройка | Значення | Від чого захищає |
|-----------|----------|-----------------|
| `SESSION_COOKIE_HTTPONLY = True` | JS не читає sessionid | XSS → Session Hijacking |
| `SESSION_COOKIE_SAMESITE = "Lax"` | Cookie тільки з того ж сайту | CSRF через крос-сайтові форми |
| `CSRF_COOKIE_HTTPONLY = False` | JS читає csrftoken | (False = для fetch/axios у WebSocket чаті) |
| `X_FRAME_OPTIONS = "DENY"` | Заборона `<iframe>` вбудовування | Clickjacking атаки |
| `SECURE_CONTENT_TYPE_NOSNIFF = True` | Не "вгадувати" MIME тип | XSS через підроблені файли |
| `DEBUG = False` (`DJANGO_DEBUG=0`) | Ховає stack traces | Витік SECRET_KEY та коду |
| `ALLOWED_HOSTS` з `DJANGO_ALLOWED_HOSTS` | Тільки ці домени, без `'*'` | Host header attacks, отруєння посилань у листах |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` (`DJANGO_SECURE=1`) | Cookie лише по HTTPS | Перехоплення `sessionid` по HTTP |
| `SECURE_HSTS_SECONDS` (`DJANGO_HSTS_SECONDS`) | Браузер ходить лише по HTTPS | SSL-stripping |
| `CSRF_TRUSTED_ORIGINS = [...]` | Дозволені HTTPS origins | CSRF через ngrok/proxy |

---

## Що витікає при `DEBUG = True` в production

```
Помилка сервера при DEBUG=True показує:
  ✗ Повний stack trace (шляхи до файлів, назви функцій, рядки коду)
  ✗ Значення ВСІХ локальних змінних у момент помилки
  ✗ SECRET_KEY витікає! (хакер може підробляти session cookies і CSRF токени)
  ✗ Всі SQL-запити зберігаються в пам'яті → memory leak під навантаженням
  ✗ INSTALLED_APPS, DATABASES, MIDDLEWARE — вся конфіга видима у браузері

DEBUG = False + ALLOWED_HOSTS = ['mysite.com'] обов'язково в production.
У Notes Chat App: DJANGO_DEBUG=0 і DJANGO_ALLOWED_HOSTS=mysite.com у .env на сервері.
```

---

## ALLOWED_HOSTS, DEBUG і SECRET_KEY

### `ALLOWED_HOSTS` — з оточення, без `'*'` { #allowed-hosts }

```python
# notes_project/settings.py
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")
    if host.strip()
]
# WEB_HOST — ім'я контейнера, за яким Selenium звертається до live server у тестах.
if os.environ.get("WEB_HOST"):
    ALLOWED_HOSTS.append(os.environ["WEB_HOST"])
```

Домен ngrok додається автоматично поруч із `CSRF_TRUSTED_ORIGINS` (`ALLOWED_HOSTS.append(_ngrok_domain)`).
У `.env.example`: `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,[::1],nginx,web` — `nginx` і `web` є іменами сервісів Docker Compose, з таким `Host` приходять запити між контейнерами. На сервері додай свій домен: `DJANGO_ALLOWED_HOSTS=example.com,www.example.com`.

Без `ALLOWED_HOSTS` при `DEBUG=False` Django відхиляє всі запити (`Invalid HTTP_HOST header`).

**Навіщо список, а не `'*'`.** `request.get_host()` повертає хост лише якщо він є в `ALLOWED_HOSTS`, і саме з нього Django будує **абсолютні** посилання — наприклад, у листі `PasswordResetView`.
Оскільки за nginx увімкнено `USE_X_FORWARDED_HOST = True`, хост береться із заголовка `X-Forwarded-Host`, який може підставити будь-хто. З `'*'` лист скидання пароля прийшов би з нашого сервера, але з посиланням і токеном на чужий домен; зі списком Django відповідає `400 Bad Request` (`DisallowedHost`).

Перевірка (стек запущено, Django на порту `8001`): `curl -i -H "X-Forwarded-Host: evil.example" http://localhost:8001/accounts/login/` → `400`.

**Документація:**

- [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts)
- [Host header validation (Security in Django)](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting)
- [`USE_X_FORWARDED_HOST`](https://docs.djangoproject.com/en/5.2/ref/settings/#use-x-forwarded-host)
- [`PasswordResetView`](https://docs.djangoproject.com/en/5.2/topics/auth/default/#django.contrib.auth.views.PasswordResetView)

### `DEBUG` — лише через `DJANGO_DEBUG`

```python
# notes_project/settings.py
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
```

За замовчуванням `DEBUG` **вимкнений**: жовту сторінку з traceback видно лише з явним `DJANGO_DEBUG=1`.
У view не перехоплюй винятки, щоб повернути traceback у `HttpResponse`: Django сам покаже його лише при `DEBUG=True`, а в production віддасть сторінку 500 і запише помилку в лог.

**Документація:**

- [`DEBUG`](https://docs.djangoproject.com/en/5.2/ref/settings/#debug)
- [Error reporting](https://docs.djangoproject.com/en/5.2/howto/error-reporting/)

### `SECRET_KEY` — лише з оточення

```python
# notes_project/settings.py
SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "django-insecure-crispy-notes-dev-key-change-in-production",
)
# SECRET_KEY — основа безпеки сесій, CSRF і підписів.
# НІКОЛИ не комітити реальний SECRET_KEY у репозиторій!
# Якщо SECRET_KEY витік → хакер може підробляти sessionid cookies
# → входити за будь-якого юзера без пароля
# і підробляти токени скидання пароля.
```

Запасне значення — **лише для локальної розробки**: воно лежить у публічному репозиторії. Префікс `django-insecure-` помітить `check --deploy` (`security.W009`).
На сервері ключ задається через `.env` (файл не комітиться):

```bash
docker compose run --rm web python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# .env на сервері:
SECRET_KEY=<згенероване значення>
```

У власному production-проєкті надійніше `SECRET_KEY = os.environ["SECRET_KEY"]` — без змінної застосунок не стартує (`KeyError`).

---

## Production HTTPS settings (вмикаються через змінні оточення)

HTTPS-налаштування керуються змінними оточення, тому на сервері їх вмикає `.env`, а не редагування коду:

```python
# notes_project/settings.py
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE   # session cookie тільки через HTTPS
CSRF_COOKIE_SECURE = _SECURE      # CSRF cookie тільки через HTTPS
# HSTS: браузер запам'ятовує "лише HTTPS". Починайте з малого значення (3600),
# переконайтеся, що все працює, і лише потім збільшуйте до року (31536000).
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "3600")) if _SECURE else 0
# HTTP → HTTPS зазвичай робить nginx. Вмикайте в Django лише якщо проксі цього не робить
# (healthcheck контейнера ходить на http://127.0.0.1 і теж отримав би 301).
SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"
```

| Змінна оточення | За замовчуванням | Що вмикає | Без цього |
|---|---|---|---|
| `DJANGO_SECURE=1` | `0` | `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS | Man-in-the-middle може перехопити `sessionid` по HTTP |
| `DJANGO_HSTS_SECONDS` | `3600` | `SECURE_HSTS_SECONDS` (лише якщо `DJANGO_SECURE=1`) | браузер дозволяє перший запит по HTTP → можливий SSL-stripping |
| `DJANGO_SSL_REDIRECT=1` | `0` | `SECURE_SSL_REDIRECT`: HTTP → 301 → HTTPS у Django | редирект має робити nginx |

`SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`: nginx приймає HTTPS і передає Django HTTP із заголовком `X-Forwarded-Proto: https`. Без цього `request.is_secure()` завжди `False`, і `SECURE_SSL_REDIRECT` зациклив би редиректи.
Локально лишай `DJANGO_SECURE=0`: браузер не надсилає `Secure`-cookie по `http://localhost`, і логін «не тримається».

!!! warning "HSTS важко відкотити"
    Браузер кешує `Strict-Transport-Security` на `max-age` секунд і весь цей час **відмовляється** йти на сайт по HTTP. Тому стартове значення — `3600`; до `31536000` (рік) збільшуй, коли HTTPS працює стабільно.

Приклад `.env` на сервері з HTTPS:

```bash
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=example.com,www.example.com
DJANGO_SECURE=1
DJANGO_HSTS_SECONDS=3600
DJANGO_SSL_REDIRECT=0   # редирект HTTP → HTTPS робить nginx
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
```

**Документація:**

- [SSL/HTTPS (Security in Django)](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https)
- [`SESSION_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#session-cookie-secure)
- [`CSRF_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#csrf-cookie-secure)
- [`SECURE_HSTS_SECONDS`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-hsts-seconds)
- [HTTP Strict Transport Security (SecurityMiddleware)](https://docs.djangoproject.com/en/5.2/ref/middleware/#http-strict-transport-security)
- [`SECURE_SSL_REDIRECT`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-ssl-redirect)
- [`SECURE_PROXY_SSL_HEADER`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header)

---

## Повний security блок у settings.py

**Для crispy_notes_project:**

```python
# hello_project/settings.py:

# ── Auth redirects ─────────────────────────────────────────────────────────────
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/notes/'
LOGOUT_REDIRECT_URL = '/accounts/login/'

# ── Web Security ──────────────────────────────────────────────────────────────
SESSION_COOKIE_HTTPONLY = True     # JS не читає sessionid (XSS захист)
CSRF_COOKIE_HTTPONLY = False       # JS читає csrftoken (для fetch/axios)
SESSION_COOKIE_SAMESITE = "Lax"   # CSRF захист для cookies
X_FRAME_OPTIONS = "DENY"          # Clickjacking захист
SECURE_CONTENT_TYPE_NOSNIFF = True # MIME sniffing захист

# Production HTTPS: у навчальному проєкті можна розкоментувати на сервері,
# але краще керувати через змінні оточення — як у notes_chat_app нижче.
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True
# SECURE_SSL_REDIRECT = True
# SECURE_HSTS_SECONDS = 3600   # спершу мале значення, потім 31536000

# ── Messages → Bootstrap alert variants ────────────────────────────────────────
from django.contrib.messages import constants as messages_constants
MESSAGE_TAGS = {
    messages_constants.DEBUG:   'secondary',
    messages_constants.INFO:    'info',
    messages_constants.SUCCESS: 'success',
    messages_constants.WARNING: 'warning',
    messages_constants.ERROR:   'danger',
}
```

**Для notes_chat_app (додаткові налаштування):**

```python
# notes_project/settings.py:

# ── ngrok CSRF ────────────────────────────────────────────────────────────────
_ngrok_domain = os.environ.get('NGROK_DOMAIN', '')
CSRF_TRUSTED_ORIGINS = [f'https://{_ngrok_domain}'] if _ngrok_domain else []

# ── Web Security ──────────────────────────────────────────────────────────────
SESSION_COOKIE_HTTPONLY = True      # JS не читає sessionid (XSS захист)
CSRF_COOKIE_HTTPONLY = False        # JS читає csrftoken (для fetch у WebSocket чаті)
SESSION_COOKIE_SAMESITE = "Lax"    # CSRF захист для cookies
X_FRAME_OPTIONS = "DENY"           # Clickjacking захист
SECURE_CONTENT_TYPE_NOSNIFF = True  # MIME sniffing захист

# ── Proxy (nginx) ─────────────────────────────────────────────────────────────
USE_X_FORWARDED_HOST = True                                  # хост з X-Forwarded-Host
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # HTTPS визначає nginx

# ── Production HTTPS (через env, див. вище) ───────────────────────────────────
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE
CSRF_COOKIE_SECURE = _SECURE
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "3600")) if _SECURE else 0
SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"
```

`USE_X_FORWARDED_HOST = True` можна вмикати **лише** разом зі списком `ALLOWED_HOSTS` без `'*'` — див. [ALLOWED_HOSTS](#allowed-hosts).

---

## ngrok і `CSRF_TRUSTED_ORIGINS`

У `notes_chat_app` є ngrok для публічного доступу. Django перевіряє `Origin` заголовок при POST через HTTPS:

```python
# settings.py (вже реалізовано):
_ngrok_domain = os.environ.get('NGROK_DOMAIN', '')
CSRF_TRUSTED_ORIGINS = [f'https://{_ngrok_domain}'] if _ngrok_domain else []
# = ['https://fawn-natural-mayfly.ngrok-free.app']

# .env:
# NGROK_DOMAIN=fawn-natural-mayfly.ngrok-free.app

# Без CSRF_TRUSTED_ORIGINS:
# POST /accounts/login/ через ngrok → 403 Forbidden: CSRF verification failed
# Origin: https://fawn-natural-mayfly.ngrok-free.app — не в trusted origins!
```

---

## Атаки, від яких захищають ці налаштування — конкретні сценарії

### XSS → Session Hijacking (SESSION_COOKIE_HTTPONLY)

```
Атака:
1. Зловмисник знаходить XSS уразливість (наприклад, вставляє <script> у коментар)
2. JavaScript у браузері Alice виконує: document.cookie
3. Повертає: "sessionid=abc123; csrftoken=xyz..."
4. Відправляє cookie на evil.com → зловмисник входить під Alice

Захист SESSION_COOKIE_HTTPONLY = True:
document.cookie → "csrftoken=xyz..."  (sessionid ВІДСУТНІЙ — HttpOnly не читається JS)
Зловмисник не може вкрасти sessionid навіть при XSS.
```

### CSRF Attack (SESSION_COOKIE_SAMESITE + {% csrf_token %})

```
Атака (без захисту):
1. Alice залогінена в mysite.com → браузер зберігає sessionid cookie
2. Alice відкриває evil.com — там прихована форма:
   <form action="https://mysite.com/notes/delete/1/" method="post">
   <input type="hidden" name="confirm" value="yes">
   JavaScript: form.submit()
3. Браузер надсилає запит до mysite.com → автоматично додає cookie Alice!
4. Сервер бачить валідний sessionid → виконує дію як Alice

Захист SESSION_COOKIE_SAMESITE = "Lax":
  Cookie не надсилається з крос-сайтових POST запитів
  evil.com → form.submit() → cookie НЕ додається → 403

Захист {% csrf_token %}:
  POST без csrfmiddlewaretoken → 403 Forbidden
  evil.com не знає поточний токен Alice → атака неможлива
```

### Clickjacking (X_FRAME_OPTIONS)

```
Атака:
1. evil.com вбудовує mysite.com через <iframe>
2. Накладає прозорий div поверх кнопки "Видалити акаунт"
3. Alice думає що клікає на evil.com, насправді клікає по прихованому mysite.com
4. Дія виконується на mysite.com під сесією Alice

Захист X_FRAME_OPTIONS = "DENY":
Браузер відмовляється вбудовувати mysite.com у <iframe>
Content-Security-Policy: frame-ancestors 'none'  (сучасна CSP-альтернатива, працює і для HTTP, і для HTTPS)
```

---

## Перевірка security headers у браузері

```
F12 → Network → будь-який запит → Response Headers:

X-Frame-Options: DENY                ← X_FRAME_OPTIONS = "DENY"
X-Content-Type-Options: nosniff      ← SECURE_CONTENT_TYPE_NOSNIFF = True

(При HTTPS, з DJANGO_SECURE=1 і DJANGO_HSTS_SECONDS=3600:)
Strict-Transport-Security: max-age=3600  ← SECURE_HSTS_SECONDS = 3600
```

### Перевірити security deployment checklist Django

```bash
docker compose exec web python manage.py check --deploy
```

Показує попередження про security налаштування. В dev очікується частина попереджень (наприклад, HTTPS-специфічні). У production — мають бути зеленими.

Щоб перевірити саме **production-конфігурацію**, передай змінні так, як вони будуть задані на сервері:

```bash
docker compose run --rm \
  -e DJANGO_DEBUG=0 \
  -e DJANGO_ALLOWED_HOSTS=example.com \
  -e DJANGO_SECURE=1 \
  -e SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')" \
  web python manage.py check --deploy
```

Попередження, які можуть з'явитися, і що вони означають:

| Попередження | Чому може залишитися | Що зробити |
|---|---|---|
| `security.W008` (`SECURE_SSL_REDIRECT`) | редирект HTTP → HTTPS робить nginx | нічого, якщо nginx справді редиректить; або `DJANGO_SSL_REDIRECT=1` |
| `security.W009` (`SECRET_KEY`) | спрацював fallback `django-insecure-...` | задати `SECRET_KEY` в `.env` сервера |
| `security.W005`, `security.W021` (HSTS subdomains / preload) | свідомо не ввімкнено | вмикати, лише коли **всі** піддомени на HTTPS і HSTS стабільно працює |

Приклад виводу:
```
SystemCheckError: System check identified some issues:

WARNINGS:
?: (security.W004) You have not set a value for the SECURE_HSTS_SECONDS setting.
?: (security.W009) Your SECRET_KEY has less than 50 characters, ...
?: (security.W012) SESSION_COOKIE_SECURE is not set to True.
```

---

## У книзі

- [Частина VII. Auth і Security](../../07_auth_and_security/README.md) — OWASP Top 10, XSS, CSRF, IDOR, SQL Injection, Django захист на кожному рівні

---

## Офіційна документація

- [Django: Security in Django](https://docs.djangoproject.com/en/5.2/topics/security/) — огляд всіх механізмів
- [Django: Clickjacking protection](https://docs.djangoproject.com/en/5.2/ref/clickjacking/) — X_FRAME_OPTIONS
- [Django: CSRF protection](https://docs.djangoproject.com/en/5.2/ref/csrf/) — як працює `{% csrf_token %}`
- [Django: Security settings](https://docs.djangoproject.com/en/5.2/ref/settings/#security) — всі security-налаштування з description
- [Django: Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) — `manage.py check --deploy`
- [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts) і [Host header validation](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting)
- [Django: SSL/HTTPS](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https) — `SECURE_*`, HSTS, проксі
- [MDN: HttpOnly](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#httponly) — Cookie HttpOnly attribute
- [MDN: SameSite](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#samesite) — SameSite Lax/Strict/None

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| `ALLOWED_HOSTS = ['*']` разом з `USE_X_FORWARDED_HOST = True` | підроблений `X-Forwarded-Host` потрапляє в посилання листа скидання пароля | список доменів з `DJANGO_ALLOWED_HOSTS` |
| `DEBUG = True` у коді або за замовчуванням | traceback і налаштування видно в браузері | `DJANGO_DEBUG`, за замовчуванням `0` |
| `except Exception` у view, що повертає traceback у `HttpResponse` | traceback видно навіть при `DEBUG=False` | не перехоплювати; Django віддасть 500 і запише лог |
| Сервер стартує з fallback `SECRET_KEY` з репозиторію | можна підробити сесії й токени скидання пароля | `SECRET_KEY` у `.env` сервера |
| HTTPS-налаштування закоментовані «розкоментуй на сервері» | захист забувають увімкнути, `git pull` перезаписує правки | `DJANGO_SECURE=1` в `.env` |
| `DJANGO_SECURE=1` на `http://localhost` | `Secure`-cookie не надсилаються, логін не тримається, CSRF 403 | локально `DJANGO_SECURE=0` |
| Одразу `SECURE_HSTS_SECONDS = 31536000` | зламаний сертифікат = сайт недоступний на рік | почати з `3600` |
| `SECURE_SSL_REDIRECT` без `SECURE_PROXY_SSL_HEADER` за nginx | нескінченні редиректи | `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` |

---

## Далі

Наступна глава: [Notes Chat App Auth](notes_chat_app_auth.md) — специфіка notes_chat_app: Docker запуск, `DATABASE_URL`, реєстрація, URL конфігурація, перевірка у браузері.
