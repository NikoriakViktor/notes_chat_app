---
title: "Django Channels і WebSocket: чат групи, Redis і безпека"
description: "Як працює чат на Django Channels: шлях повідомлення, consumer, channel layer на Redis, перевірка Origin і доступу до групи під час розмови."
---

# Django Channels і WebSocket: чат групи, Redis і безпека

**Коротко.** WebSocket тримає з'єднання відкритим, і сервер сам надсилає нові повідомлення. У Django його обробляє Consumer із бібліотеки Channels, а channel layer на Redis передає повідомлення всій групі, навіть між різними процесами.

Що вже є: event loop, ASGI, async views і `sync_to_async`. Що додає ця сторінка: **WebSocket і Django Channels** — довге з'єднання, через яке сервер сам надсилає мамине «Я вже купила молоко» всім учасникам групи. Покроково чат будується в [Кроці 7](../tutorials/07_async_django/index.md).

> WebSocket connection живе довше, ніж HTTP request, тому його обробляє Consumer.

## Що ти вивчиш

- який шлях проходить повідомлення від браузера до всієї групи;
- навіщо потрібен channel layer і коли вистачить `InMemoryChannelLayer`;
- чому у WebSocket немає CSRF-захисту і що перевіряти натомість;
- як закрити чат тому, кого вже виключили з групи.

## Передумови

- Вміти відкрити репозиторій.
- Розуміти, що всі шляхи в документації відносні до кореня `notes_chat_app`.

## Flow

!!! tip "Інтерактивна схема"
    [Груповий чат через WebSocket: підключення, повідомлення, відмова, перепідключення](../interactive/websocket_chat_flow.html){ target=_blank }

```mermaid
sequenceDiagram
Browser->>ASGI: WebSocket handshake (Origin, Cookie)
ASGI->>ASGI: Origin у ALLOWED_HOSTS? AuthMiddlewareStack
ASGI->>Consumer: connect
Consumer->>ChannelLayer: group_add
Browser->>Consumer: message
Consumer->>ChannelLayer: group_send
ChannelLayer->>Browser: broadcast via consumer
```

## Channel layer

!!! tip "Інтерактивна схема"
    [Channel layer: одне повідомлення, два процеси — InMemory чи Redis](../interactive/channel_layer_flow.html){ target=_blank }

Якщо `REDIS_URL` задано, використовується Redis. Якщо ні - `InMemoryChannelLayer`, придатний лише для одного процесу.

## Безпека WebSocket: що змінюється порівняно з HTTP

!!! tip "Інтерактивна схема"
    [Від HTTP-дії до події в чаті: виключення учасника, видалення групи, збій Redis](../interactive/group_events_flow.html){ target=_blank }

HTTP-захист Django спирається на дві речі, яких у WebSocket немає:

| HTTP | WebSocket |
|---|---|
| `CsrfViewMiddleware` перевіряє CSRF-токен у кожному POST | handshake — це `GET`, CSRF-токена немає; Same-Origin Policy і CORS його не обмежують |
| права перевіряються **на кожен запит** (`@login_required`, selectors) | `connect()` перевіряє права **один раз** на з'єднання, яке живе годинами |

**Правило 1. Перевіряйте `Origin` handshake.** Браузер додає cookie сайту до будь-якого WebSocket-handshake, хоч би яка сторінка його відкрила, тож без перевірки `Origin` чужа сторінка відкриває чат від імені користувача (**Cross-Site WebSocket Hijacking**). `SameSite=Lax` не рятує: він порівнює сайт, а не origin. Тому в `notes_project/asgi.py` зовнішній шар — `AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(websocket_urlpatterns)))`: він пропускає лише `Origin` з `ALLOWED_HOSTS` (у `settings.py` — зі змінної `DJANGO_ALLOWED_HOSTS`, без `'*'`). Детальніше — [7B. ASGI стек](../tutorials/07_async_django/7b_asgi_stack.md#allowedhostsoriginvalidator-захист-від-cross-site-websocket-hijacking).

**Правило 2. Авторизація в `connect()` — це знімок, а не гарантія.** Користувача можуть виключити з групи або групу видалити, поки сокет відкритий. Тому доступ перевіряється ще двома механізмами:

```mermaid
flowchart TD
    subgraph L1["Лінія 1: перевірка при кожному повідомленні"]
        direction LR
        R1["receive()<br>валідний content"] --> R2{"check_access()"}
        R2 -->|ні| R3["close(4003 / 4004)<br>без збереження"]
        R2 -->|так| R4["save_message()<br>group_send()"]
    end
    subgraph L2["Лінія 2: push-подія після зміни доступу"]
        direction LR
        S1["remove_user_from_group()<br>delete_group()"] --> S2["transaction.on_commit()"]
        S2 --> S3["group_send<br>member.removed / group.deleted"]
        S3 --> S4["close(4003 / 4004)<br>одразу"]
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

Лінія 1 гарантує, що без членства повідомлення не потрапить у БД, навіть якщо подія загубилась; лінія 2 закриває сокет одразу, навіть якщо користувач мовчить. Події надсилає `_notify_group_chat()` у `notes_app/services.py` через `transaction.on_commit()` і `async_to_sync(channel_layer.group_send)`; помилку channel layer вона лише логує. Код — у [7B. Consumer](../tutorials/07_async_django/7b_consumer.md#доступ-відкликаний-під-час-зєднання); тести — `WebSocketOriginTest` і `GroupChatAccessRevokedTest`.

**Документація:** [Channels: Security](https://channels.readthedocs.io/en/stable/topics/security.html) · [Channels: Authentication](https://channels.readthedocs.io/en/stable/topics/authentication.html) · [Channels: Channel Layers](https://channels.readthedocs.io/en/stable/topics/channel_layers.html) · [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts) · [Django: Performing actions after commit](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)

## Де це знайти у фінальному проєкті

| Файл | Що подивитися |
| --- | --- |
| `notes_project/asgi.py` | `AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(...)))` |
| `notes_app/consumers.py` | connect, receive (повторна перевірка членства), `member_removed`, `group_deleted`, disconnect |
| `notes_app/services.py` | `_notify_group_chat()`, `remove_user_from_group()`, `delete_group()` |
| `notes_app/tests/test_consumers.py` | `GroupChatAccessRevokedTest`, `WebSocketOriginTest` |
| `notes_app/static/notes_app/js/group_chat.js` | browser WebSocket client |
| `notes_app/models.py` | ChatMessage |

## Практичне завдання

Створіть групу, відкрийте chat page у двох browser sessions і перевірте broadcast.

Потім виключіть другого учасника зі сторінки групи, не закриваючи його вкладку чату. У DevTools → Network → WS цієї вкладки має з'явитися закриття з кодом `4003`, а нові повідомлення групи туди більше не доходять. Статус чату показує «Ви більше не є учасником цієї групи.», нових спроб підключення немає.

## Контрольні питання

- Що є входом у цей процес?
- Який результат очікується?
- Де найчастіше виникає помилка?
- Яка команда або test допомагає перевірити зміну?
- Чому WebSocket-handshake потребує перевірки `Origin`, хоча сесійний cookie має `SameSite=Lax`?
- Чому перевірки членства в `connect()` недостатньо і що робить consumer, коли користувача виключають з групи?

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| `"websocket": AuthMiddlewareStack(...)` без validator | чужа сторінка читає й пише чат від імені користувача | `AllowedHostsOriginValidator(AuthMiddlewareStack(...))` |
| `ALLOWED_HOSTS = ['*']` | validator пропускає будь-який `Origin` | явний список у `DJANGO_ALLOWED_HOSTS` |
| права лише в `connect()` | виключений учасник далі читає й пише | `check_access()` у `receive()` + події `member.removed` / `group.deleted` |
| відмова в `connect()` через `close()` до `accept()` | браузер бачить лише `1006` і не знає причини | `accept()` + `close(code=4001/4003/4004)` |
| клієнт перепідключається на будь-який код, крім `1000`/`1001` | після `4003`/`4004` — нескінченні спроби | `4001`/`4003`/`4004` — кінцевий стан із повідомленням у чаті |
| `group_send` до коміту транзакції | сокет закривається за станом, який може відкотитися | `transaction.on_commit()` |

## Далі

**Далі →** [Частина X. Linux, DevOps і Deployment](../10_linux_and_devops/README.md) — чат працює, але лише поки відкритий ноутбук Дмитра. Щоб мама відкривала список і чат будь-коли, застосунок має жити на сервері; почнемо з Linux, на якому цей сервер працює.
