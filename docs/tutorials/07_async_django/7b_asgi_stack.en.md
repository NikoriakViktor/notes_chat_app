---
title: "Django asgi.py for WebSocket: ProtocolTypeRouter and auth"
description: "How to set up asgi.py for a Django chat: ProtocolTypeRouter, AuthMiddlewareStack, the Origin check, routing.py, Nginx and common errors."
---

# Django asgi.py for WebSocket: ProtocolTypeRouter and auth

**In short.** In `asgi.py` the `ProtocolTypeRouter` class separates HTTP and WebSocket. `AuthMiddlewareStack` uses the session cookie to put the user in `scope["user"]`, and `AllowedHostsOriginValidator` rejects connections from other sites.

What you already have: the WebSocket protocol. What this page adds: **the ASGI stack** — how `asgi.py` splits HTTP from WebSocket and how `AuthMiddlewareStack` gives the consumer `scope["user"]`.

---

## WSGI vs ASGI

| | WSGI | ASGI |
|--|------|------|
| **Standard** | PEP 3333 (2010) | ASGI specification (asgi.readthedocs.io, not a PEP) |
| **Protocols** | HTTP only | HTTP + WebSocket + others |
| **Model** | Synchronous (one request = one thread) | Asynchronous (coroutines) |
| **Servers** | Gunicorn, uWSGI | Uvicorn, Daphne, Hypercorn |
| **Django** | Standard runserver | Requires an ASGI application + channels |
| **WebSocket** | ❌ Not supported | ✅ Natively |

---

## Architecture of the notes_chat_app ASGI stack

```
Browser (HTTP)          Browser (WebSocket)
      │                        │
      ▼                        ▼
   nginx :80  (reverse proxy — forwards requests)
      │                        │
      ▼                        ▼
   Uvicorn ASGI :8001  (one process — both protocols)
      │
      ▼
   ProtocolTypeRouter  (notes_project/asgi.py)
      │
      ├── protocol == "http"
      │       ▼
      │   Django HTTP app (views.py, urls.py, templates)
      │
      └── protocol == "websocket"
              ▼
          AllowedHostsOriginValidator  (Origin ∈ ALLOWED_HOSTS?)
              ▼
          AuthMiddlewareStack
              ▼
          WebSocket URLRouter  (notes_project/routing.py)
              ▼
          GroupChatConsumer  (notes_app/consumers.py)
              │
              ├──► PostgreSQL (via database_sync_to_async)
              └──► InMemoryChannelLayer / RedisChannelLayer (pub/sub)
```

| Component | Role | Equivalent in HTTP Django |
|-----------|------|---------------------|
| `ProtocolTypeRouter` | Distinguishes HTTP and WS by protocol type | `ROOT_URLCONF` |
| `AllowedHostsOriginValidator` | Rejects a WS handshake from a foreign `Origin` | `CsrfViewMiddleware` (checks where a request comes from) |
| `AuthMiddlewareStack` | Reads the session cookie → `scope['user']` | `@login_required` decorator |
| `WebSocket URLRouter` | Routes a WS URL to a Consumer | `urls.py` |
| `GroupChatConsumer` | Handles the WS connection for its whole lifetime | `view` (but lives longer) |
| `InMemoryChannelLayer` | Pub/sub broadcast between consumers | _(no direct equivalent)_ |

---

## asgi.py — the entry point

```python
# notes_project/asgi.py
import os
from django.core.asgi import get_asgi_application
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'notes_project.settings')

# CRITICAL: get_asgi_application() BEFORE any import from notes_app
# The Django app registry (AppConfig.ready()) must be initialized
# BEFORE importing models or consumers.
# If you change the order → AppRegistryNotReady exception.
django_asgi_app = get_asgi_application()

# Only after get_asgi_application() is it safe to import from notes_app
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator
from notes_project.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    # HTTP → regular Django (views.py, templates);
    # ASGIStaticFilesHandler serves /static/ straight from Django (handy in development;
    # in the Docker stack nginx serves /static/)
    "http": ASGIStaticFilesHandler(django_asgi_app),

    # WebSocket → Origin check → Auth middleware → URL router → Consumer
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(websocket_urlpatterns)
        )
    ),
})
```

The order of the wrappers matters: `AllowedHostsOriginValidator` is the **outer** layer. A foreign handshake is rejected before `AuthMiddlewareStack` goes to the database for the session. Why it is needed is explained in the [AllowedHostsOriginValidator](#allowedhostsoriginvalidator-protection-against-cross-site-websocket-hijacking) section below.

### The critical import order

```python
# ❌ WRONG — AppRegistryNotReady:
from notes_project.routing import websocket_urlpatterns   # ← BEFORE get_asgi_application()
django_asgi_app = get_asgi_application()

# ✅ CORRECT:
django_asgi_app = get_asgi_application()                  # ← FIRST
from notes_project.routing import websocket_urlpatterns   # ← THEN
```

**Why this matters so much:**

```
The Django app registry is initialized when get_asgi_application() is called.
Until that moment:
  - models are not loaded
  - AppConfig.ready() has not run
  - any import from notes_app.consumers → AppRegistryNotReady

A typical mistake:
  from notes_project.routing import websocket_urlpatterns
  # routing.py: from notes_app import consumers
  # consumers.py: from notes_app.models import ChatMessage
  # → AppRegistryNotReady!
```

---

## AuthMiddlewareStack — scope["user"] from the session

```
WebSocket handshake request:
  GET /ws/groups/7/chat/
  Cookie: sessionid=abc123xyz

AuthMiddlewareStack:
  1. Reads the sessionid cookie from the handshake headers
  2. Finds the session in the Django session backend (DB)
  3. Loads the User from the session
  4. Puts it into scope['user']

Consumer:
  self.user = self.scope['user']
  # → User object (or AnonymousUser if not logged in)
```

### What scope is

In ASGI, `scope` is a dictionary with the connection's metadata. It is the equivalent of `request` in HTTP views, but for WebSocket:

```python
# scope for a WebSocket connection:
{
    'type': 'websocket',
    'path': '/ws/groups/7/chat/',
    'url_route': {
        'kwargs': {'group_pk': '7'}   # ← from the URL pattern
    },
    'user': <User: dmytro>,           # ← loaded by AuthMiddlewareStack
    'headers': [...],                 # ← handshake request headers
    'session': <Session>,             # ← Django session
}
```

### How the Consumer uses scope

```python
async def connect(self):
    self.user = self.scope['user']
    # ↑ User is already loaded by AuthMiddlewareStack

    self.group_pk = int(self.scope['url_route']['kwargs']['group_pk'])
    # ↑ group_pk from the URL /ws/groups/<group_pk>/chat/
```

---

## AllowedHostsOriginValidator: protection against Cross-Site WebSocket Hijacking

Django has a CSRF token for HTTP forms, but not for WebSocket: the handshake is an ordinary `GET` with `Upgrade: websocket`, and the browser adds the site's cookies to it by itself, including `sessionid`. The Same-Origin Policy and CORS do not restrict WebSocket, so a page on any site can run `new WebSocket("wss://your-site/ws/...")` on behalf of the logged-in user. `SameSite=Lax` (the project has `SESSION_COOKIE_SAMESITE = "Lax"`) does not help here: it compares the *site*, not the *origin*, so the cookie is sent from a neighbouring subdomain too.

`AllowedHostsOriginValidator` (package `channels.security.websocket`) reads the `Origin` header of the handshake and compares its hostname with `settings.ALLOWED_HOSTS`. If the hostname does not match or there is no `Origin`, the connection is rejected by `WebsocketDenier` (the browser sees **403**), and neither `AuthMiddlewareStack` nor the consumer is called.

```mermaid
flowchart TD
    H["WS handshake<br>with an Origin header"] --> Q{"Origin present?"}
    Q -->|no| R1["403<br>WebsocketDenier"]
    Q -->|yes| Q2{"hostname ∈<br>ALLOWED_HOSTS?"}
    Q2 -->|no| R1
    Q2 -->|yes| AUTH["AuthMiddlewareStack<br>scope['user']"]
    AUTH --> CONS["GroupChatConsumer.connect()<br>membership check"]

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
    class H step
    class Q,Q2 decision
    class R1 error
    class AUTH step
    class CONS success
```

The validator has no list of its own: it uses `ALLOWED_HOSTS`. In `notes_project/settings.py` the list comes from the `DJANGO_ALLOWED_HOSTS` variable (comma-separated, `localhost,127.0.0.1,[::1]` by default). The value `'*'` turns the protection off, and `.example.com` allows every subdomain. The configuration is checked by `WebSocketOriginTest` in `notes_app/tests/test_consumers.py`.

**Documentation:** [Channels: Security](https://channels.readthedocs.io/en/stable/topics/security.html) · [Channels: Authentication](https://channels.readthedocs.io/en/stable/topics/authentication.html) · [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts) · [Django: Host header validation](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting)

---

## routing.py — WebSocket URL patterns

```python
# notes_project/routing.py
from django.urls import re_path
from notes_app import consumers

websocket_urlpatterns = [
    re_path(
        r'^ws/groups/(?P<group_pk>\d+)/chat/$',
        consumers.GroupChatConsumer.as_asgi(),
    ),
]

# URL: ws://host/ws/groups/7/chat/
# group_pk=7 → scope['url_route']['kwargs']['group_pk']
```

### re_path vs path for WebSocket

```python
# path() — simpler:
from django.urls import path
websocket_urlpatterns = [
    path('ws/groups/<int:group_pk>/chat/', consumers.GroupChatConsumer.as_asgi()),
]

# re_path() — regex, more control:
from django.urls import re_path
websocket_urlpatterns = [
    re_path(r'^ws/groups/(?P<group_pk>\d+)/chat/$', consumers.GroupChatConsumer.as_asgi()),
]

# Both options work.
# re_path is the traditional choice for WebSocket (more examples in the documentation)
```

### Consumer.as_asgi()

```python
consumers.GroupChatConsumer.as_asgi()
# Equivalent of View.as_view() in HTTP — turns the Consumer class into an ASGI callable
# Each WebSocket connection → a separate Consumer instance
```

---

## nginx: WebSocket proxy

When running behind nginx, WebSocket needs special headers.

```nginx
# nginx.conf — WebSocket location
location /ws/ {
    proxy_pass http://web:8001;
    proxy_http_version 1.1;          # ← HTTP/1.1 is required for the WS Upgrade
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_read_timeout 300s;         # ← 5 minutes for idle WS connections
}
```

**Why `proxy_http_version 1.1`:**
The WebSocket Upgrade only works over HTTP/1.1. By default, nginx uses HTTP/1.0 for upstream requests. Without this line the WS Upgrade will not happen → the browser gets HTTP 400.

**Why `proxy_read_timeout 300s`:**
By default, nginx closes the upstream connection after 60 sec without a response.
A WebSocket can stay open for hours without traffic → increase the timeout to 5+ minutes.

---

## Common mistakes in the ASGI stack

| Error | Cause | Fix |
|---------|---------|-------------|
| `AppRegistryNotReady` | Import from notes_app BEFORE `get_asgi_application()` | Move the imports after the call |
| WS 400 through nginx | Missing Upgrade headers | `proxy_http_version 1.1` + Upgrade headers |
| Consumer not found | `routing.py` is not wired into `asgi.py` | Include `websocket_urlpatterns` |
| `scope['user']` is AnonymousUser | `AuthMiddlewareStack` is missing or the session has expired | Check `is_authenticated` in `connect()` |
| WS 403 with working HTTP after a deployment | `AllowedHostsOriginValidator` did not find the domain in `ALLOWED_HOSTS` | Add the domain to `DJANGO_ALLOWED_HOSTS` |
| `"websocket"` without `AllowedHostsOriginValidator` | A foreign page opens the chat on behalf of the user (CSWSH) | Outer layer `AllowedHostsOriginValidator(AuthMiddlewareStack(...))` |
| `ALLOWED_HOSTS = ['*']` | The validator lets any `Origin` through | An explicit list in `DJANGO_ALLOWED_HOSTS` |

---

## Next

Next chapter: **[7B. Channel Layers and Daphne](7b_channels_settings.md)** — Daphne in `INSTALLED_APPS`, `InMemoryChannelLayer` vs `RedisChannelLayer`, `socket_timeout=None`.
