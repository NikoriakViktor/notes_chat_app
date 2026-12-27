---
title: "Django Channels testing: WebsocketCommunicator example"
description: "WebsocketCommunicator connects to a consumer without a browser or a server: you can send a message and check the answer."
---

# Django Channels testing: WebsocketCommunicator example

**In short.** `WebsocketCommunicator` connects to a consumer without a browser or a server: you can send a message and check the answer. Such tests need `TransactionTestCase`, and database queries are wrapped in `database_sync_to_async`.

What you already have: tests for the whole HTTP layer. What this page adds: **tests for the group chat's WebSocket consumer**. `GroupChatConsumer` itself is built in [Step 7](../07_async_django/index.md); if its code is still new to you, come back to this page after Step 7.

!!! info "Specific to notes_chat_app"
    This section describes testing `GroupChatConsumer` — a WebSocket consumer that exists only in **notes_chat_app**.
    `crispy_notes_project` (standalone) does not have this section.

---

## `TransactionTestCase`: why not `TestCase`?

```python
from django.test import TransactionTestCase  # not TestCase!
```

**The reason:**

```
TestCase:
  Keeps the whole test in one transaction and rolls it back at the end. Autocommit is off.
  database_sync_to_async closes "old" connections before and after every query,
  and Django considers a connection without autocommit unusable.
  → the connection that holds the setUp() data is the one that gets closed
  → InterfaceError: connection already closed, and not the same way in every run.
  transaction.on_commit() does not fire either: the transaction never finishes.

TransactionTestCase:
  Does NOT wrap the test in a transaction: the data is really saved, the connection can be reopened.
  The cost: after each test all tables are flushed (slower).
  For consumer tests this is the right choice.
```

!!! warning "`asyncSetUp()` and Django"
    `asyncSetUp()` is a method of `unittest.IsolatedAsyncioTestCase`. Django's `TestCase` and `TransactionTestCase` never call it, in any version (they only run `async def test_*` methods through `async_to_sync`).
    Use a synchronous `setUp()` — it runs in a regular thread, which is correct for `TransactionTestCase`.

---

## `WebsocketCommunicator` from `channels.testing`

`WebsocketCommunicator` simulates a WebSocket connection without a real browser:

```
WebsocketCommunicator
    ↓  scope['user'], scope['url_route']
GroupChatConsumer.connect()
              .receive()
              .disconnect()
```

The test talks to the consumer directly, past `AuthMiddlewareStack` and `URLRouter`, so we set `scope['user']` and `scope['url_route']` ourselves. No cookie or session is needed. The full `application` also checks `Origin`: without that header it rejects the connection.

---

## `database_sync_to_async` in tests

In consumer tests you need `database_sync_to_async` from `channels.db` for any database access from async code:

```python
from channels.db import database_sync_to_async

# Writing to the database:
await database_sync_to_async(ChatMessage.objects.create)(
    group=self.group, author=self.alice, content='Hello world'
)

# Reading from the database:
count = await database_sync_to_async(ChatMessage.objects.count)()
self.assertEqual(count, 1)

# Checking a queryset via exists():
exists = await database_sync_to_async(
    lambda: ChatMessage.objects.filter(content='Hello').exists()
)()
```

---

## Full code: chat tests

```python
# notes_app/tests/test_chat.py
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser, Group, User
from django.test import TransactionTestCase  # not TestCase!

from notes_app.consumers import GroupChatConsumer
from notes_app.models import ChatMessage


def make_communicator(group_pk, user):
    """A connection with the scope that middleware and URLRouter fill in on a server."""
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
        self.group.user_set.add(self.alice)   # bob is not in the group

    async def assert_closed_with(self, communicator, code):
        """A refusal: accept() first, then close(code), so that the browser sees the reason."""
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        output = await communicator.receive_output(timeout=2)
        self.assertEqual(output['type'], 'websocket.close')
        self.assertEqual(output['code'], code)

    async def test_member_can_connect(self):
        communicator = make_communicator(self.group.pk, self.alice)
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        self.assertTrue(await communicator.receive_nothing())   # not closed, and the history is empty
        await communicator.disconnect()

    async def test_non_member_is_closed_with_4003(self):
        await self.assert_closed_with(make_communicator(self.group.pk, self.bob), 4003)

    async def test_anonymous_is_closed_with_4001(self):
        await self.assert_closed_with(make_communicator(self.group.pk, AnonymousUser()), 4001)

    async def test_member_receives_history(self):
        # Arrange: the message is already in the database
        await ChatMessage.objects.acreate(
            group=self.group, author=self.alice, content='Hello world',
        )
        communicator = make_communicator(self.group.pk, self.alice)
        await communicator.connect()

        # Act: the first thing the consumer sends
        response = await communicator.receive_json_from()

        # Assert: it is history
        self.assertEqual(response['type'], 'history')
        self.assertEqual(response['content'], 'Hello world')
        self.assertEqual(response['author'], 'alice')
        await communicator.disconnect()

    async def test_message_is_saved_and_broadcast(self):
        await self.group.user_set.aadd(self.bob)   # bob is in the group too
        alice = make_communicator(self.group.pk, self.alice)
        bob = make_communicator(self.group.pk, self.bob)
        await alice.connect()
        await bob.connect()

        await alice.send_json_to({'content': 'Hello Bob!'})

        message = await bob.receive_json_from()
        self.assertEqual(message['type'], 'message')
        self.assertEqual(message['content'], 'Hello Bob!')
        self.assertEqual(message['author'], 'alice')
        self.assertEqual(await ChatMessage.objects.acount(), 1)   # and saved in the database

        await alice.disconnect()
        await bob.disconnect()
```

---

## Running the consumer tests

```bash
# notes_chat_app (Docker):
docker compose run --rm web python manage.py test notes_app.tests.test_consumers -v 2

# A specific test:
docker compose run --rm web python manage.py test \
  notes_app.tests.test_chat.GroupChatTest.test_non_member_is_closed_with_4003 -v 2
```

!!! note "Redis in tests"
    Consumer tests use `InMemoryChannelLayer` (if `REDIS_URL` is not set) or `RedisChannelLayer` (with Redis).
    In the Docker environment Redis is available, so the broadcast tests (channel groups) will work correctly.

---

## Checklist for consumer tests

- [ ] `TransactionTestCase` is used, not `TestCase`
- [ ] `setUp()` is synchronous (not `asyncSetUp`)
- [ ] `communicator.scope['user']` is set before `connect()`
- [ ] `await communicator.disconnect()` in every test
- [ ] Database access from async code goes through `database_sync_to_async`
- [ ] A refusal is checked by its close code (`4001`, `4003`, `4004`), not by `connected=False`

---

## Next

- **[test_selenium.md](test_selenium.md)** — browser tests, Docker, the session cookie trick
