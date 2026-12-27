---
title: "Django WebSocket checklist: chat errors and how to fix them"
description: "Step 7 is done if two users in two windows see messages at once and an outsider cannot connect to the group chat."
---

# Django WebSocket checklist: chat errors and how to fix them

**In short.** Step 7 is done if two users in two windows see messages at once and an outsider cannot connect to the group chat. Below are real test output, common errors, practice and questions.

## Check that the step works { #check }

**7B — WebSocket chat (`notes_chat_app`, this repository).** Consumer tests, from the repository root, with `DATABASE_URL` set:

```text
$ python manage.py test notes_app.tests.test_consumers -v 2
Found 15 test(s).
...
Ran 15 tests in 15.228s

OK
```

A run in Docker together with `test_tasks` (`docker-compose.yml` sets `REDIS_URL`, so `RedisChannelLayer` is active):

```text
$ docker compose run --rm web python manage.py test notes_app.tests.test_consumers notes_app.tests.test_tasks
Found 36 test(s).
...
Ran 36 tests in 19.073s

OK
```

A live ASGI server is `uvicorn notes_project.asgi:application --port 8001` (in Docker, `entrypoint.sh` starts it):

```text
INFO:     ASGI 'lifespan' protocol appears unsupported.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
```

The first line is not an error: Django does not implement ASGI lifespan, so uvicorn just carries on. HTTP and WebSocket go through the same process (`curl` with the headers `Connection: Upgrade`, `Upgrade: websocket`, `Sec-WebSocket-Version: 13`):

```text
GET /accounts/login/                       200
GET /notes/                                302 → /accounts/login/?next=/notes/
WS  /ws/groups/2/chat/     no cookie                   101 → close 4001
WS  /ws/groups/2/chat/     demo_taras (member)         101 → 20 history frames
WS  /ws/groups/1/chat/     demo_taras (not a member)   101 → close 4003
WS  /ws/groups/1002/chat/  demo_taras (no such group)  101 → close 4004
```

!!! note "`curl` and the `Origin` header"
    `AllowedHostsOriginValidator` in `notes_project/asgi.py` rejects a handshake with no `Origin` or with an `Origin` that is not in `ALLOWED_HOSTS` (`403` even for a group member). So add `-H "Origin: http://localhost:8001"` to `curl`; with `-H "Origin: https://evil.example"` expect `403`. A browser adds `Origin` by itself.

The uvicorn log for all four WebSocket connections is `[accepted]`: the consumer accepts the connection first and refuses with a close frame carrying a code (`4001` / `4003` / `4004`), so the browser sees the reason in `event.code`. Checked on PostgreSQL 16 + Redis 7 (`redis:7-alpine`) with demo data from `seed_demo_data --force`; the `sessionid` for `demo_taras` was created through `SessionStore`, as in the tests. A `403` on the handshake remains only from `AllowedHostsOriginValidator` (a foreign or missing `Origin`).

**7A — async views (`hello_app`).** This is the step's separate learning project: `async_views.py`, `async_selectors.py`, `async_services.py` and the `/async/notes/` routes do not live in this repository, so they are not checked here. Check them in your own project: `python manage.py check`, your tests with `AsyncClient`, and that `runserver` (:8000) and `uvicorn` (:8001) return the same note.

## Checklist { #checklist }

**7A — Async Views (`hello_app`)**

- [ ] `requirements.txt` contains `uvicorn`, `httpx`, `wsproto`.
- [ ] `asgi.py`: `ProtocolTypeRouter` is configured.
- [ ] `async_selectors.py`: lazy QuerySets (regular `def`) + `async def` only where `aget()` is used.
- [ ] `async_services.py`: `sync_to_async(create_note)`, `adelete()`, `aupdate(F(...))`.
- [ ] `async_views.py`: 5 async views: `async_note_list`, `async_note_detail`, `async_note_create`, `async_note_delete`, `async_note_toggle_pin`; wired up under `/async/notes/`.
- [ ] `tests/test_async_views.py`: async tests through `AsyncClient`.
- [ ] A note created through a sync view is visible through an async view (one database).

**7B — WebSocket chat (`notes_chat_app`)**

- [ ] `daphne` is first in `INSTALLED_APPS` (`['daphne', 'django.contrib.admin', ...]`), `channels` is in the list too; `ASGI_APPLICATION = 'notes_project.asgi.application'`.
- [ ] Without `REDIS_URL` → `channels.layers.InMemoryChannelLayer`; with `REDIS_URL` → `RedisChannelLayer` with `"socket_timeout": None` and `"health_check_interval": 30`.
- [ ] `notes_project/asgi.py`: `django_asgi_app = get_asgi_application()` comes BEFORE `from notes_project.routing import websocket_urlpatterns`.
- [ ] `notes_project/asgi.py`: `"websocket": AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(websocket_urlpatterns)))`; `ALLOWED_HOSTS` does not contain `'*'` (it comes from `DJANGO_ALLOWED_HOSTS`).
- [ ] `notes_project/routing.py`: `re_path(r'^ws/groups/(?P<group_pk>\d+)/chat/$', consumers.GroupChatConsumer.as_asgi())`.
- [ ] `GroupChatConsumer(AsyncWebsocketConsumer)`: `check_access`, `load_history`, `save_message` use `@database_sync_to_async`; `load_history` returns `list(qs.values(...))`.
- [ ] `disconnect()` calls `group_discard()` under a `hasattr(self, 'room_group_name')` check.
- [ ] A refusal in `connect()` is `accept()` + `close(code=4001/4003/4004)`, with no `group_add()` and no history.
- [ ] `receive()` calls `check_access()` again before `save_message()`; without membership, `close(code=4003)`, with no group, `close(code=4004)`, and the message is not saved.
- [ ] `member_removed()` closes the connection (`4003`) only for `event['user_id'] == self.user.pk`; `group_deleted()` closes it for everyone (`4004`). The events are sent by `services.remove_user_from_group()` and `services.delete_group()` through `transaction.on_commit()` + `async_to_sync(channel_layer.group_send)`.
- [ ] Handshake: group member → `101` + history; anonymous → `101` + close `4001`; non-member → `101` + close `4003`; a foreign `Origin` → `403`.
- [ ] `notes_app/static/notes_app/js/group_chat.js` passes `author` and `content` through `escapeHtml()`.
- [ ] `group_chat.js` does not reconnect on `4001`/`4003`/`4004` and shows the reason; after a reconnect it does not duplicate the history (skips `message_id`s already shown).
- [ ] `nginx/nginx.conf`: `proxy_http_version 1.1` + `Upgrade $http_upgrade` + `Connection $connection_upgrade`.
- [ ] `python manage.py test notes_app.tests.test_consumers` → `Ran 15 tests`, `OK` (with `GroupChatAccessRevokedTest` and `WebSocketOriginTest`; both with and without `REDIS_URL`).
- [ ] You can explain why `load_history` returns `list(...)` and not a QuerySet.
- [ ] You can explain why a member of another group does not receive the messages, even though both are connected to the same channel layer.
- [ ] You can explain why a check in `connect()` is not enough for a connection that lives for hours, and how a foreign page could open the chat without an `Origin` check.

## Common mistakes { #mistakes }

| Symptom | Cause | What to do |
|---|---|---|
| `django.core.exceptions.SynchronousOnlyOperation: You cannot call this from an async context - use a thread or sync_to_async.` | a sync ORM call in the consumer's `async def` | move the query into a method with `@database_sync_to_async` |
| `SynchronousOnlyOperation` only "sometimes", on the chat history | `@database_sync_to_async` returned a lazy QuerySet, and the SQL ran later in async code | `return list(qs.values(...))` inside the wrapped method |
| `django.core.exceptions.AppRegistryNotReady: Apps aren't loaded yet.` when uvicorn starts | `routing` / `consumers` imported before `get_asgi_application()` | first `django_asgi_app = get_asgi_application()`, then the imports |
| `TimeoutError` / `Timeout reading from` Redis, the chat connection drops after idle time | a small `socket_timeout` versus the channel layer's blocking read | `"socket_timeout": None, "health_check_interval": 30` |
| WS through nginx: `400`, or the connection closes immediately | no Upgrade headers in the proxy | `proxy_http_version 1.1` + `Upgrade` + `Connection` |
| Uvicorn: `No supported WebSocket library detected`, WS → `404` | `wsproto` (or `websockets`) is not installed | `pip install -r requirements.txt` |
| WS closes with code `4001` for a logged-in user | the `sessionid` cookie did not arrive (different domain/port) | open the chat from the same origin as the site |
| WS closes with code `4004` | there is no group with this `group_pk` | check `group_pk` in the URL |
| `runserver` does not serve WebSocket | `daphne` is not first in `INSTALLED_APPS` | move `daphne` to the start of the list |
| The consumer "is not found", WS → `404` | `websocket_urlpatterns` are not wired into `asgi.py` | `AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(websocket_urlpatterns)))` |
| After a deployment WS → `403` for everyone, HTTP works | `AllowedHostsOriginValidator`: the site's domain is not in `ALLOWED_HOSTS` | add the domain to `DJANGO_ALLOWED_HOSTS` |
| `curl`/a script gets `403`, the browser gets `101` | the handshake has no `Origin` header | add `-H "Origin: http://localhost:8001"` |
| A removed member still sees and writes messages in an open tab | access was checked only in `connect()` | the check in `receive()` + the `member.removed` / `group.deleted` events (see [7B. Consumer](7b_consumer.md)) |
| `test_remove_service_closes_member_socket` waits for the close and fails on a timeout | the test is on `TestCase`: the transaction is never committed, `transaction.on_commit()` does not fire | consumer tests go on `TransactionTestCase` |

??? note "Fix examples in code"

    ```python
    # SynchronousOnlyOperation:
    # ❌
    async def connect(self):
        group = Group.objects.get(pk=self.group_pk)
    # ✅
    @database_sync_to_async
    def get_group(self, pk):
        return Group.objects.get(pk=pk)

    # AppRegistryNotReady:
    # ❌ asgi.py: import BEFORE get_asgi_application():
    from notes_project.routing import websocket_urlpatterns
    django_asgi_app = get_asgi_application()
    # ✅
    django_asgi_app = get_asgi_application()
    from notes_project.routing import websocket_urlpatterns

    # time.sleep() blocks the event loop:
    # ❌
    async def connect(self):
        time.sleep(1)
    # ✅
    async def connect(self):
        await asyncio.sleep(1)

    # Lazy QuerySet in @database_sync_to_async:
    # ❌
    @database_sync_to_async
    def load_history(self, group_pk):
        return ChatMessage.objects.filter(group_id=group_pk).values(...)
    # ✅
    @database_sync_to_async
    def load_history(self, group_pk):
        qs = ChatMessage.objects.filter(group_id=group_pk).order_by('-timestamp')[:50]
        messages = list(qs.values('id', 'author__username', 'content', 'timestamp'))
        messages.reverse()
        return messages
    ```

## Practice { #practice }

### Worked example: a consumer test on `TransactionTestCase` { #worked-example }

**Why `TransactionTestCase` and not `TestCase`:**

```
TestCase: keeps the test in one unfinished transaction, autocommit is off
  → Channels closes "old" connections before and after every consumer query
  → the one that holds the test transaction is closed too
  → InterfaceError: connection already closed; on_commit() does not fire either

TransactionTestCase: does not wrap the test in a transaction
  → the User and Group from setUp() are really saved
  → on_commit() fires, and the consumer receives the events of the services
  → the price: a full DB flush between tests (slower)
```

**The helper.** The test does not go through HTTP and `AuthMiddlewareStack`: `scope` is filled in by hand with what the middleware and `URLRouter` would put there in production:

```python title="notes_app/tests/test_consumers.py (fragment)"
def _make_communicator(group_pk, user):
    communicator = WebsocketCommunicator(
        GroupChatConsumer.as_asgi(),
        f'/ws/groups/{group_pk}/chat/',
    )
    communicator.scope['user'] = user
    communicator.scope['url_route'] = {'kwargs': {'group_pk': str(group_pk)}}
    return communicator
```

**Broadcast between two members:**

```python title="notes_app/tests/test_consumers.py (GroupChatConsumerMessagesTest)"
async def test_message_broadcast_to_other_member(self):
    comm_alice = _make_communicator(self.group.pk, self.user1)
    comm_bob   = _make_communicator(self.group.pk, self.user2)

    await comm_alice.connect()
    await comm_bob.connect()

    await comm_alice.send_json_to({'content': 'Привіт від Alice!'})

    # Alice also receives her own message (the broadcast includes the sender)
    msg_alice = await comm_alice.receive_json_from()
    self.assertEqual(msg_alice['type'], 'message')
    self.assertEqual(msg_alice['author'], 'alice')

    msg_bob = await comm_bob.receive_json_from()
    self.assertEqual(msg_bob['content'], 'Привіт від Alice!')

    await comm_alice.disconnect()
    await comm_bob.disconnect()
```

The other connection and message tests: `test_member_can_connect`, `test_anonymous_user_rejected`, `test_non_member_rejected`, `test_message_saved_to_database` (after the broadcast, `ChatMessage...acount() == 1`), `test_message_contains_timestamp` (`timestamp`, `message_id`), `test_empty_message_not_broadcast` (`receive_nothing(timeout=0.5)`), `test_history_sent_on_connect` (two messages with `type='history'` in creation order), `test_message_stays_within_group`, `test_missing_group_rejected_with_4004` and `test_rejected_connection_not_added_to_channel_group`. Three more tests in `GroupChatAccessRevokedTest` check revoked access, and `WebSocketOriginTest` checks the `Origin` header.

!!! note "`setUp()` stays synchronous"
    `asyncSetUp()` is a method of `unittest.IsolatedAsyncioTestCase`. Django's `TestCase` and `TransactionTestCase` do not call it, so prepare the data in an ordinary `setUp()`, even when the tests themselves are `async def`.

??? note "Alternative: a test through the full ASGI stack with a session cookie"

    Such a test goes through `notes_project.asgi.application`, that is through `AllowedHostsOriginValidator`, `AuthMiddlewareStack` and `URLRouter`, and the user is recognized by a real `sessionid` cookie. This checks the middleware too. Without an `Origin` header the connection is rejected before it reaches the consumer.

    **Basic structure**

    ```python
    # a test variant through the full ASGI stack (not a file in this repository)
    from channels.testing import WebsocketCommunicator
    from channels.db import database_sync_to_async
    from django.contrib.auth.models import User, Group
    from django.test import TransactionTestCase, override_settings

    from notes_project.asgi import application

    TEST_CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        }
    }


    def _make_session_cookie(user):
        """Helper: creates a session cookie for user."""
        from importlib import import_module
        from django.conf import settings
        from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY

        engine = import_module(settings.SESSION_ENGINE)
        session = engine.SessionStore()
        session[SESSION_KEY] = str(user.pk)
        session[BACKEND_SESSION_KEY] = 'django.contrib.auth.backends.ModelBackend'
        session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        session.save()
        return session.session_key


    @override_settings(CHANNEL_LAYERS=TEST_CHANNEL_LAYERS)
    class GroupChatConsumerTest(TransactionTestCase):

        def setUp(self):
            # setUp() is synchronous, even if the tests are async.
            # We make ORM calls directly: setUp() never runs
            # in an async context, so database_sync_to_async is not needed.
            self.user = User.objects.create_user('testuser', password='testpass123')
            self.other_user = User.objects.create_user('otheruser', password='testpass123')
            self.group = Group.objects.create(name='Test Group')
            self.group.user_set.add(self.user)
            # The session lives in the database, so make the cookies here, not in an async test.
            self.cookies = {
                user.pk: _make_session_cookie(user)
                for user in (self.user, self.other_user)
            }

        def _communicator(self, user):
            return WebsocketCommunicator(
                application,
                f"/ws/groups/{self.group.pk}/chat/",
                headers=[
                    (b"origin", b"http://localhost"),
                    (b"cookie", f"sessionid={self.cookies[user.pk]}".encode()),
                ],
            )
    ```

    **Test 1: a member can connect**

    ```python
        async def test_member_can_connect(self):
            comm = self._communicator(user=self.user)
            connected, _ = await comm.connect()
            self.assertTrue(connected)
            await comm.disconnect()
    ```

    **Test 2: history is sent after connect**

    ```python
        async def test_member_receives_history_on_connect(self):
            from notes_app.models import ChatMessage
            await database_sync_to_async(ChatMessage.objects.create)(
                group=self.group, author=self.user, content='Старе повідомлення',
            )

            comm = self._communicator(user=self.user)
            await comm.connect()

            response = await comm.receive_json_from()
            self.assertEqual(response['type'], 'history')
            self.assertEqual(response['content'], 'Старе повідомлення')

            await comm.disconnect()
    ```

    **Test 3: a non-member is rejected**

    ```python
        async def test_non_member_is_rejected(self):
            # other_user is NOT a member of the group
            comm = self._communicator(user=self.other_user)
            await comm.connect()
            self.assertEqual((await comm.receive_output(timeout=2))["code"], 4003)
    ```

    **Test 4: an anonymous user is rejected**

    ```python
        async def test_anonymous_user_is_rejected(self):
            # No cookie means anonymous
            comm = WebsocketCommunicator(
                application,
                f"/ws/groups/{self.group.pk}/chat/",
                headers=[(b"origin", b"http://localhost")],
            )
            await comm.connect()
            self.assertEqual((await comm.receive_output(timeout=2))["code"], 4001)
    ```

    **Test 5: broadcast between two users**

    ```python
        async def test_message_broadcast_to_all_members(self):
            await database_sync_to_async(self.group.user_set.add)(self.other_user)

            comm1 = self._communicator(user=self.user)
            comm2 = self._communicator(user=self.other_user)

            await comm1.connect()
            await comm2.connect()

            await comm1.send_json_to({'content': 'Привіт від testuser'})

            response1 = await comm1.receive_json_from()
            response2 = await comm2.receive_json_from()

            self.assertEqual(response1['type'], 'message')
            self.assertEqual(response1['content'], 'Привіт від testuser')

            self.assertEqual(response2['type'], 'message')
            self.assertEqual(response2['content'], 'Привіт від testuser')
            self.assertEqual(response2['author'], 'testuser')

            await comm1.disconnect()
            await comm2.disconnect()
    ```

    **Test 6: the message is saved to the DB**

    ```python
        async def test_message_saved_to_database(self):
            from notes_app.models import ChatMessage

            comm = self._communicator(user=self.user)
            await comm.connect()

            await comm.send_json_to({'content': 'Тестове повідомлення'})
            await comm.receive_json_from()  # wait for the broadcast response

            count = await database_sync_to_async(
                ChatMessage.objects.filter(
                    group=self.group,
                    author=self.user,
                    content='Тестове повідомлення',
                ).count
            )()
            self.assertEqual(count, 1)

            await comm.disconnect()
    ```

### Modify the example { #modify }

1. Add to `test_empty_message_not_broadcast` a check for a message that is 2001 characters long: the consumer rejects `len(content) > 2000`.
2. Add logging to `connect()` before `accept()` and watch it in `docker compose logs -f web`:

    ```python
    import logging
    logger = logging.getLogger(__name__)

    async def connect(self):
        ...
        logger.info("User %s connected to group %s", self.user.username, self.group_pk)
        await self.accept()
    ```

### Try it yourself { #try-yourself }

1. **Observation:** `docker compose up -d`, open a group chat, DevTools → Network → WS: find `ws://.../ws/groups/<pk>/chat/`, send a message and inspect the frames.
2. **Broadcast:** two browsers as `demo_dmytro` and `demo_taras` (password `demo1234`) in the group `demo_команда`: the message appears in the other window without a reload.
3. **Authorization:** connect to a group you are not a member of (`demo_taras` → `demo_сім'я`). What does DevTools show, and which `event.code` does `onclose` get? (`101`, then right away a close frame with code `4003`; the chat status says «Ви більше не є учасником цієї групи.»)
4. **Understanding the code:** what happens if you remove `list()` in `load_history()`?
5. **Revoked access:** open the `demo_команда` chat as `demo_taras`, and in another browser, as the group owner (`demo_dmytro`), remove `demo_taras` from the group page. Which `event.code` does `onclose` get in Taras's tab? (`4003`.) What does `group_chat.js` do next? (It does not reconnect; it shows the reason in the status bar and in the chat feed.)
6. **A foreign Origin:** repeat the `curl` handshake check from the "Check" section for a group member twice: with `-H "Origin: http://localhost:8001"` and with `-H "Origin: https://evil.example"`. What status do you get each time, and what does the uvicorn log say?

**Success criteria:** DevTools shows `101 Switching Protocols` for your own group and a refusal for someone else's; messages are saved (`ChatMessage` in the admin); a removed member gets a close with code `4003`; the 15 consumer tests pass both with and without `REDIS_URL`.

### Tasks with solutions { #tasks }

**1. A test that proves nothing.** Bob closed the chat, Alice wrote a message, nothing came to Bob: `await bob.receive_nothing()` returns `True`. Does this prove that `disconnect()` unsubscribed Bob from the group? Check it: remove the `group_discard()` call from `disconnect()`.

??? success "Solution"

    It does not. Without `group_discard()` the test stays green: Bob's connection is already finished, so there is nobody to send to him. But Bob's channel is still in the list of subscribers, so that is where to look:

    ```python
    from channels.layers import get_channel_layer
    from django.contrib.auth.models import Group, User
    from django.test import TransactionTestCase, override_settings

    from notes_app.tests.test_consumers import _make_communicator

    IN_MEMORY = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}


    @override_settings(CHANNEL_LAYERS=IN_MEMORY)
    class DisconnectTest(TransactionTestCase):
        def setUp(self):
            self.alice = User.objects.create_user('alice')
            self.bob = User.objects.create_user('bob')
            self.group = Group.objects.create(name='Chat')
            self.group.user_set.add(self.alice, self.bob)

        async def test_disconnect_leaves_the_channel_group(self):
            alice = _make_communicator(self.group.pk, self.alice)
            bob = _make_communicator(self.group.pk, self.bob)
            await alice.connect()
            await bob.connect()
            subscribers = get_channel_layer().groups[f'chat_group_{self.group.pk}']
            self.assertEqual(len(subscribers), 2)

            await bob.disconnect()

            self.assertEqual(len(subscribers), 1)
            await alice.disconnect()
    ```

    With `group_discard()` there is 1 subscriber left, without it there are still 2 and the test turns red. Only `InMemoryChannelLayer` has the `groups` attribute, so the layer is set explicitly.

**2. History without `list()`.** What will the consumer see if `load_history()` returns `qs.values(...)` without `list()`? The `@database_sync_to_async` decorator is still there.

??? success "Solution"

    ```text
    SynchronousOnlyOperation: You cannot call this from an async context - use a thread or sync_to_async.
    ```

    A QuerySet is lazy: in the separate thread it was only created, and the SQL ran later in the `for msg in history` loop, which is already async code. `list()` runs the query where it is allowed and returns an ordinary list.

**3. A chat on two processes.** Without `REDIS_URL` the project uses `InMemoryChannelLayer`. Uvicorn was started with two processes: Alice got into the first, Bob into the second. Will he see her message?

??? success "Solution"

    No. Every process has its own layer object in its own memory. Two objects in one script show the same thing:

    ```python
    import asyncio

    from channels.layers import InMemoryChannelLayer


    async def main():
        first, second = InMemoryChannelLayer(), InMemoryChannelLayer()
        alice, bob = await first.new_channel(), await second.new_channel()
        await first.group_add('chat_group_7', alice)
        await second.group_add('chat_group_7', bob)

        await first.group_send('chat_group_7', {'type': 'chat.message', 'content': 'Hi'})

        print('alice:', await first.receive(alice))
        try:
            print('bob:', await asyncio.wait_for(second.receive(bob), 1))
        except asyncio.TimeoutError:
            print('bob: nothing')


    asyncio.run(main())
    ```

    ```text
    alice: {'type': 'chat.message', 'content': 'Hi'}
    bob: nothing
    ```

    There is no error: the message just does not arrive, and only for some people. So memory is enough for one process during development, and several processes need Redis, which is shared by all of them.

**4. A message with code.** Someone sent `<img src=x onerror="…">` to the chat. What happens if you remove `escapeHtml()` from `group_chat.js`? And if they send `<script>…</script>`?

??? success "Solution"

    The `onerror` code runs in the browser of everyone who has the chat open: the image fails to load and the browser starts the handler. That is exactly what happened in a check in Chromium.

    A `<script>` inserted through `innerHTML` is **not** executed by the browser. That makes it easy to believe no protection is needed: you tried the best-known example and nothing happened. Test with `onerror`.

    `escapeHtml()` turns the message into plain text, and the image is not even created:

    ```text
    &lt;img src=x onerror=&quot;…&quot;&gt;
    ```

    The database keeps the text as it was written. Escaping happens on output, because the rules differ for HTML, an email and a mobile app.

**5. Is WebSocket needed everywhere?** Reminders in the application are checked by `reminders.js`: once every 60 seconds it asks the server. Count the requests per second for 1000 open tabs. And what if the chat worked the same way, but every 2 seconds?

??? success "Solution"

    Reminders: 1000 / 60 ≈ 17 requests per second. The chat: 1000 / 2 = 500 requests per second, and almost all the answers would be "nothing new", while a message would still be up to two seconds late.

    Polling is simpler: an ordinary view, no Redis and no open connections. Use it when a minute of delay bothers nobody. You need WebSocket when an event has to appear at once or events come often.

## Summary { #summary }

| Concept | What to remember |
|---|---|
| ASGI | one process serves HTTP and WebSocket; `uvicorn notes_project.asgi:application` |
| `ProtocolTypeRouter` | `"http"` → Django, `"websocket"` → `AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(...)))` |
| Import order | `get_asgi_application()` before importing models / routing |
| `AuthMiddlewareStack` | reads `sessionid` from the handshake → `scope["user"]` |
| `GroupChatConsumer` | `connect` (membership check → `accept`, or `accept` + `close(code)`), `receive`, `chat_message`, `disconnect` |
| Channel layer | InMemory without `REDIS_URL` (one process), Redis with it (several processes) |
| `database_sync_to_async` | every ORM call from async code; return already evaluated data |
| Security | `403` on the handshake for a foreign `Origin`; anonymous / non-member / no group → `accept()` + close `4001` / `4003` / `4004`; membership again in `receive()`; `member.removed` / `group.deleted` close the socket (`4003` / `4004`); `escapeHtml()` in JS |
| Events from services | `transaction.on_commit()` + `async_to_sync(channel_layer.group_send)`; an error is only logged |
| nginx | `proxy_http_version 1.1` + `Upgrade` + `Connection` |
| Tests | `TransactionTestCase` + `WebsocketCommunicator`, `scope` by hand |

## Self-check { #self-check }

1. Why must `get_asgi_application()` be called before `from notes_project.routing import ...`?
2. What does the handshake return for a user who is not a member of the group, and at which stage does the consumer decide this?
3. Why do you need the Redis channel layer if the tests are green with InMemory too?
4. Why does `load_history` return `list(qs.values(...))`?
5. What does putting `daphne` first in `INSTALLED_APPS` give you?
6. How could a page on a foreign site read the chat on behalf of a user without `AllowedHostsOriginValidator`? Why does `SameSite=Lax` not stop it?
7. Why both the check in `receive()` and the `member.removed` event: isn't one of them enough?

??? success "Answers"

    1. `routing` imports `consumers`, and those import the models. Models can be imported only after `django.setup()`, which `get_asgi_application()` performs. Otherwise you get `AppRegistryNotReady`.
    2. `HTTP/1.1 101`, and right after it a close frame with code `4003` (checked for `demo_taras` → group 1). In `connect()`: `check_access()` returns `'not_member'` → `reject(4003)`, that is `accept()` and `close(code=4003)`; no history is sent.
    3. InMemory lives in the memory of a single process. In Docker / production several processes run (uvicorn workers, several containers), and a message from one has to reach the clients of another. Only a shared broker can do that.
    4. A QuerySet is lazy: without `list()` the SQL would run later, already in async code outside the `database_sync_to_async` thread → `SynchronousOnlyOperation`. On top of that, `values()` gives plain dictionaries instead of model instances.
    5. Daphne replaces the `runserver` command with an ASGI version that also serves WebSocket. The replacement works only if `daphne` comes before `django.contrib.staticfiles`, which also overrides `runserver`.
    6. The browser itself attaches the `sessionid` cookie to the WebSocket handshake, and the Same-Origin Policy and CORS do not apply to WebSocket. `AuthMiddlewareStack` sees a real session, the consumer sees a real member. `SameSite=Lax` compares the site (the registrable domain), so a handshake from a page on another subdomain of the same domain carries the cookie. Only an `Origin` check on the server protects against it.
    7. The event closes the socket right away; otherwise a removed user who stays silent would keep reading the chat. But the event can get lost (Redis unavailable, the error is only logged), so the check in `receive()` guarantees that a message cannot be written without membership.

## What's next { #next }

**Growth point.** The chat is alive while the window is open. But "Doctor's appointment at 10:00" must fire when nobody has opened the site. A view runs in answer to a request, a consumer in answer to a message. At 10:00 there is neither: who starts the code?

[Step 8. Celery and background tasks](../08_background_tasks/index.md): the Celery worker and Beat, reminders, a browser toast.

The theory for this step in the book: [Async and Realtime](../../09_async_and_realtime/README.md).
