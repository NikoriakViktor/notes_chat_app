---
title: "Django asgi.py для WebSocket: ProtocolTypeRouter і вхід"
description: "Як налаштувати asgi.py для чату на Django: ProtocolTypeRouter, AuthMiddlewareStack, перевірка Origin, routing.py, Nginx і типові помилки."
---

# Django asgi.py для WebSocket: ProtocolTypeRouter і вхід

**Коротко.** У `asgi.py` клас `ProtocolTypeRouter` розділяє HTTP і WebSocket. `AuthMiddlewareStack` за cookie сесії додає користувача в `scope["user"]`, а `AllowedHostsOriginValidator` відхиляє з'єднання з чужих сайтів.

Що вже є: протокол WebSocket. Що додає ця сторінка: **ASGI-стек** — як `asgi.py` розводить HTTP і WebSocket і як `AuthMiddlewareStack` дає consumer-у `scope["user"]`.

---

## WSGI vs ASGI

| | WSGI | ASGI |
|--|------|------|
| **Стандарт** | PEP 3333 (2010) | ASGI specification (asgi.readthedocs.io, не PEP) |
| **Протоколи** | Тільки HTTP | HTTP + WebSocket + інші |
| **Модель** | Синхронна (один запит = один потік) | Асинхронна (coroutines) |
| **Сервери** | Gunicorn, uWSGI | Uvicorn, Daphne, Hypercorn |
| **Django** | Стандартний runserver | Потребує ASGI application + channels |
| **WebSocket** | ❌ Не підтримується | ✅ Нативно |

---

## Архітектура ASGI стеку notes_chat_app

```
Браузер (HTTP)          Браузер (WebSocket)
      │                        │
      ▼                        ▼
   nginx :80  (reverse proxy — передає далі)
      │                        │
      ▼                        ▼
   Uvicorn ASGI :8001  (один процес — обидва протоколи)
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
              ├──► PostgreSQL (через database_sync_to_async)
              └──► InMemoryChannelLayer / RedisChannelLayer (pub/sub)
```

| Компонент | Роль | Аналог в HTTP Django |
|-----------|------|---------------------|
| `ProtocolTypeRouter` | Розрізняє HTTP і WS за protocol type | `ROOT_URLCONF` |
| `AllowedHostsOriginValidator` | Відхиляє WS-handshake з чужого `Origin` | `CsrfViewMiddleware` (перевірка походження запиту) |
| `AuthMiddlewareStack` | Читає session cookie → `scope['user']` | `@login_required` decorator |
| `WebSocket URLRouter` | Маршрутизує WS URL до Consumer | `urls.py` |
| `GroupChatConsumer` | Обробляє WS-з'єднання весь час | `view` (але живе довше) |
| `InMemoryChannelLayer` | Pub/sub broadcast між consumers | _(немає прямого аналога)_ |

---

## asgi.py — точка входу

```python
# notes_project/asgi.py
import os
from django.core.asgi import get_asgi_application
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'notes_project.settings')

# CRITICAL: get_asgi_application() ПЕРЕД будь-яким імпортом з notes_app
# Django app registry (AppConfig.ready()) має бути ініціалізований
# ПЕРЕД тим як importувати моделі або consumers.
# Якщо поміняти порядок → AppRegistryNotReady exception.
django_asgi_app = get_asgi_application()

# Тільки після get_asgi_application() — безпечно імпортувати з notes_app
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator
from notes_project.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    # HTTP → звичайний Django (views.py, templates);
    # ASGIStaticFilesHandler віддає /static/ прямо з Django (зручно для розробки;
    # у Docker-стеку /static/ віддає nginx)
    "http": ASGIStaticFilesHandler(django_asgi_app),

    # WebSocket → перевірка Origin → Auth middleware → URL router → Consumer
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(websocket_urlpatterns)
        )
    ),
})
```

Порядок обгорток важливий: `AllowedHostsOriginValidator` — **зовнішній** шар. Чужий handshake відхиляється ще до того, як `AuthMiddlewareStack` піде в БД за сесією. Навіщо він — у розділі [AllowedHostsOriginValidator](#allowedhostsoriginvalidator-захист-від-cross-site-websocket-hijacking) нижче.

### Критичний порядок імпортів

```python
# ❌ НЕПРАВИЛЬНО — AppRegistryNotReady:
from notes_project.routing import websocket_urlpatterns   # ← ДО get_asgi_application()
django_asgi_app = get_asgi_application()

# ✅ ПРАВИЛЬНО:
django_asgi_app = get_asgi_application()                  # ← СПОЧАТКУ
from notes_project.routing import websocket_urlpatterns   # ← ПОТІМ
```

**Чому так важливо:**

```
Django app registry ініціалізується при виклику get_asgi_application().
До цього моменту:
  - models не завантажені
  - AppConfig.ready() не виконаний
  - будь-який імпорт з notes_app.consumers → AppRegistryNotReady

Типова помилка:
  from notes_project.routing import websocket_urlpatterns
  # routing.py: from notes_app import consumers
  # consumers.py: from notes_app.models import ChatMessage
  # → AppRegistryNotReady!
```

---

## AuthMiddlewareStack — scope["user"] з сесії

```
WebSocket handshake request:
  GET /ws/groups/7/chat/
  Cookie: sessionid=abc123xyz

AuthMiddlewareStack:
  1. Читає sessionid cookie з заголовків handshake
  2. Знаходить сесію в Django session backend (БД)
  3. Завантажує User з сесії
  4. Кладе у scope['user']

Consumer:
  self.user = self.scope['user']
  # → User object (або AnonymousUser якщо не залогінений)
```

### Що таке scope

У ASGI `scope` — це словник з метаданими з'єднання. Аналог `request` у HTTP views, але для WebSocket:

```python
# scope при WebSocket з'єднанні:
{
    'type': 'websocket',
    'path': '/ws/groups/7/chat/',
    'url_route': {
        'kwargs': {'group_pk': '7'}   # ← з URL pattern
    },
    'user': <User: dmytro>,           # ← AuthMiddlewareStack завантажив
    'headers': [...],                 # ← заголовки handshake request
    'session': <Session>,             # ← Django session
}
```

### Як Consumer використовує scope

```python
async def connect(self):
    self.user = self.scope['user']
    # ↑ User вже завантажений AuthMiddlewareStack

    self.group_pk = int(self.scope['url_route']['kwargs']['group_pk'])
    # ↑ group_pk з URL /ws/groups/<group_pk>/chat/
```

---

## AllowedHostsOriginValidator: захист від Cross-Site WebSocket Hijacking

Для HTTP-форм Django має CSRF-токен, а для WebSocket — ні: handshake — це звичайний `GET` з `Upgrade: websocket`, і браузер сам додає до нього cookie сайту, зокрема `sessionid`. Same-Origin Policy і CORS WebSocket не обмежують, тому сторінка з будь-якого сайту може виконати `new WebSocket("wss://ваш-сайт/ws/...")` від імені залогіненого користувача. `SameSite=Lax` (у проєкті `SESSION_COOKIE_SAMESITE = "Lax"`) тут не допомагає: він порівнює *сайт*, а не *origin*, тож cookie піде і з сусіднього піддомену.

`AllowedHostsOriginValidator` (пакет `channels.security.websocket`) читає заголовок `Origin` з handshake і порівнює його hostname з `settings.ALLOWED_HOSTS`. Якщо hostname не збігається або `Origin` немає, з'єднання відхиляє `WebsocketDenier` (браузер бачить **403**), і ні `AuthMiddlewareStack`, ні consumer не викликаються.

```mermaid
flowchart TD
    H["WS handshake<br>з заголовком Origin"] --> Q{"Origin є?"}
    Q -->|ні| R1["403<br>WebsocketDenier"]
    Q -->|так| Q2{"hostname ∈<br>ALLOWED_HOSTS?"}
    Q2 -->|ні| R1
    Q2 -->|так| AUTH["AuthMiddlewareStack<br>scope['user']"]
    AUTH --> CONS["GroupChatConsumer.connect()<br>перевірка членства"]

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

Validator не має власного списку — він бере `ALLOWED_HOSTS`. У `notes_project/settings.py` список задається змінною `DJANGO_ALLOWED_HOSTS` (через кому, типово `localhost,127.0.0.1,[::1]`). Значення `'*'` вимикає захист, а `.example.com` дозволяє всі піддомени. Конфігурацію перевіряє `WebSocketOriginTest` у `notes_app/tests/test_consumers.py`.

**Документація:** [Channels: Security](https://channels.readthedocs.io/en/stable/topics/security.html) · [Channels: Authentication](https://channels.readthedocs.io/en/stable/topics/authentication.html) · [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts) · [Django: Host header validation](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting)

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

### re_path vs path для WebSocket

```python
# path() — простіший:
from django.urls import path
websocket_urlpatterns = [
    path('ws/groups/<int:group_pk>/chat/', consumers.GroupChatConsumer.as_asgi()),
]

# re_path() — regex, більше контролю:
from django.urls import re_path
websocket_urlpatterns = [
    re_path(r'^ws/groups/(?P<group_pk>\d+)/chat/$', consumers.GroupChatConsumer.as_asgi()),
]

# Обидва варіанти працюють.
# re_path — традиційний вибір для WebSocket (більше прикладів у документації)
```

### Consumer.as_asgi()

```python
consumers.GroupChatConsumer.as_asgi()
# Аналог View.as_view() у HTTP — перетворює клас Consumer у ASGI callable
# Кожне WebSocket з'єднання → окремий екземпляр Consumer
```

---

## nginx: WebSocket проксі

При роботі за nginx потрібні спеціальні заголовки для WebSocket.

```nginx
# nginx.conf — WebSocket location
location /ws/ {
    proxy_pass http://web:8001;
    proxy_http_version 1.1;          # ← HTTP/1.1 потрібен для WS Upgrade
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_read_timeout 300s;         # ← 5 хвилин для idle WS з'єднань
}
```

**Чому `proxy_http_version 1.1`:**
WebSocket Upgrade працює тільки через HTTP/1.1. nginx за замовчуванням використовує HTTP/1.0 для upstream-запитів. Без цього рядка WS Upgrade не відбудеться → браузер отримає HTTP 400.

**Чому `proxy_read_timeout 300s`:**
nginx за замовчуванням закриває upstream з'єднання після 60 сек без відповіді.
WebSocket може бути відкритим годинами без трафіку → збільш timeout до 5+ хвилин.

---

## Типові помилки ASGI стеку

| Помилка | Причина | Виправлення |
|---------|---------|-------------|
| `AppRegistryNotReady` | Імпорт з notes_app ДО `get_asgi_application()` | Перенести імпорти після виклику |
| WS 400 через nginx | Відсутні Upgrade заголовки | `proxy_http_version 1.1` + Upgrade headers |
| Consumer не знаходиться | Відсутній `routing.py` у `asgi.py` | Підключити `websocket_urlpatterns` |
| `scope['user']` — AnonymousUser | `AuthMiddlewareStack` відсутній або сесія прострочена | Перевірити `is_authenticated` у `connect()` |
| WS 403 при робочому HTTP після деплою | `AllowedHostsOriginValidator` не знайшов домен в `ALLOWED_HOSTS` | Додати домен у `DJANGO_ALLOWED_HOSTS` |
| `"websocket"` без `AllowedHostsOriginValidator` | Чужа сторінка відкриває чат від імені користувача (CSWSH) | Зовнішній шар `AllowedHostsOriginValidator(AuthMiddlewareStack(...))` |
| `ALLOWED_HOSTS = ['*']` | Validator пропускає будь-який `Origin` | Явний список у `DJANGO_ALLOWED_HOSTS` |

---

## Далі

Наступна глава: **[7B. Channel Layers і Daphne](7b_channels_settings.md)** — Daphne у `INSTALLED_APPS`, `InMemoryChannelLayer` vs `RedisChannelLayer`, `socket_timeout=None`.
