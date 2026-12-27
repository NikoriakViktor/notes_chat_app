---
title: "Django security example: who sees notes, IDOR and WebSocket"
description: "A user sees only their own notes and the notes of their groups: every selector checks this. Someone else's note returns 404."
---

# Django security example: who sees notes, IDOR and WebSocket

**In short.** A user sees only their own notes and the notes of their groups: every selector checks this. Someone else's note returns `404`. In the chat, group membership is checked both on connection and for every message.

What you already have: all the features of the application. What this page adds: **the security model** — who sees what, from login, IDOR and the group Q filter to WebSocket.

---

## Authentication

Django built-in auth: `django.contrib.auth`.

| URL | Mechanism |
|-----|---------|
| `/accounts/login/` | `LoginView` (built-in) |
| `/accounts/logout/` | `LogoutView` (built-in) |
| `/accounts/password_change/` | `PasswordChangeView` (built-in) |
| `/register/` | a custom view in `notes_app/views.py` |

`@login_required` or `LoginRequiredMixin` protects all views except `register`, `login`, `index`.

---

## Authorization and IDOR protection

All object queries use a scoped QuerySet, never a bare `Note.objects.get(pk=pk)`.

### Access pattern through selectors and views

```python
# notes_app/selectors.py — read: owner or group member
def get_note_detail(user, note_id):
    user_groups = user.groups.all()
    return Note.objects.filter(
        Q(user=user) | Q(group__in=user_groups)
    ).select_related(
        'notebook', 'user'
    ).prefetch_related(
        # ... tags, upcoming reminders
    ).get(id=note_id)
```

```python
# notes_app/views.py — edit/delete: find it among accessible notes, only the owner may change it
@login_required
def note_edit(request, pk):
    user_groups = request.user.groups.all()
    note = get_object_or_404(
        Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
        pk=pk,
    )
    if note.user != request.user:
        messages.error(request, 'Ти не можеш редагувати нотатку іншого користувача.')
        return redirect('notes_app:note_detail', pk=pk)
```

`get_note_detail` raises `Note.DoesNotExist` → the view turns it into `Http404`.
For shopping lists the single read rule lives in `selectors.shopping_list_access_q(user)`
(owner, `shared_with` or a group member); it is used by `get_shopping_list_detail` and `shop_item_toggle`.
`OR` filters across an M2M (`shared_with`) always have `.distinct()`, otherwise `get()` fails with `MultipleObjectsReturned`.

### What it protects against

| Threat | Protection |
|---------|--------|
| IDOR (someone else's note by pk) | queryset scoped by `user=user` |
| Reading other people's group notes | the queryset includes `group__in=user_groups` |
| Editing someone else's object | only `Q(user=user)` for mutating ops |
| Mass assignment of tags | `tag_ids` are filtered: `Tag.objects.filter(id__in=tag_ids, user=user)` |
| A group member changes someone else's note through the API | `NoteViewSet.pin`: `note.user_id != request.user.id` → DRF `PermissionDenied` (403) |
| A group member removes others or deletes the group | `selectors.can_manage_group()` → `PermissionDenied` (403) |
| Open redirect via `?next=` | `url_has_allowed_host_and_scheme()` in `tag_create` |

---

## Group sharing

| Model | Mechanism |
|--------|---------|
| `Note` | `group = FK(Group, SET_NULL)` — group members can see the note |
| `ShoppingList` | `group = FK(Group, SET_NULL)` **and** `shared_with = M2M(User)` |
| `TodoList` | `shared_with = M2M(User)` — direct sharing with users |
| `ChatMessage` | through a Group — only group members can connect to the chat |

### Group owner: `GroupOwnership`

The built-in `Group` has no "owner" field, so `notes_app/models.py` adds the `GroupOwnership` model
(`group = OneToOneField(Group, CASCADE, related_name='ownership')`, `owner = FK(User, SET_NULL, null=True)`),
migration `0005_groupownership`.

| Action | Who may do it |
|-----|----------|
| see the group, its notes, the chat | any member |
| add a member | any member |
| leave the group | any member |
| remove another member | the owner or a superuser (`selectors.can_manage_group`) |
| delete the group (and with it, through CASCADE, the chat history) | the owner or a superuser |

- `services.create_group()` makes the creator the owner in one transaction.
- `services.remove_user_from_group()`: if the owner leaves, ownership passes to the member with the lowest `pk`; if no members are left, `owner = None`.
- Groups created before the migration have no owner: only a superuser can manage them (including assigning an owner in the admin, `GroupOwnershipAdmin`).

---

## WebSocket authorization

The check happens on three levels:

1. **Origin**: `notes_project/asgi.py` wraps the WebSocket stack in `AllowedHostsOriginValidator`:
   a handshake from a foreign domain's page (an `Origin` header not in `ALLOWED_HOSTS`) is rejected before the consumer.
   This is the protection against Cross-Site WebSocket Hijacking.
2. **`GroupChatConsumer.connect()`**: `scope["user"].is_authenticated` and `check_access(group_pk, user)` through
   `database_sync_to_async`. A refusal is `reject(code)`: `accept()`, then `close(code=4001/4003/4004)`, with no `group_add()` and no history.
   This way the browser gets the reason in `event.code`, and `group_chat.js` does not reconnect.
3. **Re-check on an open connection:**
    - `receive()` calls `check_access()` before saving each message → not a member → `close(code=4003)`, no group → `close(code=4004)`;
    - `services.remove_user_from_group()` sends a `member.removed` event to the channel layer after commit
      (`transaction.on_commit`) → `member_removed()` closes the socket of exactly that user with code `4003`;
    - `services.delete_group()` sends `group.deleted` → `group_deleted()` closes all sockets of the group with code `4004`.

| Close code | When |
|--------------|------|
| `4001` | anonymous during `connect()` |
| `4003` | non-member during `connect()`, or access revoked (removed from or left the group) |
| `4004` | no such group during `connect()`, or it was deleted |

---

## CSRF

Django's CSRF middleware is active by default (`CsrfViewMiddleware` in `MIDDLEWARE`).

WebSocket connections are not subject to CSRF (a separate protocol); authorization uses the session cookie.

---

## `DebugExceptionMiddleware`

!!! warning "Development only"
    `notes_project/middleware.py` implements `DebugExceptionMiddleware`, which returns the full traceback to the browser.
    In `notes_project/settings.py` it is added to `MIDDLEWARE` **only inside `if DEBUG:`**, so with `DJANGO_DEBUG=0` it is not active.
    Never enable `DEBUG` in production: a traceback reveals paths, versions and variable values.
    Likewise, views must not catch `Exception` to return a traceback:
    with `DEBUG=False` Django itself returns the standard 500 page and logs the error.

---

## Passwords and SECRET_KEY

- Passwords are hashed with Django's PBKDF2 by default.
- `SECRET_KEY` is read from an environment variable (`.env` → `docker-compose.yml`).
- `DEBUG` is read from `DJANGO_DEBUG` (`"1"` → `True`, `False` by default).
- `ALLOWED_HOSTS` is read from `DJANGO_ALLOWED_HOSTS` (comma-separated); `WEB_HOST` and `NGROK_DOMAIN` are appended when set. `'*'` is not used.
- Secure cookies and HSTS are switched on with `DJANGO_SECURE=1` (`DJANGO_HSTS_SECONDS`, `DJANGO_SSL_REDIRECT`). Check: `python manage.py check --deploy`.

Checked by the tests `GroupOwnershipViewTest`, `GroupShoppingListAccessTest`, `GroupChatAccessRevokedTest`, `WebSocketOriginTest`.

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| `Note.objects.get(pk=pk)` without a user filter | IDOR: someone else's note by `pk` | a scoped QuerySet `Q(user=user) \| Q(group__in=user_groups)` |
| an `OR` filter across an M2M without `.distinct()` | duplicate rows, `get()` → `MultipleObjectsReturned` | `.distinct()` |
| `?next=` without a check | open redirect to a foreign site | `url_has_allowed_host_and_scheme()` |
| an API action without an owner check | a group member changes someone else's note | `note.user_id != request.user.id` → `PermissionDenied` |
| any member can manage a group | the group is deleted with the whole chat history | `GroupOwnership` + `can_manage_group()` |
| membership is checked only in `connect()` | a removed member keeps writing to the chat | `check_access()` in `receive()` + the `member.removed` event |
| a refusal through `close()` before `accept()` | the browser sees `1006`, the client reconnects endlessly | `accept()` + `close(code=4001/4003/4004)` |
| a view catches `Exception` and returns a traceback | paths, versions and variables leak | don't catch it; with `DEBUG=False` Django returns the 500 page |

**Documentation:**

- [Security in Django](https://docs.djangoproject.com/en/5.2/topics/security/), [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [`DEBUG`](https://docs.djangoproject.com/en/5.2/ref/settings/#debug), [Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
- [Q objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects), [`distinct()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#distinct), [`MultipleObjectsReturned`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#multipleobjectsreturned)
- [`OneToOneField`](https://docs.djangoproject.com/en/5.2/ref/models/fields/#onetoonefield), [`Group`](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/#group-model), [Migrations](https://docs.djangoproject.com/en/5.2/topics/migrations/), [`on_commit`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)
- [`LoginView` and `next`](https://docs.djangoproject.com/en/5.2/topics/auth/default/#django.contrib.auth.views.LoginView), [OWASP: Unvalidated Redirects](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)
- [DRF permissions](https://www.django-rest-framework.org/api-guide/permissions/), [Channels security](https://channels.readthedocs.io/en/stable/topics/security.html), [Channels authentication](https://channels.readthedocs.io/en/stable/topics/authentication.html)

---

**Next →** [Setup](setup.md) — how to bring all of this up on your machine.
