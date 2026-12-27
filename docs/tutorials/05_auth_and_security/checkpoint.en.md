---
title: "Django auth checklist: login redirect, 404 and group access"
description: "Step 5 is done if /notes/ redirects to the login page without login, someone else's note returns 404, and all members see a group note."
---

# Django auth checklist: login redirect, 404 and group access

**In short.** Step 5 is done if `/notes/` redirects to the login page without login, someone else's note returns `404`, and all members see a group note. Below are real output, common errors, practice and questions.

## Check that the step works { #check }

The check runs on `notes_chat_app` (this repository), PostgreSQL 16, with demo data from `python manage.py seed_demo_data --force` (`demo_dmytro`, `demo_olena`, `demo_taras`, password `demo1234`; `--force` is needed because without `DJANGO_DEBUG=1` the seeder refuses: `CommandError: Demo data seeding is disabled when DEBUG=False. Use --force to override.`). In Docker, `docker compose run --rm web python manage.py seed_demo_data` does the same.

Authentication, IDOR and group tests:

```text
$ python manage.py test notes_app.tests.test_views.AuthenticationViewTest notes_app.tests.test_views.NoteDetailViewTest notes_app.tests.test_views.NoteEditViewTest notes_app.tests.test_views.NoteDeleteViewTest notes_app.tests.test_views.GroupViewTest notes_app.tests.test_views.TodoListSharingViewTest
Found 29 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.............................
----------------------------------------------------------------------
Ran 29 tests in 12.703s

OK
Destroying test database for alias 'default'...
```

How the application responds (Django test client on the same demo data):

```text
anon GET /notes/              302 /accounts/login/?next=/notes/
anon GET /groups/             302 /accounts/login/?next=/groups/
GET  /accounts/login/         200
POST /accounts/login/ demo_dmytro / demo1234  302 /notes/
POST /accounts/login/ demo_dmytro / wrong     200  Будь ласка, введіть правильні ім'я користувача та пароль. Зауважте, що обидва поля чутливі до регістру.
GET  /accounts/logout/        405
POST /accounts/logout/        302 /accounts/login/
POST /accounts/password_reset/ email=dmytro@demo.example.com   302 /accounts/password_reset/done/, emails: 1
```

IDOR: `demo_olena` tries `demo_dmytro`'s personal note «Чому я пишу свій застосунок нотаток» (`pk=1`) and a shared note of the group `demo_сім'я`, «Рецепт маминого борщу» (`pk=6`), where she is a member:

```text
olena GET  /notes/1/          404
olena GET  /notes/1/edit/     404
olena GET  /notes/1/delete/   404
olena POST /notes/1/delete/   404   note exists: True
olena GET  /notes/6/          200   (shared group note: reading is allowed)
olena GET  /notes/6/edit/     302 /notes/6/   (editing someone else's note is not: a message and back to the detail page)
```

The `pk` values in your database may differ: the seeder creates the objects from scratch. Take the `pk` of any `demo_dmytro` note without a group.

Security settings (`python manage.py shell -c "from django.conf import settings; ..."`):

```text
SESSION_COOKIE_HTTPONLY True   X_FRAME_OPTIONS DENY   SESSION_COOKIE_SAMESITE Lax   LOGIN_URL /accounts/login/
dmytro.password → pbkdf2_sha256$1000000$...
```

### Security tests: group owner, escaping, access { #security-tests }

Tests for the group owner, escaping and access rules:

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_views.GroupOwnershipViewTest \
  notes_app.tests.test_views.GroupNameEscapingTest \
  notes_app.tests.test_views.GroupShoppingListAccessTest \
  notes_app.tests.test_views.SharedWithManyUsersTest \
  notes_app.tests.test_views.TagCreateRedirectTest \
  notes_app.tests.test_services.GroupServiceTest \
  notes_app.tests.test_api \
  -v 2
```
Explanations are in [Group Sharing](group_sharing.md) (group owner, `escapejs`), [Object Permissions](object_permissions.md#read-vs-modify) (reading ≠ modifying, shopping list), [ORM: Q + M2M](../../03_database_and_orm/django_orm_full.md#q-m2m-duplicates) and [Views: open redirect](../03_crud_and_architecture/views_fundamentals.md#open-redirect).

### Manual IDOR test in the browser

```
1. Log in as Dmytro (demo_dmytro / demo1234)

2. Go to /notes/ and remember the pk of one of your notes WITHOUT a group (for example pk=3)

3. Open an incognito window and log in as Taras (demo_taras / demo1234)

4. In Taras's window, type the URL by hand:
   http://localhost/notes/3/edit/     ← Dmytro's note pk!
   (through nginx, port 80; directly to web: http://localhost:8001/notes/3/edit/)

5. Expected result:
   ✓ 404 Not Found  — IDOR protection works
   ✗ If the edit form is shown — IDOR vulnerability!

6. Also check:
   http://localhost/notes/3/delete/   → also 404
```

## Checklist { #checklist }

**AuthN and sessions**

- [ ] Anonymous `GET /notes/` → `302` to `/accounts/login/?next=/notes/` (`@login_required`, `LOGIN_URL = /accounts/login/`).
- [ ] `include("django.contrib.auth.urls")` is mounted under `accounts/`; `templates/registration/login.html` and `register.html` exist.
- [ ] Logging in with `demo_dmytro / demo1234` → `302` to `/notes/`; a wrong password → `200` with a form error.
- [ ] `GET /accounts/logout/` → `405`; logout is only a POST form with `{% csrf_token %}` → `302` to `/accounts/login/`.
- [ ] `{% csrf_token %}` in EVERY form with `method="post"`; `SESSION_COOKIE_HTTPONLY = True`.

**Passwords**

- [ ] `POST /accounts/password_reset/` → `302` to `/accounts/password_reset/done/`; the email with the link `/accounts/reset/<uidb64>/<token>/` is visible in `docker compose logs web` (or in the `runserver` terminal), since `EMAIL_BACKEND` defaults to `console`.
- [ ] `password_reset_confirm.html` checks `validlink`.
- [ ] Registering with the password `123` → `200` and three validator errors (`MinimumLengthValidator`, `CommonPasswordValidator`, `NumericPasswordValidator`); with a strong password → `302` to `/notes/` (auto-login).
- [ ] The password in the database is `pbkdf2_sha256$1000000$salt$hash`, not plain text.

**IDOR and groups**

- [ ] Personal objects: `get_object_or_404(Notebook, pk=pk, user=request.user)`; someone else's `pk` → `404`, not `403`.
- [ ] Shared notes: the Q filter `Q(user=user) | Q(group__in=user_groups)` + a `note.user != request.user` check before editing; a group member can read (`200`) but not edit (`302` to the detail page).
- [ ] `Note.group` and `ShoppingList.group` use `on_delete=SET_NULL`: deleting a group turns its notes into personal ones instead of deleting them.
- [ ] `services.create_group(name=..., creator=...)` creates the group and immediately adds the author as the first member; `selectors.get_user_groups` uses `annotate(member_count=Count('user'))`.
- [ ] There is a `GroupOwnership` model (migration `0005_groupownership`); `create_group` creates the group, the member and the ownership record in one `transaction.atomic()`.
- [ ] Only the owner or a superuser may remove members and delete the group (`selectors.can_manage_group`); a regular member gets `403` and does not see the management buttons; the owner has the "Власник" badge.
- [ ] When the owner leaves the group, ownership passes to the member with the lowest `pk`.
- [ ] Values inserted into a JS string in `onclick="..."` go through `|escapejs`.
- [ ] Every `Q(user=...) | Q(shared_with=...)` (M2M) has `.distinct()` before `.get()` / `get_object_or_404`.
- [ ] API actions that modify a note (`pin`) check the owner the same way `note_edit` does.

**Security settings**

- [ ] `X_FRAME_OPTIONS = "DENY"`, `SESSION_COOKIE_SAMESITE = "Lax"`; in production `DEBUG = False`, `ALLOWED_HOSTS` lists only real domains, the HTTPS settings are ready to be switched on.
- [ ] `ALLOWED_HOSTS` comes from `DJANGO_ALLOWED_HOSTS`, there is no `'*'` anywhere; `curl -i -H "Host: evil.example" http://localhost:8001/accounts/login/` → `400`.
- [ ] HTTPS is switched on with the `DJANGO_SECURE`, `DJANGO_HSTS_SECONDS`, `DJANGO_SSL_REDIRECT` variables, not by editing code; you can explain why HSTS starts at `3600`.
- [ ] On the server `SECRET_KEY` is set in `.env`; `check --deploy` does not show `security.W009`.
- [ ] You can explain why someone else's object gives `404` and not `403`.
- [ ] You can explain the difference between AuthN ("who are you?") and AuthZ ("what are you allowed to do?") using `/notes/6/edit/` for `demo_olena` as the example.

## Common mistakes { #mistakes }

| Symptom | Cause | What to do |
|---|---|---|
| `Forbidden (403) CSRF verification failed. Request aborted.` after submitting | the form has no `{% csrf_token %}` | `{% csrf_token %}` right after `<form method="post">` |
| The «Вийти» (Log out) link gives `405 Method Not Allowed` | `LogoutView` accepts only POST (GET was removed in Django 5.0) | `<form method="post" action="{% url 'logout' %}">{% csrf_token %}<button>Вийти</button></form>` |
| `request.user.is_authenticated` → `False` even though you logged in | `SessionMiddleware` / `AuthenticationMiddleware` is missing, or Auth comes before Session | in `MIDDLEWARE`: `SessionMiddleware` first, then `AuthenticationMiddleware` |
| The password reset email "never arrives" | the `console` dev backend writes the email to the log, not to a mailbox | `docker compose logs -f web` (in Docker) or the `runserver` terminal; look for `Subject: Скидання пароля на ...` |
| Another user opens `/notes/<pk>/edit/` of someone else's note | the view uses `get_object_or_404(Note, pk=pk)` without an owner check | personal: `get_object_or_404(Model, pk=pk, user=request.user)`; shared: Q filter + `note.user != request.user` |
| Members' notes disappeared after the group was deleted | `Note.group = ForeignKey(Group, on_delete=CASCADE)` | `on_delete=models.SET_NULL, null=True, blank=True` + a new migration |
| `seed_demo_data` → `CommandError: Demo data seeding is disabled when DEBUG=False. Use --force to override.` | the seeder protects the production database | `DJANGO_DEBUG=1` or `--force` (on a dev database only) |
| `403 CSRF verification failed` when logging in through an ngrok domain | the domain is not in `CSRF_TRUSTED_ORIGINS` | the `NGROK_DOMAIN` variable (settings adds it to `CSRF_TRUSTED_ORIGINS`) or `CSRF_TRUSTED_ORIGINS=https://...` |
| `400 Bad Request` on the server after deploying, `DisallowedHost` in the logs | the domain is not in `DJANGO_ALLOWED_HOSTS` | add the domain to `.env`: `DJANGO_ALLOWED_HOSTS=example.com,www.example.com` |
| Locally after `DJANGO_SECURE=1` the login "does not stick", `403 CSRF` | the browser does not send a `Secure` cookie over `http://` | locally `DJANGO_SECURE=0`; `1` only behind HTTPS |
| `MultipleObjectsReturned` (500) on a list shared with several people | <code>Q(user=...) &#124; Q(shared_with=...)</code> produces duplicate rows through the M2M JOIN | add `.distinct()` before `.get()` / in the queryset for `get_object_or_404` |
| `RelatedObjectDoesNotExist: Group has no ownership.` | an old group without a `GroupOwnership` record, and the code accesses `group.ownership` directly | `selectors.get_group_owner()` with `try/except GroupOwnership.DoesNotExist`; assign the owner in `/admin/` |
| A regular member deleted the group together with the chat history | `group_delete` checks only membership | `if not selectors.can_manage_group(group, request.user): raise PermissionDenied` |
| A group name with `'` breaks the button or runs JS | `onclick="confirm('{{ group.name }}')"` has only HTML escaping | <code>{{ group.name&#124;escapejs }}</code> |

??? note "Fix examples in code"

    **IDOR for shared objects**

    ```python
    user_groups = request.user.groups.all()
    note = get_object_or_404(
        Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
        pk=pk,
    )
    if note.user != request.user:
        messages.error(request, 'Ти не можеш редагувати нотатку іншого користувача.')
        return redirect('notes_app:note_detail', pk=pk)
    ```

    **Middleware order**

    ```python
    MIDDLEWARE = [
        ...
        'django.contrib.sessions.middleware.SessionMiddleware',     # ← Session first
        ...
        'django.contrib.auth.middleware.AuthenticationMiddleware',  # ← then Auth
        ...
    ]
    ```

    **A group without cascading deletion of notes**

    ```python
    group = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,   # ← SET_NULL, not CASCADE!
        null=True,
        blank=True,
        related_name='notes',
    )
    # After this, create a new migration: python manage.py makemigrations
    ```

## Practice { #practice }

### Worked example: why `demo_olena` can see but not edit { #worked-example }

`demo_olena` is a member of the group `demo_сім'я`. The note `pk=6` («Рецепт маминого борщу») belongs to `demo_dmytro` and is tagged with this group. How does `note_edit` decide what to do?

1. **Find it or 404.** The queryset is limited to what the user is allowed to see:

    ```python title="notes_app/views.py (note_edit, excerpt)"
    user_groups = request.user.groups.all()
    note = get_object_or_404(
        Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
        pk=pk,
    )
    ```

    For Dmytro's personal note (`pk=1`) Olena matches neither condition → `404`. The fact that the note exists is not revealed.

2. **Reading ≠ changing.** The note `pk=6` is found (Olena is in the group), but:

    ```python
    if note.user != request.user:
        messages.error(request, 'Ти не можеш редагувати нотатку іншого користувача.')
        return redirect('notes_app:note_detail', pk=pk)
    ```

3. **Result** (measured):

    ```text
    olena GET /notes/1/edit/   404
    olena GET /notes/6/        200
    olena GET /notes/6/edit/   302 /notes/6/
    ```

### Modify the example { #modify }

1. Allow group members to edit shared notes but not delete them: change the check in `note_edit` only. Which test in `NoteEditViewTest` should fail, and is it right that it fails?
2. Temporarily replace the queryset in `note_edit` with `get_object_or_404(Note, pk=pk)` (no Q filter), repeat the IDOR test, and make sure Olena now gets `302` instead of `404`. Then restore the protection.

### Try it yourself { #try-yourself }

1. **Basic:** run `docker compose up --build`, register a new user, test Password Reset: find the email in `docker compose logs web` and change the password.
2. **Intermediate:** create a group «My team» and add `demo_taras`. Create a note with this group, log in as `demo_taras` and make sure the note is in `/notes/`.
3. **Exploratory:** DevTools → Application → Cookies after logging in: `sessionid` must have `HttpOnly ✓`. In the Console, `document.cookie` does not contain `sessionid`.

**Success criteria:** the IDOR test gives `404` for other users' personal objects; a group member sees the shared note; the link from the email opens the new password form, and opening it again gives `validlink` = `False`; the 29 tests from the "Check" section pass.

## Summary { #summary }

| Concept | Where in the code |
|-----------|-----------|
| AuthN vs AuthZ | `views.py`: `@login_required` + access Q filter + `note.user != request.user` for editing |
| Middleware chain | `settings.py`: `MIDDLEWARE`, order Session → Auth |
| Session flow | `settings.py`: `SESSION_COOKIE_*` + `django.contrib.sessions` |
| Login/Logout | `templates/registration/login.html` + `accounts/` → `django.contrib.auth.urls` |
| POST logout | `templates/layouts/dashboard.html`: `<form method="post" action="{% url 'logout' %}">` |
| Password Reset | `templates/registration/password_reset_*.html` (5 templates) |
| DEV email | `EMAIL_BACKEND` = `console` → `docker compose logs -f web`, link `/accounts/reset/...` |
| Password Change | `templates/registration/password_change_*.html` |
| IDOR protection | personal objects: `get_object_or_404(Model, pk=pk, user=...)`; shared: Q filter + owner check |
| 404, not 403 | do not reveal that someone else's object exists |
| Group FK SET_NULL | `models.py`: `Note.group`, `ShoppingList.group` |
| Q filter | `selectors.py`: <code>Q(user=user) &#124; Q(group__in=user_groups)</code> |
| N+1 protection | `selectors.py`: `select_related('notebook', 'group')`, `prefetch_related('tags')` |
| Group CRUD | `services.py`: `create_group`, `add_user_to_group`, `remove_user_from_group`, `delete_group` |
| 3-action POST | `views.py` `group_detail`: `action='add'/'remove'/'leave'` |
| Group owner | `models.py`: `GroupOwnership`; `selectors.py`: `get_group_owner`, `can_manage_group`; migration `0005_groupownership` |
| JS escaping | `group_detail.html`: `onclick` with <code>&#124;escapejs</code> |
| One shopping-list access rule | `selectors.py`: `shopping_list_access_q()` |
| SET_NULL on group deletion | `notes_app/templates/notes_app/group_confirm_delete.html`: explains that the notes will become personal |
| Security settings | `settings.py`: `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE`, `X_FRAME_OPTIONS`, `DEBUG` from the `DJANGO_DEBUG` variable |
| Hosts and HTTPS | `settings.py`: `ALLOWED_HOSTS` from `DJANGO_ALLOWED_HOSTS`; `DJANGO_SECURE` / `DJANGO_HSTS_SECONDS` / `DJANGO_SSL_REDIRECT` |
| ngrok CSRF | `settings.py`: `CSRF_TRUSTED_ORIGINS` from `NGROK_DOMAIN` |
| PBKDF2 passwords | `auth_user.password`: `pbkdf2_sha256$1000000$salt$hash` |

## Self-check { #self-check }

1. Why does someone else's note give `404` and not `403`?
2. What does `@login_required` check, and what does it NOT check?
3. Why does `GET /accounts/logout/` return `405`?
4. What happens to notes tagged with a group if the group is deleted?
5. Why does `sessionid` need `HttpOnly`?
6. Why does a group member get `403` when trying to delete the group, while an outsider gets `404` on the group page?
7. Why is `{{ group.name }}` inside `onclick="confirm('...')"` dangerous even though Django escapes HTML?
8. What is dangerous about `ALLOWED_HOSTS = ['*']` together with `USE_X_FORWARDED_HOST = True`?

??? success "Answers"

    1. `403` says "the object exists, but it is not yours": an attacker iterating over `pk` values learns which ids exist. `404` is the same for "does not exist" and "not yours".
    2. Only AuthN: that the user is logged in. Whether they have the right to a specific object (AuthZ) is decided by the queryset filtered by `user` / groups.
    3. Logging out changes state, so since Django 5.0 `LogoutView` accepts only POST with a CSRF token. A GET logout could be triggered from someone else's page.
    4. `on_delete=SET_NULL`: `group_id` becomes `NULL`, and the notes stay with their owners as personal notes. The group's chat messages (`ChatMessage.group`, `CASCADE`) are deleted.
    5. JavaScript on the page (including code injected through XSS) cannot read the cookie via `document.cookie`, so it cannot steal the session.
    6. The member already sees the group, so there is no point hiding it: `403` honestly says "this action is not for you" (only the owner manages). For an outsider `group_detail` returns `404` so as not to reveal that the group exists.
    7. The browser HTML-decodes the attribute value (`&#x27;` → `'`) and only then runs the JS — the quote closes the string and the rest of the name runs as code. `|escapejs` turns characters into `\uXXXX`, which JS reads as text inside the string.
    8. An attacker sends a password reset request for the victim with `X-Forwarded-Host: evil.example`; Django builds the link from that host, and the email with the token points to the attacker's site. With a list of domains Django answers `400`.

## What's next { #next }

**Growth point.** Someone else's note now gives `404`, and you have just checked it by hand: you logged in as two users and opened several addresses. Tomorrow Dmytro changes one selector. Who will go through all those addresses again?

[Step 6. Testing](../06_testing/index.md): the test pyramid: models, services, forms, views, consumers, Selenium and CI.
