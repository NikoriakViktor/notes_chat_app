---
title: "Django security settings: DEBUG, ALLOWED_HOSTS, CSRF origins"
description: "On a server DEBUG must be False, ALLOWED_HOSTS must contain your domain, and SECRET_KEY must come from an environment variable."
---

# Django security settings: DEBUG, ALLOWED_HOSTS, CSRF origins

**In short.** On a server `DEBUG` must be `False`, `ALLOWED_HOSTS` must contain your domain, and `SECRET_KEY` must come from an environment variable. With HTTPS turn on secure cookies and HSTS, and add the external address to `CSRF_TRUSTED_ORIGINS`.

What you already have: login, permissions and groups in the code. What this page adds: **security settings** in `settings.py`: what is off for local development and what to turn on on the server.

> Django has plenty of security settings. Most of them are "off" by default
> so as not to break localhost development. In production you need to turn them on.

---

## Table: each setting and what it protects against

| Setting | Value | What it protects against |
|-----------|----------|-----------------|
| `SESSION_COOKIE_HTTPONLY = True` | JS cannot read sessionid | XSS → Session Hijacking |
| `SESSION_COOKIE_SAMESITE = "Lax"` | Cookie only from the same site | CSRF via cross-site forms |
| `CSRF_COOKIE_HTTPONLY = False` | JS can read csrftoken | (False = for fetch/axios in the WebSocket chat) |
| `X_FRAME_OPTIONS = "DENY"` | Forbids `<iframe>` embedding | Clickjacking attacks |
| `SECURE_CONTENT_TYPE_NOSNIFF = True` | Don't "guess" the MIME type | XSS via forged files |
| `DEBUG = False` (`DJANGO_DEBUG=0`) | Hides stack traces | Leaking SECRET_KEY and code |
| `ALLOWED_HOSTS` from `DJANGO_ALLOWED_HOSTS` | Only these domains, no `'*'` | Host header attacks, poisoned links in emails |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` (`DJANGO_SECURE=1`) | Cookies only over HTTPS | Intercepting `sessionid` over HTTP |
| `SECURE_HSTS_SECONDS` (`DJANGO_HSTS_SECONDS`) | The browser uses HTTPS only | SSL stripping |
| `CSRF_TRUSTED_ORIGINS = [...]` | Allowed HTTPS origins | CSRF via ngrok/proxy |

---

## What leaks with `DEBUG = True` in production

```
A server error with DEBUG=True shows:
  ✗ The full stack trace (file paths, function names, lines of code)
  ✗ The values of ALL local variables at the moment of the error
  ✗ SECRET_KEY leaks! (an attacker can forge session cookies and CSRF tokens)
  ✗ All SQL queries are kept in memory → memory leak under load
  ✗ INSTALLED_APPS, DATABASES, MIDDLEWARE — the whole config is visible in the browser

DEBUG = False + ALLOWED_HOSTS = ['mysite.com'] are mandatory in production.
In Notes Chat App: DJANGO_DEBUG=0 and DJANGO_ALLOWED_HOSTS=mysite.com in .env on the server.
```

---

## ALLOWED_HOSTS, DEBUG and SECRET_KEY

### `ALLOWED_HOSTS` — from the environment, without `'*'` { #allowed-hosts }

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

The ngrok domain is added automatically next to `CSRF_TRUSTED_ORIGINS` (`ALLOWED_HOSTS.append(_ngrok_domain)`).
In `.env.example`: `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,[::1],nginx,web` — `nginx` and `web` are Docker Compose service names; requests between containers arrive with that `Host`. On the server add your domain: `DJANGO_ALLOWED_HOSTS=example.com,www.example.com`.

Without `ALLOWED_HOSTS`, with `DEBUG=False` Django rejects every request (`Invalid HTTP_HOST header`).

**Why a list and not `'*'`.** `request.get_host()` returns the host only if it is in `ALLOWED_HOSTS`, and Django builds **absolute** links from it — for example in the `PasswordResetView` email.
Because `USE_X_FORWARDED_HOST = True` is on behind nginx, the host comes from the `X-Forwarded-Host` header, which anyone can set. With `'*'` the password reset email would come from our server but carry a link and token to someone else's domain; with a list Django answers `400 Bad Request` (`DisallowedHost`).

Check (stack running, Django on port `8001`): `curl -i -H "X-Forwarded-Host: evil.example" http://localhost:8001/accounts/login/` → `400`.

**Documentation:**

- [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts)
- [Host header validation (Security in Django)](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting)
- [`USE_X_FORWARDED_HOST`](https://docs.djangoproject.com/en/5.2/ref/settings/#use-x-forwarded-host)
- [`PasswordResetView`](https://docs.djangoproject.com/en/5.2/topics/auth/default/#django.contrib.auth.views.PasswordResetView)

### `DEBUG` — only via `DJANGO_DEBUG`

```python
# notes_project/settings.py
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
```

By default `DEBUG` is **off**: the yellow traceback page appears only with an explicit `DJANGO_DEBUG=1`.
Do not catch exceptions in a view to return the traceback in an `HttpResponse`: Django shows it only with `DEBUG=True`, and in production it returns a 500 page and logs the error.

**Documentation:**

- [`DEBUG`](https://docs.djangoproject.com/en/5.2/ref/settings/#debug)
- [Error reporting](https://docs.djangoproject.com/en/5.2/howto/error-reporting/)

### `SECRET_KEY` — only from the environment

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

The fallback value is **for local development only**: it sits in a public repository. `check --deploy` flags the `django-insecure-` prefix (`security.W009`).
On the server the key is set via `.env` (the file is not committed):

```bash
docker compose run --rm web python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# .env on the server:
SECRET_KEY=<generated value>
```

In your own production project `SECRET_KEY = os.environ["SECRET_KEY"]` is safer — without the variable the app does not start (`KeyError`).

---

## Production HTTPS settings (enabled via environment variables)

The HTTPS settings are driven by environment variables, so on the server `.env` turns them on, not editing the code:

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

| Environment variable | Default | What it enables | Without it |
|---|---|---|---|
| `DJANGO_SECURE=1` | `0` | `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS | a man-in-the-middle can intercept `sessionid` over HTTP |
| `DJANGO_HSTS_SECONDS` | `3600` | `SECURE_HSTS_SECONDS` (only if `DJANGO_SECURE=1`) | the browser allows the first request over HTTP → SSL stripping is possible |
| `DJANGO_SSL_REDIRECT=1` | `0` | `SECURE_SSL_REDIRECT`: HTTP → 301 → HTTPS in Django | nginx must do the redirect |

`SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`: nginx accepts HTTPS and passes HTTP to Django with the `X-Forwarded-Proto: https` header. Without it `request.is_secure()` is always `False`, and `SECURE_SSL_REDIRECT` would loop redirects.
Locally keep `DJANGO_SECURE=0`: the browser does not send `Secure` cookies to `http://localhost`, and the login "does not stick".

!!! warning "HSTS is hard to roll back"
    The browser caches `Strict-Transport-Security` for `max-age` seconds and all that time **refuses** to visit the site over HTTP. So the starting value is `3600`; raise it to `31536000` (a year) once HTTPS works reliably.

Example `.env` on a server with HTTPS:

```bash
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=example.com,www.example.com
DJANGO_SECURE=1
DJANGO_HSTS_SECONDS=3600
DJANGO_SSL_REDIRECT=0   # nginx does the HTTP → HTTPS redirect
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
```

**Documentation:**

- [SSL/HTTPS (Security in Django)](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https)
- [`SESSION_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#session-cookie-secure)
- [`CSRF_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#csrf-cookie-secure)
- [`SECURE_HSTS_SECONDS`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-hsts-seconds)
- [HTTP Strict Transport Security (SecurityMiddleware)](https://docs.djangoproject.com/en/5.2/ref/middleware/#http-strict-transport-security)
- [`SECURE_SSL_REDIRECT`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-ssl-redirect)
- [`SECURE_PROXY_SSL_HEADER`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header)

---

## Full security block in settings.py

**For crispy_notes_project:**

```python
# hello_project/settings.py:

# ── Auth redirects ─────────────────────────────────────────────────────────────
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/notes/'
LOGOUT_REDIRECT_URL = '/accounts/login/'

# ── Web Security ──────────────────────────────────────────────────────────────
SESSION_COOKIE_HTTPONLY = True     # JS cannot read sessionid (XSS protection)
CSRF_COOKIE_HTTPONLY = False       # JS can read csrftoken (for fetch/axios)
SESSION_COOKIE_SAMESITE = "Lax"   # CSRF protection for cookies
X_FRAME_OPTIONS = "DENY"          # Clickjacking protection
SECURE_CONTENT_TYPE_NOSNIFF = True # MIME sniffing protection

# Production HTTPS: in the learning project you can uncomment these on the server,
# but it is better to control them via environment variables — as in notes_chat_app below.
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True
# SECURE_SSL_REDIRECT = True
# SECURE_HSTS_SECONDS = 3600   # a small value first, then 31536000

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

**For notes_chat_app (additional settings):**

```python
# notes_project/settings.py:

# ── ngrok CSRF ────────────────────────────────────────────────────────────────
_ngrok_domain = os.environ.get('NGROK_DOMAIN', '')
CSRF_TRUSTED_ORIGINS = [f'https://{_ngrok_domain}'] if _ngrok_domain else []

# ── Web Security ──────────────────────────────────────────────────────────────
SESSION_COOKIE_HTTPONLY = True      # JS cannot read sessionid (XSS protection)
CSRF_COOKIE_HTTPONLY = False        # JS can read csrftoken (for fetch in the WebSocket chat)
SESSION_COOKIE_SAMESITE = "Lax"    # CSRF protection for cookies
X_FRAME_OPTIONS = "DENY"           # Clickjacking protection
SECURE_CONTENT_TYPE_NOSNIFF = True  # MIME sniffing protection

# ── Proxy (nginx) ─────────────────────────────────────────────────────────────
USE_X_FORWARDED_HOST = True                                  # host from X-Forwarded-Host
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # nginx decides HTTPS

# ── Production HTTPS (via env, see above) ─────────────────────────────────────
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE
CSRF_COOKIE_SECURE = _SECURE
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "3600")) if _SECURE else 0
SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"
```

`USE_X_FORWARDED_HOST = True` may be enabled **only** together with an `ALLOWED_HOSTS` list without `'*'` — see [ALLOWED_HOSTS](#allowed-hosts).

---

## ngrok and `CSRF_TRUSTED_ORIGINS`

`notes_chat_app` uses ngrok for public access. Django checks the `Origin` header on POST over HTTPS:

```python
# settings.py (already implemented):
_ngrok_domain = os.environ.get('NGROK_DOMAIN', '')
CSRF_TRUSTED_ORIGINS = [f'https://{_ngrok_domain}'] if _ngrok_domain else []
# = ['https://fawn-natural-mayfly.ngrok-free.app']

# .env:
# NGROK_DOMAIN=fawn-natural-mayfly.ngrok-free.app

# Without CSRF_TRUSTED_ORIGINS:
# POST /accounts/login/ via ngrok → 403 Forbidden: CSRF verification failed
# Origin: https://fawn-natural-mayfly.ngrok-free.app — not in trusted origins!
```

---

## Attacks these settings protect against — concrete scenarios

### XSS → Session Hijacking (SESSION_COOKIE_HTTPONLY)

```
Attack:
1. The attacker finds an XSS vulnerability (for example, injects <script> into a comment)
2. JavaScript in Alice's browser runs: document.cookie
3. It returns: "sessionid=abc123; csrftoken=xyz..."
4. Sends the cookie to evil.com → the attacker logs in as Alice

Protection SESSION_COOKIE_HTTPONLY = True:
document.cookie → "csrftoken=xyz..."  (sessionid is MISSING — HttpOnly is not readable by JS)
The attacker cannot steal sessionid even with XSS.
```

### CSRF Attack (SESSION_COOKIE_SAMESITE + {% csrf_token %})

```
Attack (without protection):
1. Alice is logged in to mysite.com → the browser stores the sessionid cookie
2. Alice opens evil.com — it has a hidden form:
   <form action="https://mysite.com/notes/delete/1/" method="post">
   <input type="hidden" name="confirm" value="yes">
   JavaScript: form.submit()
3. The browser sends the request to mysite.com → automatically adds Alice's cookie!
4. The server sees a valid sessionid → performs the action as Alice

Protection SESSION_COOKIE_SAMESITE = "Lax":
  The cookie is not sent with cross-site POST requests
  evil.com → form.submit() → the cookie is NOT added → 403

Protection {% csrf_token %}:
  POST without csrfmiddlewaretoken → 403 Forbidden
  evil.com doesn't know Alice's current token → the attack is impossible
```

### Clickjacking (X_FRAME_OPTIONS)

```
Attack:
1. evil.com embeds mysite.com via an <iframe>
2. Places a transparent div over the "Delete account" button
3. Alice thinks she is clicking on evil.com, but she is actually clicking the hidden mysite.com
4. The action is performed on mysite.com under Alice's session

Protection X_FRAME_OPTIONS = "DENY":
The browser refuses to embed mysite.com in an <iframe>
Content-Security-Policy: frame-ancestors 'none'  (the modern CSP alternative, works over both HTTP and HTTPS)
```

---

## Checking security headers in the browser

```
F12 → Network → any request → Response Headers:

X-Frame-Options: DENY                ← X_FRAME_OPTIONS = "DENY"
X-Content-Type-Options: nosniff      ← SECURE_CONTENT_TYPE_NOSNIFF = True

(Over HTTPS, with DJANGO_SECURE=1 and DJANGO_HSTS_SECONDS=3600:)
Strict-Transport-Security: max-age=3600  ← SECURE_HSTS_SECONDS = 3600
```

### Run Django's security deployment checklist

```bash
docker compose exec web python manage.py check --deploy
```

It shows warnings about security settings. In dev some warnings are expected (for example, HTTPS-specific ones). In production they should all be green.

To check the **production configuration** specifically, pass the variables the way they will be set on the server:

```bash
docker compose run --rm \
  -e DJANGO_DEBUG=0 \
  -e DJANGO_ALLOWED_HOSTS=example.com \
  -e DJANGO_SECURE=1 \
  -e SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')" \
  web python manage.py check --deploy
```

Warnings that may appear and what they mean:

| Warning | Why it may remain | What to do |
|---|---|---|
| `security.W008` (`SECURE_SSL_REDIRECT`) | nginx does the HTTP → HTTPS redirect | nothing, if nginx really redirects; or `DJANGO_SSL_REDIRECT=1` |
| `security.W009` (`SECRET_KEY`) | the `django-insecure-...` fallback kicked in | set `SECRET_KEY` in the server's `.env` |
| `security.W005`, `security.W021` (HSTS subdomains / preload) | deliberately off | enable only when **all** subdomains are on HTTPS and HSTS works reliably |

Example output:
```
SystemCheckError: System check identified some issues:

WARNINGS:
?: (security.W004) You have not set a value for the SECURE_HSTS_SECONDS setting.
?: (security.W009) Your SECRET_KEY has less than 50 characters, ...
?: (security.W012) SESSION_COOKIE_SECURE is not set to True.
```

---

## In the book

- [Part VII. Auth and Security](../../07_auth_and_security/README.md) — OWASP Top 10, XSS, CSRF, IDOR, SQL Injection, Django protection at every level

---

## Official documentation

- [Django: Security in Django](https://docs.djangoproject.com/en/5.2/topics/security/) — an overview of all mechanisms
- [Django: Clickjacking protection](https://docs.djangoproject.com/en/5.2/ref/clickjacking/) — X_FRAME_OPTIONS
- [Django: CSRF protection](https://docs.djangoproject.com/en/5.2/ref/csrf/) — how `{% csrf_token %}` works
- [Django: Security settings](https://docs.djangoproject.com/en/5.2/ref/settings/#security) — all security settings with descriptions
- [Django: Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) — `manage.py check --deploy`
- [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts) and [Host header validation](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting)
- [Django: SSL/HTTPS](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https) — `SECURE_*`, HSTS, proxy
- [MDN: HttpOnly](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#httponly) — Cookie HttpOnly attribute
- [MDN: SameSite](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#samesite) — SameSite Lax/Strict/None

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| `ALLOWED_HOSTS = ['*']` together with `USE_X_FORWARDED_HOST = True` | a forged `X-Forwarded-Host` ends up in the password reset email link | a list of domains from `DJANGO_ALLOWED_HOSTS` |
| `DEBUG = True` in code or by default | traceback and settings are visible in the browser | `DJANGO_DEBUG`, default `0` |
| `except Exception` in a view that returns the traceback in an `HttpResponse` | the traceback is visible even with `DEBUG=False` | do not catch; Django returns a 500 and logs it |
| The server starts with the fallback `SECRET_KEY` from the repository | sessions and password reset tokens can be forged | `SECRET_KEY` in the server's `.env` |
| HTTPS settings commented out, "uncomment on the server" | protection gets forgotten, `git pull` overwrites edits | `DJANGO_SECURE=1` in `.env` |
| `DJANGO_SECURE=1` on `http://localhost` | `Secure` cookies are not sent, login does not stick, CSRF 403 | `DJANGO_SECURE=0` locally |
| `SECURE_HSTS_SECONDS = 31536000` right away | a broken certificate = site unreachable for a year | start with `3600` |
| `SECURE_SSL_REDIRECT` without `SECURE_PROXY_SSL_HEADER` behind nginx | endless redirects | `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` |

---

## Next

Next chapter: [Notes Chat App Auth](notes_chat_app_auth.md) — notes_chat_app specifics: running with Docker, `DATABASE_URL`, registration, URL configuration, checking in the browser.
