---
title: "Django security: login, sessions, permissions and OWASP"
description: "Django security from the start: login, sessions and JWT, permissions and groups, then CSRF, XSS, SQL injection and the OWASP Top 10 with code."
---

# Django security: login, sessions, permissions and OWASP

**In short.** Django security starts with two questions: who is this user and what may they do. Login, a session or a JWT answers the first; permissions, groups and an owner check answer the second. Then this part explains CSRF, XSS, SQL injection and the OWASP Top 10.

**Where we are in the story.** Dmytro's notes already live in the database, adding them through forms is convenient, and the code is split into selectors and services. Now two more people want to use the app: his mother Olena, for the shopping list and reminders, and his friend Taras, for the shared notes of their group "Команда" ("Team"). So everyone has to sign in under their own name and see only their own data, and shared things only through a group. This part explains how Django answers two questions: "who are you?" and "what are you allowed to do?".

**Authentication (AuthN):** who are you? → credential check → session.
**Authorization (AuthZ):** what are you allowed to do? → object-level permissions.

`@login_required` is only AuthN. Without an object-level permission → an IDOR vulnerability.

**Prerequisites:** Parts II, VI.
**Level:** Intermediate → Advanced.

---

## Chapters

| Document | What we'll learn |
|----------|-----------|
| [Authentication](auth_basics_full.md) | `authenticate()`, `login()`, `logout()`, `request.user`, password hashing |
| [Sessions](sessions_flow_full.md) | session engine, `SESSION_COOKIE_HTTPONLY`, `CSRF_COOKIE_SECURE`, lifecycle |
| [Permissions](permissions_full.md) | `@login_required`, object-level permission, `Q`-scoped QuerySet, IDOR |
| [JWT and API tokens](jwt_tokens_full.md) | session vs token, JWT structure, access and refresh, `djangorestframework-simplejwt`, blacklist |
| [Django security architecture](django_security_architecture_full.md) | middleware order, CSRF, clickjacking, XSS, SQL injection |
| [Security foundations](security_foundations_full.md) | CIA triad, threat modeling, principle of least privilege |
| [Common mistakes](security_misconceptions_full.md) | `@login_required` ≠ permission, public `pk`, mass assignment |
| [OWASP Top 10](owasp_top_10_full.md) | A01–A10: Injection, Broken Auth, XSS, IDOR, Misconfig, ... |
| [Zero Trust](zero_trust_full.md) | "never trust, always verify", network perimeter myth |
| [SIEM](siem_full.md) | security event logging, incident analysis |

---

## Key concepts

**IDOR (Insecure Direct Object Reference):**

```python
# ❌ VULNERABLE: any logged-in user can read someone else's note
@login_required
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk)  # pk=42 → someone else's note!
    return render(request, 'note_detail.html', {'note': note})

# ✅ SAFE: Q-scoped queryset
@login_required
def note_detail(request, pk):
    note = selectors.get_note_detail(user=request.user, note_id=pk)
    if not note:
        raise Http404
    return render(request, 'note_detail.html', {'note': note})
```

**A Q-filter in the selector — protection against IDOR:**

```python
# selectors.py
def get_note_detail(user, note_id):
    user_groups = user.groups.all()
    return Note.objects.filter(
        Q(user=user) | Q(group__in=user_groups),
        pk=note_id
    ).select_related('notebook', 'group').prefetch_related('tags').first()

def get_note_for_edit(user, pk):
    # edit/delete — owner only (not group members)
    return Note.objects.filter(user=user, pk=pk).first()
```

**Session lifecycle:**

```text
POST /accounts/login/ (username, password)
  → authenticate() → User or None
  → login(request, user)
      → create session: {_auth_user_id: 42, ...} → DB/cache
      → Set-Cookie: sessionid=abc123; HttpOnly; SameSite=Lax
  → redirect /

GET /notes/ (Cookie: sessionid=abc123)
  → SessionMiddleware: session['_auth_user_id'] = 42
  → AuthenticationMiddleware: request.user = User(pk=42)
  → @login_required → OK
```

**Notes Chat App permission matrix:**

| Object | Read | Edit/Delete |
|--------|---------|----------------------|
| Note | `owner OR group member` | `owner only` |
| Notebook / Tag | `owner` | `owner` |
| TodoList | `owner OR shared_with` | `owner` |
| ShoppingList | `owner OR shared_with OR group` | `owner` |
| ChatMessage | `group members (WS)` | — |
| Group (remove a member, delete the group) | `group members` | `owner` (`GroupOwnership`) or superuser |

**Security settings in Notes Chat App:**

```python
# settings.py
SESSION_COOKIE_HTTPONLY = True    # JS cannot read the cookie
SESSION_COOKIE_SAMESITE = 'Lax'  # CSRF protection via the cookie
X_FRAME_OPTIONS         = 'DENY'  # clickjacking protection

# HTTPS settings are switched on via env (DJANGO_SECURE=1 on a server with HTTPS):
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE   # session cookie over HTTPS only
CSRF_COOKIE_SECURE    = _SECURE   # CSRF cookie over HTTPS only
SECURE_SSL_REDIRECT   = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"  # HTTP → HTTPS (if nginx doesn't do it)
```

Via env, because locally the site runs over `http://`, and the browser does not send cookies with the `Secure` flag over HTTP.
Documentation: [SSL/HTTPS](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https), [`SESSION_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#session-cookie-secure), [`CSRF_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#csrf-cookie-secure), [`SECURE_SSL_REDIRECT`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-ssl-redirect).

**WebSocket authentication:**

```python
# consumers.py
async def connect(self):
    user = self.scope['user']
    if not user.is_authenticated:
        await self.reject(4001)  # ← anonymous → refused with a code
        return
    self.group_pk = int(self.scope['url_route']['kwargs']['group_pk'])
    access = await self.check_access(self.group_pk, user)
    if access != 'ok':          # ← no such group (4004) / not a group member (4003)
        await self.reject(4004 if access == 'not_found' else 4003)
        return
    ...
    await self.accept()

async def reject(self, code):
    # accept() + close(code): the browser sees the reason code, not 1006
    await self.accept()
    await self.close(code=code)
```

---

## Where this lives in Notes Chat App

| File | What it shows |
|------|-----------|
| `notes_app/views.py` | `@login_required` on every view, `Http404` when the selector returns None |
| `notes_app/selectors.py` | `Q(user=user) \| Q(group__in=...)` — the core IDOR protection |
| `notes_app/consumers.py` | `check_access()` in `connect()` and again in `receive()`; a refusal is `close(code=4001/4003/4004)` |
| `notes_project/asgi.py` | `AllowedHostsOriginValidator`: the `Origin` check for WebSocket |
| `notes_project/settings.py` | `SESSION_COOKIE_HTTPONLY`, `X_FRAME_OPTIONS`, `SECURE_SSL_REDIRECT` |
| `notes_app/tests/test_views.py` | IDOR tests: alice cannot read bob's note |

---

## How it connects with other parts

```text
Part VII: @login_required + Q-scoped selector
  → Part VIII: IDOR test (alice GET /notes/bob_pk/ → 404)
  → Part IX: WebSocket connect() → check_access()
```

**Zero to Hero:** [Step 5. Auth and Security](../tutorials/05_auth_and_security/index.md) — adding auth to notes_chat_app, the first IDOR test.

**Lab:** write a bug (no object-level permission) → write a test that catches it → fix it.

---

## Review questions

- What is the difference between AuthN and AuthZ? Which of them does `@login_required` check?
- What is IDOR? Give an example of vulnerable code and of the fixed version.
- Why does `Q(user=user) | Q(group__in=user_groups)` protect against IDOR when reading?
- Why is only `Q(user=user)` used for editing/deleting, without `Q(group...)`?
- What is `HttpOnly` on a cookie? Which attack does it protect against?
- What does Django check on every request via `CsrfViewMiddleware`?
- Why must `SecurityMiddleware` be first in `MIDDLEWARE`?

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| `ALLOWED_HOSTS = ['*']` | Django accepts any `Host`, poisoned links (e.g. in the password reset email) | an explicit list in `DJANGO_ALLOWED_HOSTS` |
| `SESSION_COOKIE_SECURE = True` hard-coded | you can't log in locally over `http://` | `DJANGO_SECURE=1` only on a server with HTTPS |
| any member can manage a group | a member removes others or deletes the group along with the chat history | `GroupOwnership` + `selectors.can_manage_group()` → `PermissionDenied` |
| WebSocket without an `Origin` check | a foreign site opens the chat on the user's behalf (CSWSH) | `AllowedHostsOriginValidator` in `asgi.py` |
| membership is checked only in `connect()` | a removed member keeps writing to the chat | `check_access()` in `receive()` too |

Documentation: [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [Host header](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting), [`Group`](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/#group-model), [`PermissionDenied`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#permissiondenied), [Channels security](https://channels.readthedocs.io/en/stable/topics/security.html).

---

**Next →** [Authentication](auth_basics_full.md) — start with the difference between "who are you?" and "what may you do?": the rest of the part rests on it.

After the part: [Part VIII. Testing and Quality](../08_testing_and_quality/README.md), how to prove everything is correct.
