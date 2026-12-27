---
title: "Django Channels consumer: код групового чату з поясненням"
description: "Consumer – це клас, який обслуговує одне WebSocket-з'єднання: connect перевіряє доступ, receive зберігає повідомлення, group_send розсилає його всій групі."
---

# Django Channels consumer: код групового чату з поясненням

**Коротко.** Consumer – це клас, який обслуговує одне WebSocket-з'єднання: `connect` перевіряє доступ, `receive` зберігає повідомлення, `group_send` розсилає його всій групі. Запити до бази загортають у `database_sync_to_async`.

Що вже є: ASGI-стек і channel layer. Що додає ця сторінка: **`GroupChatConsumer`** — код, який приймає, зберігає й розсилає повідомлення групи.

Consumer — аналог view, але:

- Живе весь час з'єднання (не один запит)
- Виконується як async coroutine
- Обробляє події: connect, receive, disconnect, channel layer events

---

## Consumer lifecycle

!!! tip "Інтерактивна схема"
    [Груповий чат через WebSocket: підключення, повідомлення, відмова, перепідключення](../../interactive/websocket_chat_flow.html){ target=_blank }

```
Браузер відкриває вкладку чату:
  ┌─────────────────────────────────────────────────┐
  │ 1. connect()                                     │
  │    ├── is_authenticated? ні → reject(4001)       │
  │    ├── check_access() → reject(4003 / 4004)      │
  │    ├── group_add() → підписується на channel     │
  │    ├── accept() → підтверджує WS з'єднання       │
  │    └── send() history × N повідомлень            │
  │                                                   │
  │ 2. receive() ← браузер надіслав повідомлення     │
  │    ├── валідує content                            │
  │    ├── check_access() ще раз → close(4003/4004) │
  │    ├── save_message() → PostgreSQL               │
  │    └── group_send() → broadcast до всіх          │
  │                 │                                 │
  │ 3. chat_message() ← channel layer доставив       │
  │    └── send() → надсилає до браузера             │
  │                                                   │
  │    (2 і 3 повторюються N разів)                  │
  │                                                   │
  │ 3a. member_removed() / group_deleted()           │
  │    └── доступ відкликано → close(4003 / 4004)    │
  │                                                   │
  │ 4. disconnect()                                   │
  │    └── group_discard() → відписується            │
  └─────────────────────────────────────────────────┘
```

### Різниця між receive() і chat_message()

```
receive()      — браузер ЦЬОГО з'єднання надіслав повідомлення
chat_message() — channel layer доставив broadcast від будь-якого учасника

Коли Олена надсилає "Привіт":
  Consumer Олени:   receive() → group_send("chat_group_7", {...})
  Consumer Олени:   chat_message() ← channel layer → send() → браузер Олени
  Consumer Тараса:  chat_message() ← channel layer → send() → браузер Тараса
  Consumer Дмитра:  chat_message() ← channel layer → send() → браузер Дмитра
```

---

## GroupChatConsumer: повний код

```python
# notes_app/consumers.py
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import Group

from .models import ChatMessage


class GroupChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer для групового чату.

    URL: /ws/groups/<group_pk>/chat/

    Client → Server:
        {"content": "Текст повідомлення"}

    Server → Client (history):
        {"type": "history", "message_id": 1, "author": "...", "content": "...", "timestamp": "..."}

    Server → Client (live):
        {"type": "message", "message_id": 2, "author": "...", "content": "...", "timestamp": "..."}
    """

    async def connect(self):
        self.user = self.scope['user']

        # 1. Авторизація: незалогінений → код 4001
        if not self.user.is_authenticated:
            await self.reject(4001)
            return

        # 2. group_pk з URL kwargs (regex \d+ у routing.py гарантує цифри)
        self.group_pk = int(self.scope['url_route']['kwargs']['group_pk'])

        # 3. Група існує і user — її учасник (ORM у worker thread)
        access = await self.check_access(self.group_pk, self.user)
        if access != 'ok':
            await self.reject(4004 if access == 'not_found' else 4003)
            return

        # 4. Channel group name
        self.room_group_name = f"chat_group_{self.group_pk}"

        # 5. Підписуємось на channel group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name,
        )

        # 6. Приймаємо з'єднання
        await self.accept()

        # 7. Надсилаємо history (останні 50 повідомлень)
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
        # Спершу accept(), потім close(code): браузер отримує наш код.
        # До групи не підписані, history не надіслано — нічого не витікає.
        await self.accept()
        await self.close(code=code)

    async def disconnect(self, close_code):
        # hasattr check: якщо connect() завершився до group_add
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name,
            )

    async def receive(self, text_data):
        # Відхилене в connect() з'єднання повідомлень не приймає
        if not hasattr(self, 'room_group_name'):
            return

        try:
            data = json.loads(text_data)
            content = data.get('content', '').strip()
        except (json.JSONDecodeError, AttributeError):
            return

        # Базова валідація: порожнє або задовге повідомлення мовчки ігнорується
        if not content or len(content) > 2000:
            return

        # Повторна перевірка членства: connect() перевіряє доступ лише один раз,
        # а з'єднання може жити годинами. Якщо користувача вже виключили з групи
        # (або групу видалили) — не зберігаємо повідомлення і закриваємо сокет.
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
        # Подія від services.remove_user_from_group() (type='member.removed').
        # Отримують усі consumer'и групи, закривається лише виключений користувач.
        if event['user_id'] == self.user.pk:
            await self.close(code=4003)

    async def group_deleted(self, event):
        # Подія від services.delete_group() (type='group.deleted'): закриваємо всі з'єднання групи.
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

Порівняно з «ідеальним» consumer тут свідомо прості рішення:

- відмова в `connect()` — `reject(code)`: спершу `accept()`, потім `close(code=...)`. Так браузер отримує `onclose` з кодом `4001` (не залогінений), `4003` (не учасник) або `4004` (групи немає). До channel-групи consumer ще не підписаний і history не надіслав;
- порожнє або задовге (> 2000 символів) повідомлення просто ігнорується — помилка клієнту не надсилається; обмеження на клієнті дає `maxlength="2000"` у `<input>`;
- кожен frame містить `message_id` (id запису `ChatMessage`), який JS-клієнт записує у `data-message-id`;
- коли доступ відкликають **після** `accept()`, consumer закривається з власним кодом: `4003` — користувач більше не учасник групи, `4004` — групу видалено (див. [Доступ, відкликаний під час з'єднання](#доступ-відкликаний-під-час-зєднання)).

Повні docstrings з поясненнями — у самому файлі `notes_app/consumers.py`.

---

## database_sync_to_async: чому ORM потребує обгортки

Django ORM — синхронний. Виконання sync коду напряму в async context блокує event loop і піднімає `SynchronousOnlyOperation`.

### Принцип роботи

```python
# ❌ НЕПРАВИЛЬНО — SynchronousOnlyOperation:
async def connect(self):
    group = Group.objects.get(pk=self.group_pk)
    # ↑ sync ORM у async context → блокує event loop → виняток

# ✅ ПРАВИЛЬНО — @database_sync_to_async:
@database_sync_to_async
def check_access(self, group_pk, user):
    # Звичайна sync def
    # @database_sync_to_async запускає її у Django thread pool
    # Event loop вільний поки thread виконує SQL
    group = Group.objects.filter(pk=group_pk).first()
    if group is None:
        return 'not_found'
    if not group.user_set.filter(pk=user.pk).exists():
        return 'not_member'
    return 'ok'

async def connect(self):
    access = await self.check_access(self.group_pk, self.user)
    # await = "запусти у thread pool і чекай результат без блокування event loop"
```

### Як працює під капотом

```
Event loop (один потік):
  coroutine connect() виконується...
  
  → зустрічає: await self.check_access(...)
  → @database_sync_to_async: Submit до thread pool executor
  → Event loop: продовжує обслуговувати ІНШІ з'єднання
  
Thread pool (окремий потік):
  → виконує sync Django ORM query (SELECT ... FROM ...)
  → повертає результат
  
Event loop:
  → отримує результат з thread pool
  → продовжує coroutine connect() з наступного рядка
```

### Критично: повертати list, не QuerySet

```python
# ❌ НЕПРАВИЛЬНО — QuerySet lazy, ітерується у async context:
@database_sync_to_async
def load_history(self, group_pk):
    return ChatMessage.objects.filter(group_id=group_pk).values(...)
    # QuerySet не виконав SQL! SQL виконається при ітерації.
    # Ітерація відбудеться в async context → SynchronousOnlyOperation

# ✅ ПРАВИЛЬНО — list() форсує SQL у worker thread:
@database_sync_to_async
def load_history(self, group_pk):
    qs = (
        ChatMessage.objects
        .filter(group_id=group_pk)
        .select_related('author')
        .order_by('-timestamp')[:50]
    )
    messages = list(qs.values('id', 'author__username', 'content', 'timestamp'))
    # list() виконує SQL ТУТ, у worker thread
    messages.reverse()  # хронологічний порядок
    return messages      # Python list — безпечно повертати
```

### database_sync_to_async як inline wrapper

```python
# Спосіб 1: decorator (найчастіше)
@database_sync_to_async
def save_message(self, group_pk, user, content):
    return ChatMessage.objects.create(group_id=group_pk, author=user, content=content)

# Спосіб 2: inline wrapper (для одноразових операцій)
async def receive(self, text_data):
    msg = await database_sync_to_async(ChatMessage.objects.create)(
        group_id=self.group_pk,
        author=self.user,
        content=content,
    )
```

| Wrapper | Коли використовувати | В цьому проєкті |
|---------|---------------------|-----------------|
| `database_sync_to_async` | Django ORM (оптимізований для Django DB connections) | `check_access`, `load_history`, `save_message` |
| `sync_to_async` | Будь-який sync код без DB | _(у async_services.py для `create_note`)_ |

---

## Broadcast: channel_layer.group_send

### Як channel layer доставляє повідомлення всім учасникам

```
Channel layer — message bus для Django Channels.
Кожен Consumer підписується на "group" (named channel).
group_send() → доставляє до ВСІХ підписників групи.

Стан channel layer для чату групи 7:
  Group "chat_group_7":
    ├── Consumer Дмитра  (channel_name: "specific.abc123")
    ├── Consumer Олени   (channel_name: "specific.def456")
    └── Consumer Тараса  (channel_name: "specific.ghi789")
```

### group_send flow

```
Дмитро надсилає "Привіт":

1. Consumer Дмитра: receive("Привіт")
2. Consumer Дмитра: group_send("chat_group_7", {
       'type': 'chat_message',
       'message_id': 42,
       'author': 'Dmytro',
       'content': 'Привіт',
       'timestamp': '2025-01-01T12:00:00',
   })

3. Channel layer знаходить групу "chat_group_7"
   → Consumer Дмитра:  chat_message(event) → send() → браузер Дмитра
   → Consumer Олени:   chat_message(event) → send() → браузер Олени
   → Consumer Тараса:  chat_message(event) → send() → браузер Тараса

Результат: "Привіт" з'являється одночасно у всіх трьох браузерах.
```

### type → метод mapping

```python
# 'type' у group_send → назва методу у Consumer
# Крапка → підкреслення:

group_send(room, {'type': 'chat_message', ...})     → Consumer.chat_message(event)
group_send(room, {'type': 'chat.message', ...})     → Consumer.chat_message(event)
group_send(room, {'type': 'user.joined', ...})      → Consumer.user_joined(event)
group_send(room, {'type': 'typing.indicator', ...}) → Consumer.typing_indicator(event)
```

**Важлива деталь:** `type: 'chat_message'` у `group_send()` → Django Channels
автоматично шукає метод `chat_message()` у Consumer. Крапка в типі → підкреслення.

### InMemoryChannelLayer pub/sub у пам'яті

```
Стан channel layer коли 3 юзери відкрили чат групи 7:

  channel_name Дмитра:  "specific.abc123"
  channel_name Олени:   "specific.def456"
  channel_name Тараса:  "specific.ghi789"

  group "chat_group_7" → підписники: ["specific.abc123", "specific.def456", "specific.ghi789"]

Олена надсилає "Привіт":
  consumer Олени: group_send("chat_group_7", {type: "chat_message", content: "Привіт"})
                    │
                    ├── channel layer знаходить усіх підписників chat_group_7
                    │
                    ├── доставляє event у consumer Дмитра → chat_message() → send("Привіт")
                    ├── доставляє event у consumer Олени  → chat_message() → send("Привіт")
                    └── доставляє event у consumer Тараса → chat_message() → send("Привіт")

Результат: "Привіт" з'являється одночасно у всіх трьох браузерах.
```

`InMemoryChannelLayer` — in-process, для одного сервера. Для production
з кількома серверами використовують `channels-redis` (channel layer через Redis).
У цьому проєкті `settings.py` обирає `RedisChannelLayer`, коли задано `REDIS_URL`
(так працює Docker-стек), і `InMemoryChannelLayer` — лише локально без Redis.
Логіка pub/sub однакова для обох.

---

## Що перевіряти у connect()

Повний список перевірок для безпечного Consumer (як вони реалізовані у `notes_app/consumers.py`):

| Перевірка | Код | Реакція у проєкті |
|-----------|-----|-----------|
| Авторизація | `if not self.user.is_authenticated` | `reject(4001)` |
| Членство в групі | `check_access(group_pk, user)` → `'not_member'` | `reject(4003)` |
| Валідний group_pk | regex `(?P<group_pk>\d+)` у `routing.py` | нецифровий URL не знаходить маршрут |
| Група існує | `check_access(group_pk, user)` → `'not_found'` | `reject(4004)` |
| JSON валідність | `except (json.JSONDecodeError, AttributeError)` у `receive()` | _(ігнорувати)_ |
| Порожній контент | `if not content` | _(ігнорувати)_ |
| Довжина контенту | `len(content) > 2000` | _(ігнорувати)_ |
| Членство **на момент повідомлення** | `check_access()` ще раз у `receive()` | `close(code=4003)` / `close(code=4004)`, повідомлення не зберігається |
| Виключення з групи | обробник `member_removed()` | `close(code=4003)` лише для виключеного |
| Видалення групи | обробник `group_deleted()` | `close(code=4004)` для всіх |

Чому `reject()` спершу викликає `accept()`: `close()` до `accept()` Channels перетворює на відмову в handshake (HTTP 403), і браузер бачить лише `onclose` з кодом `1006` — так само, як при обриві мережі. Після `accept()` у браузер приходить close frame з нашим кодом:

| Код | Причина | Де закривається |
|---|---|---|
| `4001` | не залогінений (наприклад, сесія завершилась) | `connect()` |
| `4003` | не учасник групи / виключений | `connect()`, `receive()`, `member_removed()` |
| `4004` | групи не існує / видалена | `connect()`, `receive()`, `group_deleted()` |

!!! note "Як JS-клієнт реагує на коди"
    `notes_app/static/notes_app/js/group_chat.js` на `4001`/`4003`/`4004` не перепідключається: показує причину в статусі й у стрічці чату. На `1006` (обрив мережі, перезапуск сервера) — перепідключення з експоненційною затримкою. Див. [7B. WebSocket JS клієнт](7b_websocket_client.md).

### disconnect() cleanup

```python
async def disconnect(self, close_code):
    # hasattr check ОБОВ'ЯЗКОВИЙ:
    # Якщо connect() завершився до group_add (наприклад, відмовили в авторизації),
    # room_group_name може не існувати → AttributeError
    if hasattr(self, 'room_group_name'):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name,
        )
```

---

## Доступ, відкликаний під час з'єднання

!!! tip "Інтерактивна схема"
    [Від HTTP-дії до події в чаті: виключення учасника, видалення групи, збій Redis](../../interactive/group_events_flow.html){ target=_blank }

HTTP-view перевіряє права на кожен запит, а WebSocket-з'єднання живе годинами. Тому `connect()` — лише перша з трьох перевірок:

1. **`receive()`** перед кожним збереженням ще раз викликає `check_access()`; немає членства → `close(code=4003)`, групи немає → `close(code=4004)`, `ChatMessage` не створюється. Це гарантія навіть тоді, коли подія з пункту 2 не дійшла (наприклад, Redis недоступний).
2. **Подія від сервісу** закриває сокет одразу, щоб виключений користувач, який нічого не пише, не *читав* чат далі. `services.remove_user_from_group()` і `services.delete_group()` після коміту надсилають у channel-групу `chat_group_<pk>` події `member.removed` і `group.deleted`; Channels викликає методи `member_removed()` (закриває лише з'єднання виключеного користувача, `4003`) і `group_deleted()` (закриває всі, `4004`).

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
        # ... передача власності (GroupOwnership), якщо пішов власник ...
        group_pk, user_pk = group.pk, user.pk
        transaction.on_commit(
            lambda: _notify_group_chat(group_pk, {'type': 'member.removed', 'user_id': user_pk})
        )
```

* `transaction.on_commit()` — подія йде лише після коміту, тож consumer бачить уже збережений стан, а при відкаті нічого не закривається;
* `group_pk`, `user_pk` збережено до `on_commit`: після `group.delete()` у `group.pk` вже `None`;
* `async_to_sync` — сервіси синхронні, а `group_send` — корутина;
* `try/except` — помилка Redis не ламає HTTP-запит, а перевірка в `receive()` однаково не дасть писати.

```mermaid
sequenceDiagram
    participant S as services.remove_user_from_group
    participant DB as PostgreSQL
    participant L as Channel layer
    participant CM as Consumer Марка
    participant CO as Consumer Олени
    S->>DB: user_set.remove(Марко)
    DB-->>S: COMMIT
    S->>L: on_commit → group_send("chat_group_7",<br>member.removed, user_id=Марко)
    par усім підписникам
        L->>CM: member_removed(event)
        L->>CO: member_removed(event)
    end
    CM-->>CM: user_id збігається → close(4003)
    CO-->>CO: user_id інший → нічого
```

`check_access()` обгорнутий `@database_sync_to_async` і повертає рядок (`'ok'` / `'not_member'` / `'not_found'`), а не QuerySet. Обидві лінії перевіряє `GroupChatAccessRevokedTest` (`TransactionTestCase`, бо в `TestCase` `on_commit()` не спрацьовує).

**Документація:** [Channels: Consumers](https://channels.readthedocs.io/en/stable/topics/consumers.html) · [Channels: Channel Layers](https://channels.readthedocs.io/en/stable/topics/channel_layers.html) · [Channels: Testing](https://channels.readthedocs.io/en/stable/topics/testing.html) · [Django: `transaction.on_commit()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)

---

## Повний flow: від натискання Enter до появи повідомлення у всіх

```mermaid
sequenceDiagram
    participant Dmytro_JS as Браузер Дмитра (JS)
    participant Dmytro_WS as Consumer Дмитра
    participant ChannelLayer as Channel layer
    participant Olena_WS as Consumer Олени
    participant Olena_JS as Браузер Олени (JS)
    participant DB as PostgreSQL

    Dmytro_JS->>Dmytro_WS: ws.send({content: "Привіт!"})
    Dmytro_WS->>DB: check_access() — доступ ще є?
    DB-->>Dmytro_WS: 'ok'
    Dmytro_WS->>DB: save_message() через database_sync_to_async
    DB-->>Dmytro_WS: ChatMessage(id=42, timestamp=...)
    Dmytro_WS->>ChannelLayer: group_send("chat_group_7", {type:"chat_message", ...})
    par channel layer broadcast
        ChannelLayer->>Dmytro_WS: chat_message(event)
        ChannelLayer->>Olena_WS: chat_message(event)
    end
    Dmytro_WS->>Dmytro_JS: ws.onmessage({type:"message", author:"Dmytro", ...})
    Olena_WS->>Olena_JS: ws.onmessage({type:"message", author:"Dmytro", ...})
    Note over Dmytro_JS,Olena_JS: "Привіт!" з'являється одночасно в обох браузерах
```

Весь цей шлях — **без жодного HTTP запиту**. Тільки WebSocket frames.

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| Права перевіряються лише в `connect()` | Виключений учасник далі читає й пише чат | `check_access()` у `receive()` + обробники `member_removed()` / `group_deleted()` |
| `close()` до `accept()` у `connect()` | Браузер бачить лише `1006`, клієнт не відрізняє відмову від обриву мережі | `reject(code)`: `accept()`, потім `close(code=4001/4003/4004)` |
| `group_send` прямо в сервісі, до коміту | Consumer закривається за станом, який ще може відкотитися | `transaction.on_commit(lambda: _notify_group_chat(...))` |
| ORM прямо в `async def receive()` | `SynchronousOnlyOperation` | `@database_sync_to_async`, повертати `bool` / `list` |
| `TestCase` для тестів з `on_commit()` | Подія не надсилається, тест хибно падає | `TransactionTestCase` |

---

## Далі

Наступна глава: **[7B. WebSocket JS клієнт](7b_websocket_client.md)** — Vanilla JS WebSocket API, повний клієнт, XSS захист, escapeHtml.
