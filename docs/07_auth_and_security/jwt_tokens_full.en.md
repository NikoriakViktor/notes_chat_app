---
title: "Django REST Framework JWT authentication: working example"
description: "A JWT is a signed token for using an API without a cookie. How to add simplejwt to Django REST Framework: access, refresh, curl requests and tests."
---

# Django REST Framework JWT authentication: working example

**In short.** A JWT is a signed token that lets a mobile app use an API without a cookie. In Django REST Framework, `djangorestframework-simplejwt` adds it: the client gets a short access token and a long refresh token and sends `Authorization: Bearer` with every request.

What you already have: sessions and permissions for the browser. What this page adds: **a token instead of a cookie**, for clients without a browser, such as Taras's mobile app. CSRF and XSS are only mentioned here; [Security Architecture](django_security_architecture_full.md) and [Security Foundations](security_foundations_full.md), later in this part, explain these attacks.

> **Who it's for:** readers who already have a DRF REST API ([REST API: Django REST Framework](../06_application_architecture/drf_rest_api_full.md)) with session login and want to open it to a mobile app, a bot or a frontend on another domain.
>
> **The chapter's main question:** how a token differs from a session, how a JWT is built, and how to connect it to DRF through `djangorestframework-simplejwt`.
>
> **Prerequisites:** [Authentication](auth_basics_full.md), [Sessions](sessions_flow_full.md), [REST API: Django REST Framework](../06_application_architecture/drf_rest_api_full.md).
> **Level:** Intermediate → Advanced.
> **Related chapters:** [Permissions](permissions_full.md), [OWASP Top 10](owasp_top_10_full.md), [Django security architecture](django_security_architecture_full.md).

!!! info "State of the code"
    Notes Chat App has **no JWT**: the API in `notes_app/api.py` uses `SessionAuthentication`, the same login as the HTML part (`REST_FRAMEWORK` in `notes_project/settings.py`), and `djangorestframework-simplejwt` is not in `requirements.txt`. The code and output below come from a **separate minimal project** (Django 5.2.20, DRF 3.18.3, djangorestframework-simplejwt 5.5.1, SQLite): the tests and `curl` really were run. How to connect JWT to Notes Chat App is in the section ["JWT in Notes Chat App"](#notes-chat-app).

---

## What problem the topic solves { #problem }

The Notes Chat App API lets in whoever logged in through `/accounts/login/`: the browser gets the `sessionid` cookie and sends it with every request by itself, plus a CSRF token for `POST`. For pages on the same domain this is ideal.

Now other clients come to the API:

- **a mobile app**: it has no browser, no cookies and no Django login form;
- **a Telegram bot or a script**: parsing an HTML form and CSRF is awkward for them;
- **a frontend on another domain** (`app.example.com` → `api.example.com`): cross-domain cookies are restricted by browser policies.

All of them need a way to say "it's me" **in the request itself**, without cookies: the `Authorization` header. What is sent in it is a **token**.

---

## Mental model { #mental-model }

**A session is a cloakroom ticket.** The server keeps a list: "ticket 7 → Alice's coat". Nothing is written on the ticket; to find out whose it is, the server looks it up in the list every time (the `django_session` table).

**A JWT is an ID card with a stamp.** It says "Alice, valid until 12:15" and carries a stamp that only the server can make (a signature with the `SECRET_KEY`). You can check the ID without any list: it is enough to check the stamp and the expiry.

| | Session (`sessionid` cookie) | JWT (`Authorization: Bearer ...` header) |
|---|---|---|
| Where the state is stored | on the server, in `django_session` | in the token itself |
| How it is checked | a query to the session store | checking the signature and `exp`, no DB |
| How it is sent | the browser sends the cookie by itself | the client adds the header itself |
| CSRF | protection needed | not needed: the browser does not add the header by itself |
| Log out / revoke | delete the session, takes effect at once | the token is valid until `exp`; revoking needs a blacklist |
| Who it suits | a browser on the same domain | mobile apps, bots, third-party clients, other domains |

Because a JWT cannot be revoked instantly, there are **two** tokens:

- **access**: short-lived (15 minutes here), sent with every request;
- **refresh**: long-lived (7 days here), sent only to `/api/token/refresh/` to get a new access token.

If an access token is stolen, the attacker has 15 minutes. The refresh token is sent rarely and only to one address, so it is easier to protect.

```mermaid
sequenceDiagram
    participant C as Client (mobile)
    participant T as /api/token/
    participant A as /api/notes/
    participant R as /api/token/refresh/

    C->>T: POST username + password
    T-->>C: 200 {access, refresh}
    C->>A: GET + Authorization: Bearer access
    A-->>C: 200 [notes]
    Note over C,A: 15 minutes passed, access expired
    C->>A: GET + Bearer access
    A-->>C: 401 token_not_valid
    C->>R: POST {refresh}
    R-->>C: 200 {access}
    C->>A: GET + Bearer new access
    A-->>C: 200 [notes]
```

---

## How a JWT is built { #anatomy }

A JWT is three Base64URL parts separated by dots: `header.payload.signature`.

```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9      ← header:  {"alg": "HS256", "typ": "JWT"}
.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhw...  ← payload: data (claims)
.617t-j3az9bCD_csIPEuh82pwJgmjwZK6Fxkg... ← signature: HMAC-SHA256(header.payload, SECRET_KEY)
```

The payload of a real access token from the example below, decoded:

```text
{'token_type': 'access', 'exp': 1796430892, 'iat': 1796429992, 'jti': 'b365f8bbadbf4a7996bc1db9d30445d7', 'user_id': '1'}
```

| Claim | What it means |
|---|---|
| `token_type` | `access` or `refresh`: simplejwt will not accept a refresh token instead of an access token |
| `exp` | when it expires (Unix time); `exp - iat = 900` s = 15 minutes |
| `iat` | when it was issued |
| `jti` | the token's unique id: the blacklist works by it |
| `user_id` | whose token it is; DRF uses it to find `request.user` |

!!! warning "The payload is not encrypted"
    Anyone can decode it, as we just did. The signature only guarantees that **nobody changed** the payload. Don't put passwords, emails or roles into a JWT "for convenience".

---

## A minimal standalone example { #example }

The same `api_project` project as in the chapter [Caching in Django](../06_application_architecture/django_cache_full.md): a `Note(user, title, is_pinned)` model.

### Installation and settings

```bash
pip install djangorestframework-simplejwt
```

```python
# api_project/settings.py
from datetime import timedelta

INSTALLED_APPS += ["rest_framework", "rest_framework_simplejwt", "notes"]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
}
```

- `JWTAuthentication` **first**: then a request without credentials gets `401` with the header `WWW-Authenticate: Bearer realm="api"`, not `403` (see "Expect `401`, get `403`" in the [DRF chapter](../06_application_architecture/drf_rest_api_full.md)).
- `SessionAuthentication` stays: the Browsable API and the admin keep working through the browser login.
- `"rest_framework_simplejwt"` in `INSTALLED_APPS` is needed for message translations and, later, for the blacklist.

### Token routes

```python
# api_project/urls.py
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from notes import views

urlpatterns = [
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/notes/", views.notes),
    path("api/stats/", views.stats),
    path("status/", views.public_status),
]
```

The API views themselves **do not change**: `request.user` is the same for them wherever it comes from, the session or the token.

```python
# notes/views.py (фрагмент)
@api_view(["GET", "POST"])
def notes(request):
    if request.method == "POST":
        data = NoteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        note = services.create_note(user=request.user, **data.validated_data)
        return Response(NoteSerializer(note).data, status=201)
    qs = Note.objects.filter(user=request.user)
    return Response(NoteSerializer(qs, many=True).data)
```

### A session with `curl`

The server is `python manage.py runserver 8765`, the user is `alice` with the password `pass-alice`. The tokens are shortened with `…`.

Without a token:

```text
$ curl -i http://127.0.0.1:8765/api/notes/
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer realm="api"
{"detail":"Authentication credentials were not provided."}
```

Get a pair of tokens:

```text
$ curl -X POST http://127.0.0.1:8765/api/token/ \
       -H 'Content-Type: application/json' \
       -d '{"username":"alice","password":"pass-alice"}'
{"refresh":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIs…","access":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwi…"}
```

Create and read notes with the access token:

```text
$ curl -i -X POST http://127.0.0.1:8765/api/notes/ \
       -H "Authorization: Bearer $ACCESS" \
       -H 'Content-Type: application/json' -d '{"title":"Купити хліб"}'
HTTP/1.1 201 Created
{"id":1,"title":"Купити хліб","is_pinned":false}

$ curl -i http://127.0.0.1:8765/api/notes/ -H "Authorization: Bearer $ACCESS"
HTTP/1.1 200 OK
[{"id":1,"title":"Купити хліб","is_pinned":false}]
```

Refresh the access token with the refresh token:

```text
$ curl -X POST http://127.0.0.1:8765/api/token/refresh/ \
       -H 'Content-Type: application/json' -d "{\"refresh\":\"$REFRESH\"}"
{"access":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tl…"}
```

A forged or corrupted token:

```text
$ curl -i http://127.0.0.1:8765/api/notes/ -H "Authorization: Bearer abc"
HTTP/1.1 401 Unauthorized
{"detail":"Given token not valid for any token type","code":"token_not_valid","messages":[{"token_class":"AccessToken","token_type":"access","message":"Token is invalid"}]}
```

### Tests

`APIClient.credentials()` adds a header to all subsequent requests of the test client:

```python
# notes/tests.py
from django.contrib.auth.models import User
from rest_framework.test import APITestCase


class JwtTests(APITestCase):
    def setUp(self):
        User.objects.create_user("alice", password="pass-alice")

    def login(self):
        r = self.client.post("/api/token/", {"username": "alice", "password": "pass-alice"}, format="json")
        self.assertEqual(r.status_code, 200)
        return r.data

    def test_no_token_401(self):
        r = self.client.get("/api/notes/")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r["WWW-Authenticate"], 'Bearer realm="api"')

    def test_wrong_password_401(self):
        r = self.client.post("/api/token/", {"username": "alice", "password": "nope"}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_bearer_token_gives_access(self):
        tokens = self.login()
        self.assertEqual(set(tokens), {"access", "refresh"})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get("/api/notes/").status_code, 200)

    def test_refresh_gives_new_access(self):
        tokens = self.login()
        r = self.client.post("/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)

    def test_garbage_token_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-jwt")
        self.assertEqual(self.client.get("/api/notes/").status_code, 401)
```

```text
$ python manage.py test -v 2
test_cache_page_serves_stale_response (notes.tests.CacheTests.test_cache_page_serves_stale_response) ... ok
test_second_call_hits_cache (notes.tests.CacheTests.test_second_call_hits_cache) ... ok
test_service_invalidates (notes.tests.CacheTests.test_service_invalidates) ... ok
test_bearer_token_gives_access (notes.tests.JwtTests.test_bearer_token_gives_access) ... ok
test_garbage_token_401 (notes.tests.JwtTests.test_garbage_token_401) ... ok
test_no_token_401 (notes.tests.JwtTests.test_no_token_401) ... ok
test_refresh_gives_new_access (notes.tests.JwtTests.test_refresh_gives_new_access) ... ok
test_wrong_password_401 (notes.tests.JwtTests.test_wrong_password_401) ... ok

----------------------------------------------------------------------
Ran 8 tests in 2.169s

OK
```

`CacheTests` are the tests from the chapter [Caching in Django](../06_application_architecture/django_cache_full.md#example), the same project.

---

## JWT in Notes Chat App { #notes-chat-app }

What changes if you connect JWT to the notes API. This is an **exercise**: these changes are not in the project code.

1. `djangorestframework-simplejwt` goes into `requirements.txt` next to `djangorestframework`.
2. `"rest_framework_simplejwt"` goes into `INSTALLED_APPS`.
3. In `REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]`: `JWTAuthentication` first, `SessionAuthentication` second, so the HTML part, the admin and the Browsable API work as before.
4. A `SIMPLE_JWT` block with the token lifetimes.
5. In `notes_project/urls.py`, next to `path("api/", include(router.urls))`: `api/token/` and `api/token/refresh/`.
6. `notes_app/api.py` **does not change**: `NoteViewSet` takes `request.user` and passes it on to selectors and services, so the IDOR protection (someone else's note → `404`) works with a token too.
7. The `test_login_required` test in `notes_app/tests/test_api.py` expects `403`; after step 3 an anonymous user gets `401`. The test must be updated: this is an expected change of behavior, not a regression.

What **not** to touch:

- **The WebSocket chat.** `AuthMiddlewareStack` in `asgi.py` reads the session cookie from the handshake. A browser cannot add an `Authorization` header to a WebSocket, so the chat stays on the session.
- **The HTML views.** They work with forms and `@login_required`; JWT gives them nothing.

---

## Common mistakes { #mistakes }

### 1. An access token that lives for days

`ACCESS_TOKEN_LIFETIME=timedelta(days=30)`, "so as not to bother with refresh". Now a stolen token works for a month, and there is nothing to revoke it with. Access: minutes; refresh: days.

### 2. JWT in a browser frontend's `localStorage`

Any XSS on the page reads `localStorage` and takes the token. For a browser on the same domain it is better to keep the session (an `HttpOnly` cookie that JavaScript cannot see). JWT is for clients that have no browser.

### 3. Sensitive data in the payload

The payload is only encoded, not encrypted. Anyone who sees the token can read an email, a phone number or roles in it.

### 4. A logout that does nothing

The client "logs out" by deleting the token on its side. But the token itself is valid until `exp`. For a real logout: `rest_framework_simplejwt.token_blacklist` in `INSTALLED_APPS`, `ROTATE_REFRESH_TOKENS` and `BLACKLIST_AFTER_ROTATION` in `SIMPLE_JWT`, and a view that adds the refresh token to the blacklist.

### 5. A weak or shared `SECRET_KEY`

With a plain HS256 signature, tokens are signed with the `SECRET_KEY`. Whoever knows it can issue tokens on behalf of anyone. The key comes only from an environment variable and differs between dev and production. Changing the key invalidates all issued tokens, and all sessions along with them.

### 6. Expect `403`, get `401` (or the other way round)

The status code for an anonymous user depends on the **first** authentication class. `JWTAuthentication` sets `WWW-Authenticate` → `401`; `SessionAuthentication` does not → `403`.

---

## Debugging { #debugging }

| Symptom | Cause | What to do |
|---|---|---|
| `401 Authentication credentials were not provided.` with a token | the header did not arrive: a typo in `Bearer`, or nginx or a proxy stripped `Authorization` | check `AUTH_HEADER_TYPES`; `curl -v` shows what was actually sent |
| `401 token_not_valid`, `Token is expired` | the access token's `exp` has passed | `POST /api/token/refresh/` |
| `401 token_not_valid`, `Token is invalid` | the token is corrupted or signed with a different `SECRET_KEY` | make sure a dev token is not sent to production |
| `401` on `/api/token/` | wrong username or password, or `is_active=False` | `authenticate()` in `manage.py shell` |
| the token is fine, but `404` | another user's token: the selector does not see the note | that is by design; see IDOR in [Permissions](permissions_full.md) |

Decode the payload to check `exp` and `user_id`:

```python
import base64, json
payload = token.split(".")[1]
payload += "=" * (-len(payload) % 4)
print(json.loads(base64.urlsafe_b64decode(payload)))
```

---

## Security implications { #security }

- **HTTPS only.** A token in a header is a password for 15 minutes. Over HTTP, anyone on the network sees it.
- **A short access token, refresh rotation** with a blacklist for long sessions.
- **Rate limiting on `/api/token/`**: DRF throttling (`AnonRateThrottle`) against password brute-forcing (OWASP A07).
- **A token does not replace the access check.** JWT answers "who are you?" (AuthN). "What are you allowed to do?" (AuthZ) is, as before, the selectors with `Q(user=user) | Q(group__in=…)` ([Permissions](permissions_full.md), OWASP A01).
- **Don't log the `Authorization` header**: more people read logs than the database.

---

## Performance implications { #performance }

- `JWTAuthentication` checks the signature without going to the session store, but then makes **one query** for the `User` (`user_id` from the payload). Compared with a session, which takes two queries (`django_session` + `auth_user`), the difference is small.
- The blacklist brings back a DB query on every token refresh: that is the price of revocation.
- The main benefit of JWT is not speed but **independence from cookies and domains**.

---

## Review questions { #questions }

1. How does a JWT differ from a session cookie in where the state is stored?
2. Why two tokens, access and refresh?
3. Why does a JWT in a header not need CSRF protection?
4. Can you read the payload without the `SECRET_KEY`? Can you change it?
5. Why does the order of `DEFAULT_AUTHENTICATION_CLASSES` change the response code for an anonymous user?
6. Why does the Notes Chat App chat stay on the session even after JWT is connected?
7. How do you log out so that a stolen refresh token stops working?

??? success "Answers"

    1. A session lives on the server (`django_session`), and the cookie carries only the id. A JWT carries the data itself, and the server checks the signature and `exp` without a store.
    2. The access token travels the network often and lives for minutes, so its theft is limited in time. The refresh token is long-lived but is sent rarely and to one address.
    3. CSRF works because the browser **itself** adds the cookie to a request from another site. The browser does not add the `Authorization` header by itself: the client code sets it.
    4. Read it: yes, it is just Base64URL. Change it: no, the signature would no longer match.
    5. DRF takes `WWW-Authenticate` from the first class. `JWTAuthentication` sets it → `401`; `SessionAuthentication` does not → `403`.
    6. A browser WebSocket cannot send an `Authorization` header; `AuthMiddlewareStack` takes the user from the handshake's session cookie.
    7. Enable `token_blacklist`, refresh rotation and a logout view that adds the refresh token to the blacklist.

---

## What to read next { #next }

- [REST API: Django REST Framework](../06_application_architecture/drf_rest_api_full.md): the notes API that JWT connects to.
- [Sessions](sessions_flow_full.md): the alternative for the browser.
- [OWASP Top 10](owasp_top_10_full.md): A01 and A07.
- Documentation: [Simple JWT](https://django-rest-framework-simplejwt.readthedocs.io/), [DRF Authentication](https://www.django-rest-framework.org/api-guide/authentication/).

---

**Next →** [Security Architecture](django_security_architecture_full.md) — from login and permissions to the protections Django turns on by itself: CSRF, XSS, clickjacking, HTTPS settings.
