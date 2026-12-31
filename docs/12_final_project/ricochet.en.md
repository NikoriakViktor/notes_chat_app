---
title: "Django SSO with Ricochet, JWT, JWKS and middleware"
description: "How Josiah Parry integrated Notes Chat App with Ricochet. Follow X-Ricochet-User through Django middleware, session login and WebSocket authentication."
---

# From a Django learning project to a real-world Ricochet integration

“I opened my to-do list in Ricochet and Django already knows me,” Dmytro said. “When did I type my password?”

“Where did you already sign in?”

“Ricochet. But the author of my note is a row in Django’s database. How does the database know that’s me?”

That is the problem single sign-on (SSO) solves here. In [Josiah Parry’s fork](https://github.com/ricochet-rs/test-apps/tree/django-notes-fork/python/notes-chat-app), the platform sends a signed statement about the visitor. Django finds the corresponding local user and starts a session. Let’s follow one visit from the address bar to the chat room. The sample data is fictional and the code excerpts are abbreviated.

## 1. Where did the first part of the URL go?

In the [previous chapter](deployment.md) we ran the application behind Nginx. Here the platform decides where to mount it. The [manifest](https://github.com/ricochet-rs/test-apps/blob/32e6bbac3940eb3ed006cc24dfa799339df460be/python/notes-chat-app/_ricochet.toml) names `app.py` as the entry point, selects `uv.lock` for dependencies and allows zero to one running instance.

Suppose the app’s content ID is `demo`. The browser asks for `/app/demo/todo/`. Ricochet strips the prefix and forwards `/todo/`. The first page might load just fine. Where will the next link take you if Django thinks it owns the domain root?

[Django settings](https://github.com/ricochet-rs/test-apps/blob/32e6bbac3940eb3ed006cc24dfa799339df460be/python/notes-chat-app/notes_project/settings.py) build `FORCE_SCRIPT_NAME` from `RICOCHET_CONTENT_ID`. The [entry point](https://github.com/ricochet-rs/test-apps/blob/32e6bbac3940eb3ed006cc24dfa799339df460be/python/notes-chat-app/app.py) passes the same prefix to Uvicorn as `root_path`. Django can match the internal path against its URL patterns and generate an external URL with the prefix. Check the `Location` header on a redirect as well as the initial GET.

At startup, `django.setup()` initializes Django, `call_command("migrate", interactive=False)` applies migrations and Uvicorn starts `notes_project.asgi:application`. Without `DATABASE_URL`, SQLite lives at `persistent/db.sqlite3`. The deployment package excludes this directory and the platform keeps it across deployments.

## 2. Where Django recognizes the visitor

Read [RicochetUserMiddleware](https://github.com/ricochet-rs/test-apps/blob/32e6bbac3940eb3ed006cc24dfa799339df460be/python/notes-chat-app/notes_project/middleware.py) in execution order. The two preceding steps matter.

1. `SessionMiddleware` opens the session for this request.
2. `AuthenticationMiddleware` makes `request.user` available from the current session. The visitor might still be anonymous.
3. `RicochetUserMiddleware` reads the `X-Ricochet-User` header. If it verifies a different identity, it switches users before the view runs.

Without `RICOCHET_CONTENT_ID`, the constructor raises `MiddlewareNotUsed`. Django skips this component, preserving the usual local sign-in flow. With a content ID configured, the constructor also needs `RICOCHET_URL` to locate the public keys.

## 3. Why a valid signature is only half the answer

“If Ricochet signed a token for another app, would the signature still check out?”

“Yes. So we also need to check who was meant to receive it.”

A JWT carries claims about the subject and the intended recipient. A JWKS is a set of public keys used here to verify signatures. In the constructor Josiah creates a `PyJWKClient` pointing to `{RICOCHET_URL}/.well-known/jwks.json`. Here is the core of the per-request check.

```python
signing_key = self.jwks.get_signing_key_from_jwt(token)
claims = jwt.decode(
    token,
    signing_key.key,
    algorithms=[signing_key.algorithm_name or "RS256"],
    audience=self.content_id,
)
```

The first line selects a key. The code uses the claims only after decoding succeeds. For our app, the audience (`aud`) must include `demo`. The subject (`sub`), say `u-42`, answers a different question. Who is visiting?

If the header is missing or verification raises `PyJWTError`, processing continues. In the latter case the middleware logs a warning. **An existing Django session can survive this request.** A guest visiting a protected page encounters the usual Django access rules. The middleware itself neither returns an automatic 401 nor logs anyone out.

## 4. Two visits, one note

Dmytro suggested looking up the author by email. What if the address changes between visits? Look at the [profile field](https://github.com/ricochet-rs/test-apps/blob/32e6bbac3940eb3ed006cc24dfa799339df460be/python/notes-chat-app/notes_app/models.py) called `ricochet_sub`. It is unique and allows `NULL` for local profiles.

| Event | What the code does | Result |
| --- | --- | --- |
| First sign-in with `sub=u-42` | The lookup by `ricochet_sub` finds nothing. Django creates a `User` and a `UserProfile` | Suppose the local user gets primary key 17 |
| Creating a note | The view sees `request.user` with primary key 17 | The local user owns the note |
| New session, changed email, same `sub` | `select_related("user")` fetches the profile and user together | Django gets user 17 again |

On creation, a nonempty email becomes the username if available. Otherwise the code uses `sub`. A matching email does not merge accounts. The returning-user branch also leaves the stored email unchanged.

When `request.user.pk != profile.user_id`, the call to `login(request, profile.user, backend="django.contrib.auth.backends.ModelBackend")` records the user and backend in the session. Matching keys let it skip the extra login. The app must still check permission to edit any particular note.

## 5. How does chat know your name?

“Let’s remove the session cookie and open a WebSocket immediately. Will our HTTP middleware run?”

Look at [ASGI routing](https://github.com/ricochet-rs/test-apps/blob/32e6bbac3940eb3ed006cc24dfa799339df460be/python/notes-chat-app/notes_project/asgi.py). WebSocket connections take a separate path. After HTTP login, the browser sends the session cookie during the handshake if its cookie settings allow it. `AuthMiddlewareStack` restores the user in `scope["user"]`. Without a valid session this stack yields an anonymous user. It does not repeat the Ricochet header check.

Without `REDIS_URL`, `InMemoryChannelLayer` delivers events between connections. Two processes have separate memory. That explains the single-instance limit in [Josiah’s README](https://github.com/ricochet-rs/test-apps/blob/32e6bbac3940eb3ed006cc24dfa799339df460be/python/notes-chat-app/README.md). Even on one instance, multiple worker processes would need a shared channel layer. The settings already include a Redis option. Keeping SQLite on disk preserves data across restarts but cannot deliver events between processes.

## 6. Test your predictions in a sandbox

Use two separate browser profiles and test accounts. Predict each outcome before trying it. Simulate verification failures in middleware tests.

| Experiment | Expected observation |
| --- | --- |
| Sign in with the same `sub` in two sessions | One profile and the same local author ID |
| Simulate an audience validation error as a guest, then with an active session | Neither request creates a new login. The second retains the previous user |
| Open chat before HTTP login, then reconnect after login | Compare `scope["user"].is_authenticated` at the start of each connection |
| Restart the app with its persistent volume intact | The note survives. The WebSocket needs a new connection |

**Before deploying your own version.** The decode call shown here does not explicitly check `issuer` or require the presence of `sub` and `exp`. The code reads `claims["sub"]` directly. Agree on required claims with the platform and test missing fields, concurrent first visits and platform logout. Decide whether a local session should survive a missing token. These are suggestions for a future iteration.

Dmytro returned to his note. He could now name three identifiers. `demo` identifies the app, `u-42` identifies the person in Ricochet and `17` identifies the author in the local database. Which one should the note keep if the sign-in method changes tomorrow?

**Next →** [ORM Architecture Board](orm_architecture_board.md) — trace the relationships between the user, profile and notes.
