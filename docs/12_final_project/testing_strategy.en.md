---
title: "Tests in a real Django project: structure, classes and CI"
description: "The tests of the application live in notes_app/tests/ and are split by layer: models, services, forms, pages, chat and browser."
---

# Tests in a real Django project: structure, classes and CI

**In short.** The tests of the application live in `notes_app/tests/` and are split by layer: models, services, forms, pages, chat and browser. The chat needs `TransactionTestCase`, for the rest `TestCase` is enough.

What you already have: a running application. What this page adds: **the testing strategy** — the test modules, base classes and CI.

The tests live in `notes_app/tests/`.

---

## Test modules

| File | Base class | What it tests |
|------|-------------|-----------|
| `test_models.py` | `TestCase` | constraints, `__str__`, deletion behavior (CASCADE/SET_NULL) |
| `test_services.py` | `TestCase` | create/update/delete operations, security (mass assignment of tags), business rules |
| `test_forms.py` | `TestCase` | validation, scoped querysets in form fields (Tag, Notebook for the current user) |
| `test_views.py` | `TestCase` | HTTP status codes, redirects, IDOR protection, `force_login` |
| `test_consumers.py` | `TransactionTestCase` | WebSocket connect, receive, disconnect, auth |
| `test_tasks.py` | `TestCase` | the reminder Celery task, email, repeats, the JSON endpoint |
| `test_selenium.py` | `StaticLiveServerTestCase` / `ChannelsLiveServerTestCase` | E2E browser flows through Chrome |

---

## Why `TransactionTestCase` for consumers

`TestCase` keeps each test in one unfinished transaction with autocommit turned off.
`database_sync_to_async` closes "old" connections before and after every query, and Django considers such a connection unusable. The test's transaction disappears with it: `InterfaceError: connection already closed`.

`TransactionTestCase` does not wrap the test in a transaction: the data is really saved, and `transaction.on_commit()` fires.

`setUp` in `TransactionTestCase` is **sync**, not async: Django test cases don't call `asyncSetUp` (that is a `unittest.IsolatedAsyncioTestCase` API), so data setup goes in a regular `setUp`, even when the tests themselves are `async def`.

---

## Running tests

### Unit, integration, and consumer tests

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_models \
  notes_app.tests.test_services \
  notes_app.tests.test_forms \
  notes_app.tests.test_views \
  notes_app.tests.test_consumers \
  -v 2
```

### Selenium E2E

```bash
docker compose up -d
docker compose exec web python manage.py test \
  notes_app.tests.test_selenium \
  -v 2
```

!!! warning "exec, not run"
    The Selenium container reaches the `web` container through the `web` network alias.  
    `docker compose run --rm web` creates a **separate** container without that alias.

### All tests (except Selenium)

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_models notes_app.tests.test_services \
  notes_app.tests.test_forms notes_app.tests.test_views \
  notes_app.tests.test_consumers notes_app.tests.test_tasks -v 2
```

---

## What is covered

| Topic | Where |
|------|----|
| Deletion behavior (CASCADE/SET_NULL) | `test_models.py` |
| IDOR: no access to someone else's note | `test_views.py`, `test_services.py` |
| Mass assignment: tag filtering by user | `test_services.py` |
| Form queryset scoping (Tag, Notebook) | `test_forms.py` |
| WebSocket auth (anonymous → close 4001, non-member → 4003, no such group → 4004) | `test_consumers.py` |
| WebSocket group membership check | `test_consumers.py` |
| E2E: login, create note, chat | `test_selenium.py` |

---

## CI

GitHub Actions: `.github/workflows/django-tests.yml`.

Watches: `notes_app/**`, `notes_project/**`.

Job 1 (unit+integration) → Job 2 (Selenium, only if Job 1 ✅).

---

**Next →** [Deployment](deployment.md) — the state of the deploy and what production still needs.
