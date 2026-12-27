---
title: "Як тестувати Django Channels: WebsocketCommunicator"
description: "WebsocketCommunicator під'єднується до consumer без браузера й сервера: можна надіслати повідомлення та перевірити відповідь."
---

# Як тестувати Django Channels: WebsocketCommunicator

**Коротко.** `WebsocketCommunicator` під'єднується до consumer без браузера й сервера: можна надіслати повідомлення та перевірити відповідь. Для таких тестів потрібен `TransactionTestCase`, а запити до бази загортають у `database_sync_to_async`.

Що вже є: тести всього HTTP-шару. Що додає ця сторінка: **тести WebSocket consumer** чату групи. Сам `GroupChatConsumer` будується в [Кроці 7](../07_async_django/index.md); якщо його код тобі ще незнайомий, повернися до цієї сторінки після Кроку 7.

!!! info "Специфічно для notes_chat_app"
    Цей розділ описує тестування `GroupChatConsumer` — WebSocket consumer, який існує тільки в **notes_chat_app**.
    У `crispy_notes_project` (standalone) цього розділу немає.

---

## `TransactionTestCase`: чому не `TestCase`?

```python
from django.test import TransactionTestCase  # не TestCase!
```

**Причина:**

```
TestCase:
  Тримає весь тест в одній транзакції і відкочує її наприкінці. Автокоміт вимкнено.
  database_sync_to_async до й після кожного запиту закриває «старі» з'єднання,
  а з'єднання без автокоміту Django вважає непридатним.
  → закривається саме те з'єднання, де живуть дані setUp()
  → InterfaceError: connection already closed, причому не в кожному запуску однаково.
  Ще й transaction.on_commit() не спрацьовує: транзакція ніколи не завершується.

TransactionTestCase:
  НЕ загортає тест у транзакцію: дані справді збережено, з'єднання можна відкрити знову.
  Ціна: після кожного тесту очищуються всі таблиці (повільніше).
  Для consumer-тестів це правильний вибір.
```

!!! warning "`asyncSetUp()` і Django"
    `asyncSetUp()` — це метод `unittest.IsolatedAsyncioTestCase`. Django `TestCase` і `TransactionTestCase` його не викликають у жодній версії (вони лише запускають `async def test_*` методи через `async_to_sync`).
    Використовуй синхронний `setUp()` — він виконується у звичайному потоці, що правильно для `TransactionTestCase`.

---

## `WebsocketCommunicator` від `channels.testing`

`WebsocketCommunicator` симулює WebSocket з'єднання без реального браузера:

```
WebsocketCommunicator
    ↓  scope['user'], scope['url_route']
GroupChatConsumer.connect()
              .receive()
              .disconnect()
```

Тест звертається до consumer напряму, повз `AuthMiddlewareStack` і `URLRouter`, тому `scope['user']` і `scope['url_route']` задаємо самі. Cookie й сесія для цього не потрібні. А повний `application` ще й перевіряє `Origin`: без цього заголовка він відхилить з'єднання.

---

## `database_sync_to_async` у тестах

У consumer тестах потрібен `database_sync_to_async` з `channels.db` для будь-якого звернення до БД з async коду:

```python
from channels.db import database_sync_to_async

# Запис у БД:
await database_sync_to_async(ChatMessage.objects.create)(
    group=self.group, author=self.alice, content='Hello world'
)

# Читання з БД:
count = await database_sync_to_async(ChatMessage.objects.count)()
self.assertEqual(count, 1)

# Перевірка queryset через exists():
exists = await database_sync_to_async(
    lambda: ChatMessage.objects.filter(content='Hello').exists()
)()
```

---

## Повний код: тести чату

```python
# notes_app/tests/test_chat.py
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser, Group, User
from django.test import TransactionTestCase  # не TestCase!

from notes_app.consumers import GroupChatConsumer
from notes_app.models import ChatMessage


def make_communicator(group_pk, user):
    """З'єднання зі scope, який на сервері заповнюють middleware і URLRouter."""
    communicator = WebsocketCommunicator(
        GroupChatConsumer.as_asgi(), f'/ws/groups/{group_pk}/chat/',
    )
    communicator.scope['user'] = user
    communicator.scope['url_route'] = {'kwargs': {'group_pk': str(group_pk)}}
    return communicator


class GroupChatTest(TransactionTestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice', password='pass123')
        self.bob = User.objects.create_user('bob', password='pass123')
        self.group = Group.objects.create(name='TestGroup')
        self.group.user_set.add(self.alice)   # bob у групі немає

    async def assert_closed_with(self, communicator, code):
        """Відмова: спершу accept(), потім close(code), щоб браузер побачив причину."""
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        output = await communicator.receive_output(timeout=2)
        self.assertEqual(output['type'], 'websocket.close')
        self.assertEqual(output['code'], code)

    async def test_member_can_connect(self):
        communicator = make_communicator(self.group.pk, self.alice)
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        self.assertTrue(await communicator.receive_nothing())   # не закрито й історія порожня
        await communicator.disconnect()

    async def test_non_member_is_closed_with_4003(self):
        await self.assert_closed_with(make_communicator(self.group.pk, self.bob), 4003)

    async def test_anonymous_is_closed_with_4001(self):
        await self.assert_closed_with(make_communicator(self.group.pk, AnonymousUser()), 4001)

    async def test_member_receives_history(self):
        # Arrange: повідомлення вже є в базі
        await ChatMessage.objects.acreate(
            group=self.group, author=self.alice, content='Hello world',
        )
        communicator = make_communicator(self.group.pk, self.alice)
        await communicator.connect()

        # Act: перше, що надсилає consumer
        response = await communicator.receive_json_from()

        # Assert: це історія
        self.assertEqual(response['type'], 'history')
        self.assertEqual(response['content'], 'Hello world')
        self.assertEqual(response['author'], 'alice')
        await communicator.disconnect()

    async def test_message_is_saved_and_broadcast(self):
        await self.group.user_set.aadd(self.bob)   # bob теж у групі
        alice = make_communicator(self.group.pk, self.alice)
        bob = make_communicator(self.group.pk, self.bob)
        await alice.connect()
        await bob.connect()

        await alice.send_json_to({'content': 'Hello Bob!'})

        message = await bob.receive_json_from()
        self.assertEqual(message['type'], 'message')
        self.assertEqual(message['content'], 'Hello Bob!')
        self.assertEqual(message['author'], 'alice')
        self.assertEqual(await ChatMessage.objects.acount(), 1)   # і збережено в базі

        await alice.disconnect()
        await bob.disconnect()
```

---

## Запуск consumer тестів

```bash
# notes_chat_app (Docker):
docker compose run --rm web python manage.py test notes_app.tests.test_consumers -v 2

# Конкретний тест:
docker compose run --rm web python manage.py test \
  notes_app.tests.test_chat.GroupChatTest.test_non_member_is_closed_with_4003 -v 2
```

!!! note "Redis у тестах"
    Consumer тести використовують `InMemoryChannelLayer` (якщо `REDIS_URL` не встановлено) або `RedisChannelLayer` (з Redis).
    У Docker-середовищі Redis доступний, тому тести з broadcast (channel groups) працюватимуть коректно.

---

## Чеклист для consumer тестів

- [ ] Використовується `TransactionTestCase`, а не `TestCase`
- [ ] `setUp()` — синхронний (не `asyncSetUp`)
- [ ] `communicator.scope['user']` встановлений перед `connect()`
- [ ] `await communicator.disconnect()` у кожному тесті
- [ ] Звернення до БД з async — через `database_sync_to_async`
- [ ] Відмову перевірено за кодом закриття (`4001`, `4003`, `4004`), а не за `connected=False`

---

## Далі

- **[test_selenium.md](test_selenium.md)** — браузерні тести, Docker, session cookie trick
