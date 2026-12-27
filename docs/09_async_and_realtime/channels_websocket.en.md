---
title: "Django Channels and WebSocket: group chat, Redis, security"
description: "A WebSocket keeps the connection open, so the server can send new messages by itself."
---

# Django Channels and WebSocket: group chat, Redis, security

**In short.** A WebSocket keeps the connection open, so the server can send new messages by itself. In Django a Consumer from the Channels library handles it, and a Redis channel layer passes a message to the whole group, even between processes.

What you already have: the event loop, ASGI, async views and `sync_to_async`. What this page adds: **WebSocket and Django Channels** — a long-lived connection over which the server itself sends his mother's "I've already bought the milk" to everyone in the group. The chat is built step by step in [Step 7](../tutorials/07_async_django/index.md).

> A WebSocket connection lives longer than an HTTP request, so it is handled by a Consumer.

## What you will learn

- what path a message takes from the browser to the whole group;
- why you need a channel layer and when `InMemoryChannelLayer` is enough;
- why a WebSocket has no CSRF protection and what to check instead;
- how to close the chat for someone who has been removed from the group.

## Prerequisites

- Be able to open the repository.
- Understand that all paths in the documentation are relative to the `notes_chat_app` root.

## Flow

!!! tip "Interactive diagram"
    [Group chat over WebSocket: connect, message, rejection, reconnect](../interactive/websocket_chat_flow.html){ target=_blank } (in Ukrainian)

```mermaid
sequenceDiagram
Browser->>ASGI: WebSocket handshake (Origin, Cookie)
ASGI->>ASGI: Origin in ALLOWED_HOSTS? AuthMiddlewareStack
ASGI->>Consumer: connect
Consumer->>ChannelLayer: group_add
Browser->>Consumer: message
Consumer->>ChannelLayer: group_send
ChannelLayer->>Browser: broadcast via consumer
```

## Channel layer

!!! tip "Interactive diagram"
    [Channel layer: one message, two processes — InMemory or Redis](../interactive/channel_layer_flow.html){ target=_blank } (in Ukrainian)

If `REDIS_URL` is set, Redis is used. If not, `InMemoryChannelLayer` is used, which is suitable for a single process only.

## WebSocket security: what changes compared with HTTP

!!! tip "Interactive diagram"
    [From an HTTP action to a chat event: removing a member, deleting a group, Redis failure](../interactive/group_events_flow.html){ target=_blank } (in Ukrainian)

Django's HTTP protection relies on two things that WebSocket does not have:

| HTTP | WebSocket |
|---|---|
| `CsrfViewMiddleware` checks the CSRF token in every POST | the handshake is a `GET`, there is no CSRF token; the Same-Origin Policy and CORS do not restrict it |
| permissions are checked **on every request** (`@login_required`, selectors) | `connect()` checks permissions **once** per connection, which lives for hours |

**Rule 1. Check the handshake `Origin`.** The browser attaches the site's cookies to any WebSocket handshake, whichever page opened it, so without an `Origin` check a foreign page opens the chat on behalf of the user (**Cross-Site WebSocket Hijacking**). `SameSite=Lax` does not help: it compares the site, not the origin. That is why the outer layer in `notes_project/asgi.py` is `AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(websocket_urlpatterns)))`: it lets through only an `Origin` from `ALLOWED_HOSTS` (in `settings.py` it comes from the `DJANGO_ALLOWED_HOSTS` variable, without `'*'`). More in [7B. The ASGI stack](../tutorials/07_async_django/7b_asgi_stack.md#allowedhostsoriginvalidator-protection-against-cross-site-websocket-hijacking).

**Rule 2. Authorization in `connect()` is a snapshot, not a guarantee.** A user can be removed from the group, or the group deleted, while the socket is open. So access is checked by two more mechanisms:

```mermaid
flowchart TD
    subgraph L1["Line 1: a check on every message"]
        direction LR
        R1["receive()<br>valid content"] --> R2{"check_access()"}
        R2 -->|no| R3["close(4003 / 4004)<br>nothing saved"]
        R2 -->|yes| R4["save_message()<br>group_send()"]
    end
    subgraph L2["Line 2: a push event after an access change"]
        direction LR
        S1["remove_user_from_group()<br>delete_group()"] --> S2["transaction.on_commit()"]
        S2 --> S3["group_send<br>member.removed / group.deleted"]
        S3 --> S4["close(4003 / 4004)<br>right away"]
    end
    L1 ~~~ L2

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
    class R1,S1 step
    class R2 decision
    class R3 error
    class R4 success
    class S2,S3 warning
    class S4 success
```

Line 1 guarantees that without membership a message never reaches the database, even if the event was lost; line 2 closes the socket right away, even if the user is silent. The events are sent by `_notify_group_chat()` in `notes_app/services.py` through `transaction.on_commit()` and `async_to_sync(channel_layer.group_send)`; it only logs a channel layer error. The code is in [7B. Consumer](../tutorials/07_async_django/7b_consumer.md#access-revoked-during-a-connection); the tests are `WebSocketOriginTest` and `GroupChatAccessRevokedTest`.

**Documentation:** [Channels: Security](https://channels.readthedocs.io/en/stable/topics/security.html) · [Channels: Authentication](https://channels.readthedocs.io/en/stable/topics/authentication.html) · [Channels: Channel Layers](https://channels.readthedocs.io/en/stable/topics/channel_layers.html) · [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts) · [Django: Performing actions after commit](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)

## Where to find it in the final project

| File | What to look at |
| --- | --- |
| `notes_project/asgi.py` | `AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(...)))` |
| `notes_app/consumers.py` | connect, receive (membership re-check), `member_removed`, `group_deleted`, disconnect |
| `notes_app/services.py` | `_notify_group_chat()`, `remove_user_from_group()`, `delete_group()` |
| `notes_app/tests/test_consumers.py` | `GroupChatAccessRevokedTest`, `WebSocketOriginTest` |
| `notes_app/static/notes_app/js/group_chat.js` | browser WebSocket client |
| `notes_app/models.py` | ChatMessage |

## Practical exercise

Create a group, open the chat page in two browser sessions and check the broadcast.

Then remove the second member from the group page without closing their chat tab. In DevTools → Network → WS of that tab a close with code `4003` should appear, and new group messages no longer reach it. The chat status shows «Ви більше не є учасником цієї групи.», and there are no new connection attempts.

## Review questions

- What is the input to this process?
- What result is expected?
- Where does an error most often occur?
- Which command or test helps verify the change?
- Why does a WebSocket handshake need an `Origin` check, even though the session cookie has `SameSite=Lax`?
- Why is a membership check in `connect()` not enough, and what does the consumer do when a user is removed from the group?

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| `"websocket": AuthMiddlewareStack(...)` without the validator | a foreign page reads and writes the chat on behalf of the user | `AllowedHostsOriginValidator(AuthMiddlewareStack(...))` |
| `ALLOWED_HOSTS = ['*']` | the validator lets any `Origin` through | an explicit list in `DJANGO_ALLOWED_HOSTS` |
| permissions only in `connect()` | a removed member keeps reading and writing | `check_access()` in `receive()` + the `member.removed` / `group.deleted` events |
| a refusal in `connect()` through `close()` before `accept()` | the browser sees only `1006` and does not know the reason | `accept()` + `close(code=4001/4003/4004)` |
| the client reconnects on any code except `1000`/`1001` | endless attempts after `4003`/`4004` | `4001`/`4003`/`4004` are a final state with a message in the chat |
| `group_send` before the transaction commits | the socket closes on a state that can roll back | `transaction.on_commit()` |

## Next

**Next →** [Part X. Linux, DevOps and Deployment](../10_linux_and_devops/README.md) — the chat works, but only while Dmytro's laptop is open. For his mother to open the list and the chat at any time, the application has to live on a server; we start with Linux, which that server runs.
