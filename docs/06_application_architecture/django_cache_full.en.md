---
title: "Django caching with Redis: cache_page and invalidation"
description: "How to turn on the cache in Django: CACHES, Redis, cache_page and invalidation after changes. Why personal pages must not be cached, with tests."
---

# Django caching with Redis: cache_page and invalidation

**In short.** A cache keeps a ready result so that the same query does not run every time. Django turns it on with `CACHES` in the settings, and a server with several processes needs Redis. Do not put `@cache_page(60)` on personal pages: another user may see someone else's data.

**What you already have.** Dmytro's selectors read the notes, and every request runs the same SQL. While there are three users this is not a problem; here is how and when a cache helps, and how not to show his mother a stale shopping list.

> **Who it's for:** readers who already have a working application with selectors and services ([Services and Selectors](services_selectors_full.md)) and see the same heavy work repeated on every request.
>
> **The chapter's main question:** when a cache really helps, how to enable it in Django, and how not to serve stale data to users.
>
> **Prerequisites:** [Django ORM](../03_database_and_orm/django_orm_full.md), [Services and Selectors](services_selectors_full.md), [Request Lifecycle](../02_django_core/request_lifecycle.md).
> **Level:** Intermediate.
> **Related chapters:** [Redis and Channels](../tutorials/09_deployment/redis.md), [REST API: Django REST Framework](drf_rest_api_full.md).

!!! info "State of the code"
    Notes Chat App has **no cache configured**: `notes_project/settings.py` has no `CACHES`, so Django uses the default `LocMemCache`, and no view or selector calls it. The project already has Redis, but it is busy with other things: DB 0 is the Channels channel layer, DB 1 is Celery. The code below is a **separate minimal project** (Django 5.2, SQLite); its tests were run, and the output is from a real run. How to add the same thing to Notes Chat App is in the section ["Where a cache fits in Notes Chat App"](#notes-chat-app).

---

## What problem the topic solves { #problem }

The dashboard shows "you have 42 notes, 3 pinned". To get these numbers, the selector runs two `COUNT(*)` queries in the database. The user opens the dashboard twenty times a day and changes notes twice. Eighteen times out of twenty the database computes the same thing and gets the same answer.

While there are ten users, nobody notices. When there are ten thousand, and the query is not two `COUNT`s but a report with a `JOIN` across five tables, the database becomes the bottleneck.

A **cache** is a place where you put an already computed answer so that next time you take it from there instead of computing it again. The price is that the data in the cache can become **stale**: the database already has 43 notes, but the cache still remembers 42.

> Caching is always a trade: less work on every request in exchange for the risk of showing an old answer. All the complexity of caching is in how you manage that risk.

---

## Mental model { #mental-model }

A cache is a **dictionary with an expiry date**, shared by the whole application:

```text
key                     value                       lives until
"notes:stats:7"    →    {"total": 42, "pinned": 3}  12:05:00
"views.status..."  →    a ready HTTP response        12:01:00
```

Every read is one of two situations:

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    R["selector: get_note_stats(user)"] --> Q{"key is in the cache<br>and not expired?"}
    Q -- "yes (cache hit)" --> H["return the cached value<br>0 DB queries"]
    Q -- "no (cache miss)" --> DB["compute in the DB"]
    DB --> S["put into the cache for N seconds"]
    S --> RET["return the value"]

    class R step
    class Q decision
    class H success
    class DB,S,RET warning
```

Three questions you must answer for every cached value:

| Question | Example answer |
|---|---|
| **What** do we cache, and what is the **key**? | the note counters; the key `notes:stats:<user_id>`, so each user has their own |
| **How long** does the value live (TTL)? | 5 minutes: longer means stale numbers more often, shorter means less benefit |
| **Who deletes it, and when**? | `services.create_note` after creating a note |

---

## Caching levels in Django { #levels }

Django offers caching at four levels, from the coarsest to the most precise:

| Level | How | What is cached | When it fits |
|---|---|---|---|
| The whole site | `UpdateCacheMiddleware` + `FetchFromCacheMiddleware` | every GET response | a public site without login; almost never for an application with users |
| One view | `@cache_page(60)` | the view's ready HTTP response | a page that is the same for everyone: a public status, a landing page, RSS |
| A template fragment | `{% cache 300 sidebar request.user.pk %}` | a piece of HTML | a heavy block on a page that is personal as a whole |
| The low-level API | `cache.get` / `cache.set` / `cache.get_or_set` | any Python value | a selector result, an external API response, a computation |

For an application where every user sees their own data, the most useful one is the **low-level API in selectors**: you choose the key (with `user_id`), the lifetime and the moment of deletion yourself.

---

## Settings: `CACHES` { #settings }

The cache is enabled in `settings.py`. If `CACHES` is not set, Django uses `LocMemCache`:

```python
# settings.py — так поводиться Django без CACHES
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "api-demo",
    }
}
```

The main backends:

| Backend | Where the data lives | Shared by several processes? | What for |
|---|---|---|---|
| `locmem.LocMemCache` | the memory of **one** process | no | development, tests |
| `redis.RedisCache` (built in since Django 4.0) | Redis | yes | production |
| `memcached.PyMemcacheCache` | Memcached | yes | production, if you already have Memcached |
| `db.DatabaseCache` | a DB table | yes | when there is neither Redis nor Memcached |
| `filebased.FileBasedCache` | files on disk | yes, on one server | rarely |
| `dummy.DummyCache` | nowhere | — | turn the cache off without changing the code |

!!! warning "LocMemCache in production"
    Uvicorn with `--workers 4` is four processes, and each has **its own** `LocMemCache`. A service in process 1 deletes a key, and process 3 keeps serving the old value. Several processes need a shared cache: Redis.

A Redis cache for a project where Redis is already used by Channels (DB 0) and Celery (DB 1) goes into a separate database, so that `cache.clear()` does not wipe the queues:

```python
# settings.py — Redis як кеш, окрема DB 2
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": "redis://redis:6379/2",
        "TIMEOUT": 300,               # TTL за замовчуванням, секунд
        "KEY_PREFIX": "notes",        # префікс до кожного ключа
    }
}
```

The built-in `RedisCache` needs the `redis` package (in Notes Chat App it is already installed as a dependency of `channels-redis` and `celery[redis]`).

---

## A minimal standalone example { #example }

The `api_project` project with one app, `notes`: a `Note(user, title, is_pinned)` model, a selector and a service, as in Notes Chat App.

### A selector with a cache

```python
# notes/selectors.py
from django.core.cache import cache

from .models import Note

STATS_TIMEOUT = 300  # 5 хвилин


def stats_key(user_id):
    return f"notes:stats:{user_id}"


def get_note_stats(user):
    """Лічильники для дашборду. Перший виклик — запит у БД, далі — кеш."""
    def compute():
        notes = Note.objects.filter(user=user)
        return {"total": notes.count(), "pinned": notes.filter(is_pinned=True).count()}

    return cache.get_or_set(stats_key(user.pk), compute, STATS_TIMEOUT)
```

- `cache.get_or_set(key, default, timeout)`: if the key exists, it returns the value; if not, it calls `compute()`, puts the result into the cache and returns it.
- The key contains `user.pk`: without it, all users would see the counters of whoever opened the dashboard first. That is not just a bug but a **data leak**.
- The key function `stats_key()` is separate because the service needs the same key.

### The service deletes the stale key

```python
# notes/services.py
from django.core.cache import cache

from .models import Note
from .selectors import stats_key


def create_note(*, user, title, is_pinned=False):
    note = Note.objects.create(user=user, title=title, is_pinned=is_pinned)
    cache.delete(stats_key(user.pk))  # дані змінились → старі лічильники більше не правда
    return note
```

This is the main rule: **whoever changes the data deletes the cache that depends on it.** It does not update it, it deletes it: the next read computes the fresh value itself. That is why the cache lives next to selectors/services and not in views: all changes already go through services, so there is one place for `cache.delete`.

### Caching a whole view response

```python
# notes/views.py
from django.http import JsonResponse
from django.views.decorators.cache import cache_page

from .models import Note


@cache_page(60)
def public_status(request):
    """Публічна сторінка, однакова для всіх: кешуємо цілу відповідь на 60 с."""
    return JsonResponse({"notes_total": Note.objects.count()})
```

`@cache_page` builds the key from the URL and the request headers. Deleting it by hand is awkward, so here we rely on the TTL only: for 60 seconds the page may show an old number.

### Tests: proving the cache works

```python
# notes/tests.py
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from . import selectors, services


class CacheTests(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user("alice", password="x")
        services.create_note(user=self.alice, title="перша")

    def test_second_call_hits_cache(self):
        with self.assertNumQueries(2):
            selectors.get_note_stats(self.alice)
        with self.assertNumQueries(0):
            self.assertEqual(selectors.get_note_stats(self.alice), {"total": 1, "pinned": 0})

    def test_service_invalidates(self):
        selectors.get_note_stats(self.alice)
        services.create_note(user=self.alice, title="друга", is_pinned=True)
        self.assertEqual(selectors.get_note_stats(self.alice), {"total": 2, "pinned": 1})

    def test_cache_page_serves_stale_response(self):
        first = self.client.get("/status/").json()
        services.create_note(user=self.alice, title="третя")
        second = self.client.get("/status/").json()
        self.assertEqual(first, second)  # 60 с бачимо стару відповідь — це ціна кешу
```

`assertNumQueries(0)` is the most convincing proof: the second selector call did not reach the database. `cache.clear()` in `setUp` is mandatory: unlike the test DB, the cache is **not rolled back** between tests.

```text
$ python manage.py test notes.tests.CacheTests -v 2
test_cache_page_serves_stale_response (notes.tests.CacheTests.test_cache_page_serves_stale_response) ... ok
test_second_call_hits_cache (notes.tests.CacheTests.test_second_call_hits_cache) ... ok
test_service_invalidates (notes.tests.CacheTests.test_service_invalidates) ... ok
```

These tests together with the JWT tests from the chapter [JWT and API tokens](../07_auth_and_security/jwt_tokens_full.md) are one run: `Ran 8 tests ... OK` (Django 5.2.20, DRF 3.18.3, SQLite).

---

## Story: Taras sees Olena's account { #story-levels }

The counter cache works, and Dmytro gets a taste for it: "Why not cache the whole site?" The documentation offers two ready-made middleware for that. He adds them to `MIDDLEWARE`, the one that reads first and the one that writes last, because that sounds logical. He opens a page twice: the second time the view does not run. It works!

In the evening Taras writes:

"I opened my account page and it says 'Account: olena'. Am I your mum now?"

To find out what happened, Dmytro builds a tiny project (Django 5.2.20, redis-py 8.2.1, Redis 7) and goes through every cache level in turn. The outputs below come from his runs, with the printed labels translated into English.

### The whole site: why the writer comes first { #middleware-order }

```python
# settings.py — the correct order
MIDDLEWARE = [
    "django.middleware.cache.UpdateCacheMiddleware",      # first: WRITES to the cache
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.cache.FetchFromCacheMiddleware",   # last: READS from the cache
]
CACHE_MIDDLEWARE_SECONDS = 300
CACHE_MIDDLEWARE_KEY_PREFIX = "pages"
```

Recall the [request lifecycle](../02_django_core/request_lifecycle.md): a request travels down the list, and the response comes back up. So `UpdateCacheMiddleware`, first in the list, sees the response **last**, once the other middleware have added their headers.

```mermaid
sequenceDiagram
    participant C as Client
    participant U as UpdateCache
    participant S as Session
    participant F as FetchFromCache
    participant V as view
    C->>U: GET /me/ (Olena)
    U->>S: request
    S->>F: request
    F->>V: not in the cache (MISS)
    V-->>F: "Account: olena"
    F-->>S: response
    S-->>U: + Vary: Cookie
    U-->>C: store separately for this cookie and return
```

??? question "Think: which header does `UpdateCacheMiddleware` see when it is first, and miss when it is last?"
    `Vary: Cookie`. `SessionMiddleware` adds it when the view has touched the session. To a cache it means "this response depends on the cookie, keep a separate copy for each one". Whoever writes to the cache before `SessionMiddleware` does not know that and stores one copy for everybody.

Dmytro runs both orders. Olena opens `/me/`, then Taras does:

```text
== correct: Update first, Fetch last
  GET /me/ olena
    view runs
    Account: olena | Vary: Cookie
  GET /me/ taras
    view runs
    Account: taras | Vary: Cookie

== reversed: Fetch first, Update last
  GET /me/ olena
    view runs
    Account: olena | Vary: Cookie
  GET /me/ taras
    Account: olena | Vary: None
```

There is Taras's message: the view never even ran for him. On a public page both orders behaved the same, which is why opening it twice revealed nothing.

### One view: `@cache_page` is an ordinary decorator { #cache-page-decorator }

"Fine, just one view then," Dmytro decides. `@cache_page(60)` is not magic, just a Python decorator:

```python
@cache_page(60)
def public_status(request): ...

# the same thing:
public_status = cache_page(60)(public_status)
```

??? question "Think: if `@login_required` is on the outside, is it safe to cache a personal page under it?"
    No. `login_required` checks **whether** you are logged in; the cache does not know **who** you are. Both decorator orders leak in the same way:

    ```text
    == cache_page outside login_required
       olena
        view runs
       -> Account: olena
       taras
       -> Account: olena

    == login_required outside cache_page
       olena
        view runs
       -> Account: olena
       taras
       -> Account: olena
    ```

    `SessionMiddleware` adds `Vary: Cookie` **after** the decorator has finished, so `cache_page` never sees it.

You can mention the cookie yourself, with `@vary_on_cookie` under `@cache_page`:

```python
@login_required
@cache_page(60)
@vary_on_cookie
def me(request): ...
```

```text
== + vary_on_cookie
   olena
    view runs
   -> Account: olena
   taras
    view runs
   -> Account: taras
```

No leak. But such a page is hard to clear by hand, and one forgotten line shows other people's data again. For personal content the next two levels are a better fit.

### A template fragment: the key is visible in the tag { #template-fragment }

On Olena's account page only the statistics block is expensive, so that is what we cache:

```django
{% load cache %}
<h1>My account</h1>

{% cache 300 user_statistics request.user.pk %}
    <p>Number of notes: {{ count }}</p>
{% endcache %}
```

300 is the lifetime, `user_statistics` is the fragment name, and the remaining arguments make the key unique. Three renders: user 1 with `count=42`, the same user with `count=43`, user 2 with `count=7`. The first number is the part outside the cache:

```text
1|42 2|42 3|7
```

The second render showed the old 42, while user 2 got their own 7. A service can delete the fragment by the same name:

```python
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key

cache.delete(make_template_fragment_key("user_statistics", [user.pk]))
```

After the deletion the same template showed `43`.

!!! note "A cached fragment does not cancel the query"
    If the view computed `count` and passed it to the template, the database has already done the work: only the rendering was saved. To save the query too, pass a lazy QuerySet or a function that the template calls inside `{% cache %}`, or cache in the selector.

### Data: Cache-Aside and `on_commit` { #on-commit }

What `get_note_stats` does [above](#example) has a name, **Cache-Aside**: ask the cache first; if the value is missing, compute it and store it. One weak spot remains: when exactly to delete the key.

??? question "Think: inside a transaction a service changed a note and deleted the key, but `COMMIT` has not happened yet. At that moment another request opens the account page. What ends up in the cache?"
    The old value. The other request cannot see uncommitted changes: it computes the old numbers and puts them into the freshly emptied cache. Then `COMMIT` happens, and the old numbers live until the TTL runs out.

`transaction.on_commit` postpones the deletion until a successful `COMMIT`:

```python
from django.db import transaction


@transaction.atomic
def create_note(*, user, title, is_pinned=False):
    note = Note.objects.create(user=user, title=title, is_pinned=is_pinned)
    transaction.on_commit(lambda: cache.delete(stats_key(user.pk)))
    return note
```

```text
immediately, before commit: None
immediately, after commit: None
on_commit, before commit: old
on_commit, after commit: None
rollback: old
```

The last line is right too: the transaction was rolled back, the data did not change, so there is nothing to delete. Outside a transaction `on_commit` runs the function at once.

!!! warning "Tests"
    `TestCase` wraps each test in a transaction that is never committed, so `on_commit` stays silent. Wrap the service call in `with self.captureOnCommitCallbacks(execute=True):`.

### Sessions can live in Redis too { #cached-sessions }

Every request from a logged-in user reads their session from the `django_session` table. One line in `settings.py` removes that `SELECT`:

```python
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
```

`cached_db` writes the session to both the database and the cache, and reads from the cache first. Dmytro checks which tables `GET /me/` touches:

```text
cache is warm: ['auth_user']
after cache.clear(): ['django_session', 'auth_user']
once more: ['auth_user']
```

After `cache.clear()` nobody was logged out: the session was read from the database and cached again. With `backends.cache` (cache only) clearing it would have logged everyone out.

### One interface, different stores { #cache-abstraction }

The middleware, the decorator, the tag and the selector all talk to the same `django.core.cache`, and it talks to whichever backend `CACHES` names:

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    M["middleware"] --> API["Django Cache API"]
    D["@cache_page"] --> API
    T["{% cache %}"] --> API
    S["selector, service"] --> API
    API --> R["Redis"]
    API --> MC["Memcached"]
    API --> L["process memory"]
    class M,D,T,S step
    class API success
    class R,MC,L step
```

Redis is the store, the Cache API is the abstraction, and middleware and decorators are ways to apply it. That is why Dmytro can write code against `LocMemCache` and switch to Redis on the server without touching the selectors.

| Idea | Where it is here |
|---|---|
| Decorator | `cache_page(60)(view)` adds behaviour without changing the view |
| Chain of Responsibility | `FetchFromCacheMiddleware` can answer by itself and stop the request |
| Strategy | the backend is chosen in `CACHES`, the code stays the same |
| Dependency Inversion | the selector depends on `cache`, not on a Redis client |

> **Rule.** Public and identical for everyone: `@cache_page`. Personal: a key with `user_id` in a selector, or a fragment with `request.user.pk`. The whole site: only with `UpdateCache` first and `FetchFromCache` last, and test it with **two different users**, not with two page refreshes.

---

## Where a cache fits in Notes Chat App { #notes-chat-app }

The candidates are places with many identical reads and rare changes:

| Place | What to cache | Key | Who deletes it |
|---|---|---|---|
| the dashboard counters | the dict of numbers from the selector | `notes:stats:<user_id>` | the services that create, delete, archive and pin notes |
| the user's tag list in forms | `list(...values("id", "name"))` | `notes:tags:<user_id>` | the services that create and delete tags |
| a public page without login | the whole response | `@cache_page` | the TTL only |

What **not** to cache:

- **Chat messages**: they already travel over WebSocket in real time; a cache would only add delay.
- **Reminders for toasts** (`/reminders/check/`): Celery changes `is_sent` without the HTML part's services, so it is easy to forget to delete the key, and the toast would show twice.
- **A single note**: `get_note_detail` is already one primary-key query; a cache would not speed it up but would complicate the access check.

The order for adding a cache to the project:

1. `CACHES` with `RedisCache` on DB 2 (see [Settings](#settings)); in a local run without `REDIS_URL`, `LocMemCache`, just as the channel layer falls back to `InMemoryChannelLayer`.
2. The key and `cache.get_or_set` go into the selector.
3. `cache.delete` goes into **every** service that changes this data.
4. A test with `assertNumQueries(0)` and a test that the value is fresh after the service.

---

## Common mistakes { #mistakes }

### 1. A key without `user_id`

```python
cache.get_or_set("notes:stats", compute, 300)   # ❌ одне значення на всіх
```

The first user fills the cache, and everyone else sees **their** numbers for five minutes. For personal data, the key always contains the owner's identifier.

### 2. `@cache_page` on a personal page

`@cache_page` on a `dashboard` with `@login_required` caches the first user's page and shows it to others ([proven by a run](#cache-page-decorator)). Personal pages are cached in fragments with `request.user.pk` in the key, or through the low-level API.

### 3. Forgot to delete the key in one of the services

Creating deletes the cache, but archiving does not. The counter "gets stuck" until the TTL ends. That is why one function (`stats_key`) builds the key, and searching the code for `stats_key(` shows every place where it must be.

### 4. `LocMemCache` with several workers

Locally everything works; in Docker with `--workers 4` the data is "sometimes fresh, sometimes old", depending on which process answered. See [the warning above](#settings).

### 5. Caching a lazy QuerySet

`cache.set(key, Note.objects.filter(user=user))` serializes the QuerySet with all the model objects: slow and fragile when the model changes. Cache simple data: `list(qs.values(...))`, dicts, numbers.

### 6. Tests that "sometimes fail, sometimes don't"

The cache is not reset between tests like the DB is. Without `cache.clear()` in `setUp`, a test sees a value put there by the previous test.

---

## Debugging { #debugging }

```python
>>> from django.core.cache import cache
>>> cache.get("notes:stats:1")          # що зараз у кеші
>>> cache.delete("notes:stats:1")       # видалити один ключ
>>> cache.clear()                        # видалити все в цьому кеші
```

- **Django Debug Toolbar** (already enabled in Notes Chat App) has a **Cache** panel: how many cache calls, hit or miss, which keys.
- `redis-cli -n 2 KEYS 'notes:*'` shows the keys in Redis (locally only; in production `KEYS` blocks Redis, use `SCAN` there).
- If the data is "stale", start with `cache.clear()`. If the problem disappears, look for a service that does not delete the key.

---

## Security implications { #security }

- **The key decides who sees the value.** A mistake in the key is a leak of someone else's data, not just a bug. Personal values only with `user_id` in the key.
- **Permissions are checked before the cache, not instead of it.** The selector first limits the data to the user, then caches the result for that user specifically.
- **Redis without a password on the network**: anyone who can reach it can read the cache. Redis in Docker Compose does not publish its port to the outside, and it should stay that way.

---

## Performance implications { #performance }

- **Measure first.** A cache on a query that takes 2 ms adds complexity with no benefit. Debug Toolbar shows which queries are really slow.
- **Optimize queries first.** N+1 is cured with `select_related`/`prefetch_related`, not with a cache ([Indexes](../03_database_and_orm/indexing_deep_full.md), [Django ORM](../03_database_and_orm/django_orm_full.md)).
- **Cache stampede.** A popular key expires, and a hundred requests compute it in the DB at the same time. For most learning and small projects this is not a problem; the fix is a longer TTL and background refresh through Celery.

---

## Review questions { #questions }

1. How is `cache.get_or_set` different from the pair `cache.get` + `cache.set`?
2. Why does the counters key contain `user.pk`? What happens without it?
3. Why is the cache deleted in the service and not in the view?
4. Why is `LocMemCache` unsuitable for Uvicorn with several workers?
5. When does `@cache_page` fit, and when doesn't it?
6. Why is `cache.clear()` needed in the tests' `setUp`?
7. Why should the Notes Chat App cache use a separate Redis database?

??? success "Answers"

    1. Same meaning, but in one call: it returns the value, and if it is missing, computes it, puts it in the cache and returns it. Less code and less chance to forget `set`.
    2. The cache is shared by the whole application. Without `user.pk` in the key, all users would get the value of whoever filled the cache first: a data leak.
    3. All data changes go through services, so there is one place for deletion. There are different views (HTML, API, admin), and any of them could forget.
    4. Each process has its own `LocMemCache`: deleting a key in one process does not delete it in the others.
    5. When the response is the same for everyone and staleness up to the TTL is acceptable. Not for personal pages.
    6. The cache is not rolled back between tests like the test DB; a value from the previous test will break the next one.
    7. DB 0 is used by Channels, DB 1 by Celery. `cache.clear()` in a shared database would delete the queues and channel groups.

---

## What to read next { #next }

- [Services and Selectors](services_selectors_full.md): where reads and changes live, and therefore the cache and its deletion.
- [Redis and Channels](../tutorials/09_deployment/redis.md): how Redis already works in the project.
- [JWT and API tokens](../07_auth_and_security/jwt_tokens_full.md): the second part of the same minimal project.
- Documentation: [Django's cache framework](https://docs.djangoproject.com/en/5.2/topics/cache/).

---

**Next →** [Django Ninja](django_ninja_templates_full.md) — the last chapter of the part: an alternative to DRF for APIs on Django, and HTML responses through the same layer.
