---
title: "Чат на Django Channels: consumer, Redis, WebSocket і тести"
description: "Чат групи працює через GroupChatConsumer: він перевіряє доступ під час підключення, зберігає повідомлення в базі й розсилає його групі через Redis."
---

# Чат на Django Channels: consumer, Redis, WebSocket і тести

**Коротко.** Чат групи працює через `GroupChatConsumer`: він перевіряє доступ під час підключення, зберігає повідомлення в базі й розсилає його групі через Redis. Тут розібрано весь шлях повідомлення та тести для нього.

Що вже є: загальні потоки запитів. Що додає ця сторінка: **чат детально** — файли, `GroupChatConsumer`, channel layer і клієнт.

WebSocket-чат є основним async-компонентом проєкту.

---

## Файли

| Файл | Роль |
|------|------|
| `notes_project/asgi.py` | `ProtocolTypeRouter` — розподіл HTTP vs WebSocket |
| `notes_project/routing.py` | WebSocket URL patterns |
| `notes_app/consumers.py` | `GroupChatConsumer(AsyncWebsocketConsumer)` |
| `notes_app/static/notes_app/js/group_chat.js` | JS-клієнт (WebSocket API) |
| `notes_app/templates/notes_app/group_chat.html` | Шаблон сторінки чату |

---

## ASGI routing

```text
Browser WebSocket: ws://host/ws/groups/42/chat/
       │
       ▼
Nginx (proxy_http_version 1.1 + Upgrade/Connection headers)
       │
       ▼
Uvicorn (ASGI server)
       │
       ▼
ProtocolTypeRouter
  "websocket" → AuthMiddlewareStack
                  ↓
               URLRouter
                  ↓
               /ws/groups/<pk>/chat/ → GroupChatConsumer
```

`AuthMiddlewareStack` читає session cookie з WS handshake і наповнює `scope["user"]`.

---

## GroupChatConsumer — lifecycle

### connect()

1. Перевіряє `scope["user"].is_authenticated` → якщо ні, `reject(4001)`.
2. Читає `group_pk` з `scope["url_route"]["kwargs"]`.
3. Перевіряє існування групи і членство через `database_sync_to_async` (`check_access`) → групи немає: `reject(4004)`, не учасник: `reject(4003)`.
   `reject(code)` — це `accept()` і одразу `close(code=...)`: браузер отримує код причини, а не `1006`.
4. Додає канал до room group: `channel_layer.group_add(room_group_name, self.channel_name)`.
5. `accept()` — рукостискання WebSocket.
6. Завантажує останні 50 повідомлень (`load_history`) і відправляє клієнту кадрами з `"type": "history"`.

### receive()

1. Парсить JSON: `{"content": "..."}`.
2. Перевіряє `content` — якщо порожній або довший за 2000 символів, ігнорує.
3. Ще раз перевіряє доступ (`check_access`) → `close(code=4003)` / `close(code=4004)` без збереження.
4. Зберігає `ChatMessage` через `database_sync_to_async`.
5. Публікує подію у channel group: `channel_layer.group_send(room_group_name, {...})`.
6. Кожен consumer у групі отримує подію через `chat_message()` і відправляє JSON клієнту.

### disconnect()

1. Видаляє канал з room group: `channel_layer.group_discard(...)`.

---

## database_sync_to_async

Django ORM є синхронним. У async consumer всі ORM-операції мають виконуватись у worker thread через `database_sync_to_async`:

```python
from channels.db import database_sync_to_async

@database_sync_to_async
def load_history(self, group_pk):
    qs = (
        ChatMessage.objects
        .filter(group_id=group_pk)
        .select_related('author')
        .order_by('-timestamp')[:50]
    )
    messages = list(qs.values('id', 'author__username', 'content', 'timestamp'))
    messages.reverse()
    return messages
```

`list(queryset.values(...))` — обов'язкове. Lazy QuerySet, що повертається в async context, викличе `SynchronousOnlyOperation`.

---

## Channel Layer

### Без REDIS_URL (локально без Docker)

```python
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
    }
}
```

Придатно лише для одного процесу. Повідомлення не передаються між різними uvicorn workers.

### З REDIS_URL (Docker / production)

```python
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [{
                "address": _REDIS_URL,
                "socket_timeout": None,  # критично — без цього TimeoutError при idle
                "socket_connect_timeout": 5,
                "health_check_interval": 30,
            }],
        },
    }
}
```

`socket_timeout=None` — без нього `RedisChannelLayer` закриває з'єднання після idle timeout → `TimeoutError` при наступному повідомленні.

---

## Тестування consumer (TransactionTestCase)

```python
from django.test import TransactionTestCase

class GroupChatConsumerTest(TransactionTestCase):
    def setUp(self):   # SYNC setUp, не asyncSetUp
        ...
```

`TransactionTestCase` (не `TestCase`) потрібен, бо `TestCase` тримає тест в одній незавершеній транзакції без автокоміту, а Channels навколо кожного запиту закриває такі з'єднання: `InterfaceError: connection already closed`. З `TransactionTestCase` дані справді збережено.

---

## XSS захист

JavaScript-клієнт екранує HTML перед вставкою у DOM:

```js
function escapeHtml(text) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
}
```

Вміст повідомлень вставляється через `escapeHtml()`, а не через `innerHTML` напряму.

---

**Далі →** [Background Tasks](background_tasks.md) — другий фоновий механізм застосунку — нагадування.
