---
title: "Django Channels consumer example: a group chat explained"
description: "A consumer is a class that serves one WebSocket connection: connect checks access, receive saves a message, group_send sends it to the whole group."
---

# Django Channels consumer example: a group chat explained

**In short.** A consumer is a class that serves one WebSocket connection: `connect` checks access, `receive` saves a message, `group_send` sends it to the whole group. Database queries are wrapped in `database_sync_to_async`.

What you already have: the ASGI stack and the channel layer. What this page adds: **`GroupChatConsumer`**, the code that receives, stores and broadcasts the group's messages.

A Consumer is the equivalent of a view, but:

- It lives for the whole duration of the connection (not a single request)
- It runs as an async coroutine
- It handles events: connect, receive, disconnect, channel layer events

---

## Consumer lifecycle

!!! tip "Interactive diagram"
    [Group chat over WebSocket: connect, message, rejection, reconnect](../../interactive/websocket_chat_flow.html){ target=_blank } (in Ukrainian)

```
The browser opens the chat tab:
  ┌─────────────────────────────────────────────────┐
  │ 1. connect()                                     │
  │    ├── is_authenticated? no → reject(4001)       │
  │    ├── check_access() → reject(4003 / 4004)      │
  │    ├── group_add() → subscribes to the channel   │
  │    ├── accept() → confirms the WS connection     │
  │    └── send() history × N messages               │
  │                                                   │
  │ 2. receive() ← the browser sent a message        │
  │    ├── validates content                          │
  │    ├── check_access() again → close(4003/4004)  │
  │    ├── save_message() → PostgreSQL               │
  │    └── group_send() → broadcast to everyone      │
  │                 │                                 │
  │ 3. chat_message() ← the channel layer delivered  │
  │    └── send() → sends to the browser             │
  │                                                   │
  │    (2 and 3 repeat N times)                      │
  │                                                   │
  │ 3a. member_removed() / group_deleted()           │
  │    └── access revoked → close(4003 / 4004)       │
  │                                                   │
  │ 4. disconnect()                                   │
  │    └── group_discard() → unsubscribes            │
  └─────────────────────────────────────────────────┘
```

### The difference between receive() and chat_message()

```
receive()      — the browser of THIS connection sent a message
chat_message() — the channel layer delivered a broadcast from any participant

When Olena sends "Hi":
  Olena's consumer:  receive() → group_send("chat_group_7", {...})
  Olena's consumer:  chat_message() ← channel layer → send() → Olena's browser
  Taras's consumer:  chat_message() ← channel layer → send() → Taras's browser
  Dmytro's consumer: chat_message() ← channel layer → send() → Dmytro's browser
```

---

## GroupChatConsumer: the full code

```python
# notes_app/consumers.py
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import Group

from .models import ChatMessage


class GroupChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for the group chat.

    URL: /ws/groups/<group_pk>/chat/

    Client → Server:
        {"content": "Message text"}

    Server → Client (history):
        {"type": "history", "message_id": 1, "author": "...", "content": "...", "timestamp": "..."}

    Server → Client (live):
        {"type": "message", "message_id": 2, "author": "...", "content": "...", "timestamp": "..."}
    """

    async def connect(self):
        self.user = self.scope['user']

        # 1. Authentication: not logged in → code 4001
        if not self.user.is_authenticated:
            await self.reject(4001)
            return

        # 2. group_pk from the URL kwargs (the \d+ regex in routing.py guarantees digits)
        self.group_pk = int(self.scope['url_route']['kwargs']['group_pk'])

        # 3. The group exists and the user is a member (ORM in a worker thread)
        access = await self.check_access(self.group_pk, self.user)
        if access != 'ok':
            await self.reject(4004 if access == 'not_found' else 4003)
            return

        # 4. Channel group name
        self.room_group_name = f"chat_group_{self.group_pk}"

        # 5. Subscribe to the channel group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name,
        )

        # 6. Accept the connection
        await self.accept()

        # 7. Send the history (the last 50 messages)
        history = await self.load_history(self.group_pk)
        for msg in history:
            await self.send(text_data=json.dumps({
                'type': 'history',
                'message_id': msg['id'],
                'author': msg['author__username'],
                'content': msg['content'],
                'timestamp': msg['timestamp'].isoformat(),
            }))

    async def reject(self, code):
        # accept() first, then close(code): the browser receives our code.
        # Not subscribed to the group, no history sent: nothing leaks.
        await self.accept()
        await self.close(code=code)

    async def disconnect(self, close_code):
        # hasattr check: in case connect() finished before group_add
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name,
            )

    async def receive(self, text_data):
        # A connection rejected in connect() accepts no messages
        if not hasattr(self, 'room_group_name'):
            return

        try:
            data = json.loads(text_data)
            content = data.get('content', '').strip()
        except (json.JSONDecodeError, AttributeError):
            return

        # Basic validation: an empty or too long message is silently ignored
        if not content or len(content) > 2000:
            return

        # Re-check the membership: connect() checks access only once,
        # but the connection can live for hours. If the user has already been removed
        # from the group (or the group was deleted), do not save the message and close the socket.
        access = await self.check_access(self.group_pk, self.user)
        if access != 'ok':
            await self.close(code=4004 if access == 'not_found' else 4003)
            return

        msg = await self.save_message(self.group_pk, self.user, content)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message_id': msg.id,
                'author': self.user.username,
                'content': content,
                'timestamp': msg.timestamp.isoformat(),
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message_id': event['message_id'],
            'author': event['author'],
            'content': event['content'],
            'timestamp': event['timestamp'],
        }))

    async def member_removed(self, event):
        # Event from services.remove_user_from_group() (type='member.removed').
        # Every consumer of the group receives it; only the removed user is closed.
        if event['user_id'] == self.user.pk:
            await self.close(code=4003)

    async def group_deleted(self, event):
        # Event from services.delete_group() (type='group.deleted'): close every connection of the group.
        await self.close(code=4004)

    # ─── ORM helpers ─────────────────────────────────────────────────

    @database_sync_to_async
    def check_access(self, group_pk, user):
        group = Group.objects.filter(pk=group_pk).first()
        if group is None:
            return 'not_found'
        if not group.user_set.filter(pk=user.pk).exists():
            return 'not_member'
        return 'ok'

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

    @database_sync_to_async
    def save_message(self, group_pk, user, content):
        return ChatMessage.objects.create(
            group_id=group_pk,
            author=user,
            content=content,
        )
```

Compared with an "ideal" consumer, the decisions here are deliberately simple:

- a refusal in `connect()` is `reject(code)`: `accept()` first, then `close(code=...)`. This way the browser gets `onclose` with code `4001` (not logged in), `4003` (not a member) or `4004` (no such group). The consumer is not subscribed to the channel group yet and has sent no history;
- an empty or too long (> 2000 characters) message is just ignored; no error is sent to the client. The client-side limit is `maxlength="2000"` on the `<input>`;
- every frame carries `message_id` (the `ChatMessage` record id), which the JS client stores in `data-message-id`;
- when access is revoked **after** `accept()`, the consumer closes with a custom code: `4003` means the user is no longer a group member, `4004` means the group was deleted (see [Access revoked during a connection](#access-revoked-during-a-connection)).

The full docstrings with explanations are in the file `notes_app/consumers.py` itself.

---

## database_sync_to_async: why the ORM needs a wrapper

The Django ORM is synchronous. Running sync code directly in an async context blocks the event loop and raises `SynchronousOnlyOperation`.

### How it works

```python
# ❌ WRONG — SynchronousOnlyOperation:
async def connect(self):
    group = Group.objects.get(pk=self.group_pk)
    # ↑ sync ORM in an async context → blocks the event loop → exception

# ✅ CORRECT — @database_sync_to_async:
@database_sync_to_async
def check_access(self, group_pk, user):
    # A regular sync def
    # @database_sync_to_async runs it in the Django thread pool
    # The event loop is free while the thread executes the SQL
    group = Group.objects.filter(pk=group_pk).first()
    if group is None:
        return 'not_found'
    if not group.user_set.filter(pk=user.pk).exists():
        return 'not_member'
    return 'ok'

async def connect(self):
    access = await self.check_access(self.group_pk, self.user)
    # await = "run it in the thread pool and wait for the result without blocking the event loop"
```

### How it works under the hood

```
Event loop (one thread):
  coroutine connect() is running...
  
  → encounters: await self.check_access(...)
  → @database_sync_to_async: submit to the thread pool executor
  → Event loop: keeps serving OTHER connections
  
Thread pool (a separate thread):
  → executes the sync Django ORM query (SELECT ... FROM ...)
  → returns the result
  
Event loop:
  → receives the result from the thread pool
  → resumes the coroutine connect() from the next line
```

### Critical: return a list, not a QuerySet

```python
# ❌ WRONG — the QuerySet is lazy and gets iterated in the async context:
@database_sync_to_async
def load_history(self, group_pk):
    return ChatMessage.objects.filter(group_id=group_pk).values(...)
    # The QuerySet has not executed the SQL! The SQL runs on iteration.
    # Iteration happens in the async context → SynchronousOnlyOperation

# ✅ CORRECT — list() forces the SQL in the worker thread:
@database_sync_to_async
def load_history(self, group_pk):
    qs = (
        ChatMessage.objects
        .filter(group_id=group_pk)
        .select_related('author')
        .order_by('-timestamp')[:50]
    )
    messages = list(qs.values('id', 'author__username', 'content', 'timestamp'))
    # list() executes the SQL HERE, in the worker thread
    messages.reverse()  # chronological order
    return messages      # a Python list — safe to return
```

### database_sync_to_async as an inline wrapper

```python
# Option 1: decorator (most common)
@database_sync_to_async
def save_message(self, group_pk, user, content):
    return ChatMessage.objects.create(group_id=group_pk, author=user, content=content)

# Option 2: inline wrapper (for one-off operations)
async def receive(self, text_data):
    msg = await database_sync_to_async(ChatMessage.objects.create)(
        group_id=self.group_pk,
        author=self.user,
        content=content,
    )
```

| Wrapper | When to use | In this project |
|---------|---------------------|-----------------|
| `database_sync_to_async` | Django ORM (optimized for Django DB connections) | `check_access`, `load_history`, `save_message` |
| `sync_to_async` | Any sync code without the DB | _(in async_services.py for `create_note`)_ |

---

## Broadcast: channel_layer.group_send

### How the channel layer delivers a message to all participants

```
The channel layer is the message bus for Django Channels.
Each Consumer subscribes to a "group" (a named channel).
group_send() → delivers to ALL subscribers of the group.

Channel layer state for the chat of group 7:
  Group "chat_group_7":
    ├── Dmytro's consumer (channel_name: "specific.abc123")
    ├── Olena's consumer  (channel_name: "specific.def456")
    └── Taras's consumer  (channel_name: "specific.ghi789")
```

### The group_send flow

```
Dmytro sends "Hi":

1. Dmytro's consumer: receive("Hi")
2. Dmytro's consumer: group_send("chat_group_7", {
       'type': 'chat_message',
       'message_id': 42,
       'author': 'Dmytro',
       'content': 'Hi',
       'timestamp': '2025-01-01T12:00:00',
   })

3. The channel layer finds the group "chat_group_7"
   → Dmytro's consumer: chat_message(event) → send() → Dmytro's browser
   → Olena's consumer:  chat_message(event) → send() → Olena's browser
   → Taras's consumer:  chat_message(event) → send() → Taras's browser

Result: "Hi" appears simultaneously in all three browsers.
```

### type → method mapping

```python
# 'type' in group_send → the method name in the Consumer
# Dot → underscore:

group_send(room, {'type': 'chat_message', ...})     → Consumer.chat_message(event)
group_send(room, {'type': 'chat.message', ...})     → Consumer.chat_message(event)
group_send(room, {'type': 'user.joined', ...})      → Consumer.user_joined(event)
group_send(room, {'type': 'typing.indicator', ...}) → Consumer.typing_indicator(event)
```

**An important detail:** `type: 'chat_message'` in `group_send()` → Django Channels
automatically looks for the `chat_message()` method on the Consumer. A dot in the type → an underscore.

### InMemoryChannelLayer: pub/sub in memory

```
Channel layer state when 3 users have opened the chat of group 7:

  Dmytro's channel_name: "specific.abc123"
  Olena's channel_name:  "specific.def456"
  Taras's channel_name:  "specific.ghi789"

  group "chat_group_7" → subscribers: ["specific.abc123", "specific.def456", "specific.ghi789"]

Olena sends "Hi":
  Olena's consumer: group_send("chat_group_7", {type: "chat_message", content: "Hi"})
                    │
                    ├── the channel layer finds all subscribers of chat_group_7
                    │
                    ├── delivers the event to Dmytro's consumer → chat_message() → send("Hi")
                    ├── delivers the event to Olena's consumer  → chat_message() → send("Hi")
                    └── delivers the event to Taras's consumer  → chat_message() → send("Hi")

Result: "Hi" appears simultaneously in all three browsers.
```

`InMemoryChannelLayer` is in-process, for a single server. For production
with several servers, `channels-redis` is used (a channel layer over Redis).
In this project `settings.py` picks `RedisChannelLayer` when `REDIS_URL` is set
(that is how the Docker stack runs), and `InMemoryChannelLayer` only locally without Redis.
The pub/sub logic is the same for both.

---

## What to check in connect()

The full list of checks for a secure Consumer (as they are implemented in `notes_app/consumers.py`):

| Check | Code | Reaction in the project |
|-----------|-----|-----------|
| Authentication | `if not self.user.is_authenticated` | `reject(4001)` |
| Group membership | `check_access(group_pk, user)` → `'not_member'` | `reject(4003)` |
| Valid group_pk | the `(?P<group_pk>\d+)` regex in `routing.py` | a non-numeric URL matches no route |
| Group exists | `check_access(group_pk, user)` → `'not_found'` | `reject(4004)` |
| JSON validity | `except (json.JSONDecodeError, AttributeError)` in `receive()` | _(ignore)_ |
| Empty content | `if not content` | _(ignore)_ |
| Content length | `len(content) > 2000` | _(ignore)_ |
| Membership **at the time of the message** | `check_access()` again in `receive()` | `close(code=4003)` / `close(code=4004)`, the message is not saved |
| Removal from the group | the `member_removed()` handler | `close(code=4003)` only for the removed user |
| Group deletion | the `group_deleted()` handler | `close(code=4004)` for everyone |

Why `reject()` calls `accept()` first: Channels turns `close()` before `accept()` into a refused handshake (HTTP 403), and the browser sees only `onclose` with code `1006`, the same as a network drop. After `accept()` the browser receives a close frame with our code:

| Code | Reason | Where it closes |
|---|---|---|
| `4001` | not logged in (for example, the session expired) | `connect()` |
| `4003` | not a group member / removed | `connect()`, `receive()`, `member_removed()` |
| `4004` | the group does not exist / was deleted | `connect()`, `receive()`, `group_deleted()` |

!!! note "How the JS client reacts to the codes"
    `notes_app/static/notes_app/js/group_chat.js` does not reconnect on `4001`/`4003`/`4004`: it shows the reason in the status bar and in the chat feed. On `1006` (network drop, server restart) it reconnects with exponential backoff. See [7B. WebSocket JS client](7b_websocket_client.md).

### disconnect() cleanup

```python
async def disconnect(self, close_code):
    # The hasattr check is MANDATORY:
    # If connect() finished before group_add (for example, authentication was refused),
    # room_group_name may not exist → AttributeError
    if hasattr(self, 'room_group_name'):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name,
        )
```

---

## Access revoked during a connection

!!! tip "Interactive diagram"
    [From an HTTP action to a chat event: removing a member, deleting a group, Redis failure](../../interactive/group_events_flow.html){ target=_blank } (in Ukrainian)

An HTTP view checks permissions on every request, but a WebSocket connection lives for hours. So `connect()` is only the first of three checks:

1. **`receive()`** calls `check_access()` again before every save; no membership → `close(code=4003)`, no group → `close(code=4004)`, no `ChatMessage` is created. This holds even when the event from item 2 did not arrive (for example, Redis is unavailable).
2. **An event from the service** closes the socket right away, so a removed user who writes nothing does not keep *reading* the chat. After the commit, `services.remove_user_from_group()` and `services.delete_group()` send the `member.removed` and `group.deleted` events to the `chat_group_<pk>` channel group; Channels calls the `member_removed()` method (closes only the removed user's connection, `4003`) and `group_deleted()` (closes all of them, `4004`).

```python
# notes_app/services.py
def _notify_group_chat(group_pk, event):
    from asgiref.sync import async_to_sync
    from channels.layers import get_channel_layer

    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    try:
        async_to_sync(channel_layer.group_send)(f'chat_group_{group_pk}', event)
    except Exception:
        logger.exception('Не вдалося надіслати подію %s у чат групи %s', event.get('type'), group_pk)


def remove_user_from_group(group, user):
    with transaction.atomic():
        group.user_set.remove(user)
        # ... ownership transfer (GroupOwnership) if the owner left ...
        group_pk, user_pk = group.pk, user.pk
        transaction.on_commit(
            lambda: _notify_group_chat(group_pk, {'type': 'member.removed', 'user_id': user_pk})
        )
```

* `transaction.on_commit()`: the event is sent only after the commit, so the consumer sees the saved state, and nothing is closed on a rollback;
* `group_pk`, `user_pk` are saved before `on_commit`: after `group.delete()`, `group.pk` is already `None`;
* `async_to_sync`: the services are synchronous, while `group_send` is a coroutine;
* `try/except`: a Redis error does not break the HTTP request, and the check in `receive()` still prevents writing.

```mermaid
sequenceDiagram
    participant S as services.remove_user_from_group
    participant DB as PostgreSQL
    participant L as Channel layer
    participant CM as Mark's consumer
    participant CO as Olena's consumer
    S->>DB: user_set.remove(Mark)
    DB-->>S: COMMIT
    S->>L: on_commit → group_send("chat_group_7",<br>member.removed, user_id=Mark)
    par to all subscribers
        L->>CM: member_removed(event)
        L->>CO: member_removed(event)
    end
    CM-->>CM: user_id matches → close(4003)
    CO-->>CO: different user_id → nothing
```

`check_access()` is wrapped in `@database_sync_to_async` and returns a string (`'ok'` / `'not_member'` / `'not_found'`), not a QuerySet. Both lines are checked by `GroupChatAccessRevokedTest` (`TransactionTestCase`, because `on_commit()` does not fire in a `TestCase`).

**Documentation:** [Channels: Consumers](https://channels.readthedocs.io/en/stable/topics/consumers.html) · [Channels: Channel Layers](https://channels.readthedocs.io/en/stable/topics/channel_layers.html) · [Channels: Testing](https://channels.readthedocs.io/en/stable/topics/testing.html) · [Django: `transaction.on_commit()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)

---

## The full flow: from pressing Enter to the message appearing for everyone

```mermaid
sequenceDiagram
    participant Dmytro_JS as Dmytro's browser (JS)
    participant Dmytro_WS as Dmytro's consumer
    participant ChannelLayer as Channel layer
    participant Olena_WS as Olena's consumer
    participant Olena_JS as Olena's browser (JS)
    participant DB as PostgreSQL

    Dmytro_JS->>Dmytro_WS: ws.send({content: "Hi!"})
    Dmytro_WS->>DB: check_access(): still allowed?
    DB-->>Dmytro_WS: 'ok'
    Dmytro_WS->>DB: save_message() via database_sync_to_async
    DB-->>Dmytro_WS: ChatMessage(id=42, timestamp=...)
    Dmytro_WS->>ChannelLayer: group_send("chat_group_7", {type:"chat_message", ...})
    par channel layer broadcast
        ChannelLayer->>Dmytro_WS: chat_message(event)
        ChannelLayer->>Olena_WS: chat_message(event)
    end
    Dmytro_WS->>Dmytro_JS: ws.onmessage({type:"message", author:"Dmytro", ...})
    Olena_WS->>Olena_JS: ws.onmessage({type:"message", author:"Dmytro", ...})
    Note over Dmytro_JS,Olena_JS: "Hi!" appears simultaneously in both browsers
```

This whole path happens **without a single HTTP request**. Only WebSocket frames.

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| Permissions checked only in `connect()` | A removed member keeps reading and writing the chat | `check_access()` in `receive()` + the `member_removed()` / `group_deleted()` handlers |
| `close()` before `accept()` in `connect()` | The browser sees only `1006`, the client cannot tell a refusal from a network drop | `reject(code)`: `accept()`, then `close(code=4001/4003/4004)` |
| `group_send` directly in the service, before the commit | The consumer closes on a state that can still roll back | `transaction.on_commit(lambda: _notify_group_chat(...))` |
| ORM directly in `async def receive()` | `SynchronousOnlyOperation` | `@database_sync_to_async`, return a `bool` / `list` |
| `TestCase` for tests with `on_commit()` | The event is not sent, the test fails for the wrong reason | `TransactionTestCase` |

---

## Next

Next chapter: **[7B. WebSocket JS client](7b_websocket_client.md)** — the vanilla JS WebSocket API, the full client, XSS protection, escapeHtml.
