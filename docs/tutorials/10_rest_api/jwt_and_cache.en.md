---
title: "JWT and caching for a Django API: when you need them"
description: "A mobile application has no session cookie, so JWT suits it: a token is added to every request. A cache is needed when the database keeps computing the same thing."
---

# JWT and caching for a Django API: when you need them

**In short.** A mobile application has no session cookie, so JWT suits it: a token is added to every request. A cache is needed when the database keeps computing the same thing. The notes application has neither yet: these are two exercises with links to full examples.

The API works. The next two problems appear as soon as people start using it for real. The Notes Chat App code has **neither JWT nor a cache**: these are two exercises, and for each one the book has a full chapter with a verified minimal example.

---

## Problem 1: a mobile app has no session { #jwt }

`SessionAuthentication` relies on the `sessionid` cookie that the browser gets after `/accounts/login/`. A mobile app or a bot has neither a browser nor a login form. They need to pass "it's me" in a header:

```text
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

The solution is **JWT** through the `djangorestframework-simplejwt` package: `POST /api/token/` with a username and password returns a pair of tokens, `access` + `refresh`, and then the client sends `access` in the header.

What changes in Notes Chat App:

| File | Change |
|---|---|
| `requirements.txt` | `djangorestframework-simplejwt` |
| `notes_project/settings.py` | `"rest_framework_simplejwt"` in `INSTALLED_APPS`; `JWTAuthentication` **first** in `DEFAULT_AUTHENTICATION_CLASSES`, `SessionAuthentication` second; a `SIMPLE_JWT` block |
| `notes_project/urls.py` | `api/token/` and `api/token/refresh/` |
| `notes_app/api.py` | **nothing**: `request.user` is the same |
| `notes_app/tests/test_api.py` | `test_login_required` expects `401` instead of `403` |

The WebSocket chat stays on the session: a browser WebSocket cannot send an `Authorization` header.

**Chapter:** [JWT and API tokens](../../07_auth_and_security/jwt_tokens_full.md): session vs token, the structure of a JWT, access and refresh, a real `curl` session, tests, blacklist and logout, security.

---

## Problem 2: the database computes the same thing again and again { #cache }

The mobile app refreshes its screen every few seconds. Every request runs the same selectors and the same PostgreSQL queries, even though the notes changed twice a day.

The solution is the **Django cache**: the computed value is put into Redis under a key containing `user_id` and read from there until it gets stale. The main rule: **whoever changes the data (the service) deletes the cache**.

What changes in Notes Chat App:

| File | Change |
|---|---|
| `notes_project/settings.py` | `CACHES` with `django.core.cache.backends.redis.RedisCache` on a separate Redis database (DB 0 is Channels, DB 1 is Celery) |
| `notes_app/selectors.py` | `cache.get_or_set(key, compute, timeout)` for heavy reads; the key contains `user.pk` |
| `notes_app/services.py` | `cache.delete(key)` in every service that changes this data |
| tests | `cache.clear()` in `setUp`, `assertNumQueries(0)` for the repeated read |

**Chapter:** [Caching in Django](../../06_application_architecture/django_cache_full.md): cache levels, backends, `get_or_set` and deletion, what to cache in Notes Chat App and what not, common mistakes.

---

**Next:** [Checkpoint](checkpoint.md).
