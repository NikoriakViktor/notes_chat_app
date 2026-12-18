# Deployment Cheatsheet

---

## First run

```bash
cp .env.example .env
# Edit: SECRET_KEY, POSTGRES_PASSWORD, NGROK_AUTHTOKEN, NGROK_DOMAIN

docker compose up --build
# Expect: "Uvicorn running on http://0.0.0.0:8001"

open http://localhost          # via nginx
open http://localhost:4040     # ngrok dashboard
```

---

## Production checklist

### Required

| Parameter | Requirement |
|----------|--------|
| `SECRET_KEY` | Unique, 50+ characters, not "django-insecure-..." |
| `DEBUG` | `False` — `DJANGO_DEBUG=0` |
| `ALLOWED_HOSTS` | Specific domains, not `['*']` — `DJANGO_ALLOWED_HOSTS=your-domain.com,www.your-domain.com` |
| HTTPS cookies + HSTS | `DJANGO_SECURE=1`, `DJANGO_HSTS_SECONDS=3600` (after checking, `31536000`) |
| `SECURE_SSL_REDIRECT` | `DJANGO_SSL_REDIRECT=1` only if nginx doesn't do HTTP → HTTPS |
| `CSRF_TRUSTED_ORIGINS` | Includes the ngrok domain (added automatically from `NGROK_DOMAIN`) |
| `DATABASE_URL` | PostgreSQL with a strong password |
| `REDIS_URL` | Redis (not InMemoryChannelLayer) |
| `.env` | In `.gitignore`, not in git |
| `entrypoint.sh` | No `--reload` for Uvicorn |

### Verification

```bash
docker compose exec web python manage.py check --deploy
# Shows all security warnings before deploying
```

---

## Environment variables

```bash
# .env — required:
SECRET_KEY=<50+ characters>
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=localhost,your-domain.com
# Only on a server with HTTPS (keep 0 locally):
DJANGO_SECURE=1
DJANGO_HSTS_SECONDS=3600
DJANGO_SSL_REDIRECT=0
DATABASE_URL=postgres://user:pass@db:5432/dbname
REDIS_URL=redis://redis:6379/0
NGROK_AUTHTOKEN=<from the ngrok dashboard>
NGROK_DOMAIN=<your-subdomain.ngrok-free.app>

# Generate a SECRET_KEY:
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

---

## Docker Compose — common commands

```bash
docker compose up --build       # first run / after changing the Dockerfile
docker compose up -d            # background
docker compose down             # stop (volumes are kept)
docker compose down -v          # + remove volumes (reset the DB)
docker compose logs -f web      # follow the logs
docker compose exec web bash    # shell in the container
docker compose restart web      # restart web only
```

---

## Nginx — key parameters for WebSocket

```nginx
proxy_http_version 1.1;
proxy_set_header Upgrade $http_upgrade;
proxy_set_header Connection $connection_upgrade;
proxy_read_timeout 300s;
```

Without these lines, the WebSocket will not open.

---

## Redis — socket_timeout=None

```python
# settings.py — CRITICAL for idle WS connections:
"CONFIG": {
    "hosts": [{
        "address": REDIS_URL,
        "socket_timeout": None,       # ← not 5 (default)
        "health_check_interval": 30,
    }]
}
```

---

## Common mistakes

| Symptom | Cause | Fix |
|---------|---------|-------------|
| `403 CSRF` via ngrok | `CSRF_TRUSTED_ORIGINS` is not configured | Set `NGROK_DOMAIN` in `.env` (added to `CSRF_TRUSTED_ORIGINS` and `ALLOWED_HOSTS`) |
| `400 Bad Request`, `Invalid HTTP_HOST header` in the logs | the domain is not in `ALLOWED_HOSTS` | Add the domain to `DJANGO_ALLOWED_HOSTS` (not `*`) |
| Can't log in over `http://` | `DJANGO_SECURE=1` without HTTPS: `Secure` cookies are not sent | Locally `DJANGO_SECURE=0` |
| After SSL problems the browser won't open the site over HTTP | a large `SECURE_HSTS_SECONDS` from day one | Start with `DJANGO_HSTS_SECONDS=3600`, a year only after checking |
| `ERR_NGROK_8012` | ngrok and nginx are on different networks | Explicit `app-net` network |
| Static 404 | `collectstatic` was not run | Check entrypoint.sh |
| WS 400 via nginx | Missing Upgrade headers | `proxy_http_version 1.1` in nginx.conf |
| `TimeoutError: redis` | `socket_timeout=5` | `"socket_timeout": None` |
| web unhealthy | migrate or uvicorn crashes | `docker compose logs web` |

---

## HTTPS in production

`settings.py` is not edited: the HTTPS settings are switched on via env:

```bash
# .env on the server after configuring SSL:
DJANGO_SECURE=1            # SESSION_COOKIE_SECURE and CSRF_COOKIE_SECURE = True, enables HSTS
DJANGO_HSTS_SECONDS=3600   # start with an hour; after checking, 31536000 (a year)
DJANGO_SSL_REDIRECT=0      # 1 only if nginx doesn't redirect HTTP → HTTPS
```

```python
# notes_project/settings.py — how it is read:
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE
CSRF_COOKIE_SECURE = _SECURE
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "3600")) if _SECURE else 0
SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"
```

Documentation: [SSL/HTTPS](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https), [`SECURE_HSTS_SECONDS`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-hsts-seconds), [HSTS middleware](https://docs.djangoproject.com/en/5.2/ref/middleware/#http-strict-transport-security), [Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

```nginx
# nginx.conf — SSL termination:
server {
    listen 443 ssl;
    ssl_certificate     /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
}
server {
    listen 80;
    return 301 https://$host$request_uri;
}
```
