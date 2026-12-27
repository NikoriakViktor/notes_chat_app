---
title: "Безпека Django-проєкту: хто бачить нотатки, IDOR, WebSocket"
description: "Користувач бачить лише свої нотатки й нотатки своїх груп: це перевіряє кожен selector. Чужа нотатка повертає 404."
---

# Безпека Django-проєкту: хто бачить нотатки, IDOR, WebSocket

**Коротко.** Користувач бачить лише свої нотатки й нотатки своїх груп: це перевіряє кожен selector. Чужа нотатка повертає `404`. У чаті членство в групі перевіряється і під час підключення, і для кожного повідомлення.

Що вже є: усі функції застосунку. Що додає ця сторінка: **модель безпеки** — хто що бачить: вхід, IDOR, Q-фільтр груп, WebSocket.

---

## Автентифікація

Django built-in auth: `django.contrib.auth`.

| URL | Механізм |
|-----|---------|
| `/accounts/login/` | `LoginView` (built-in) |
| `/accounts/logout/` | `LogoutView` (built-in) |
| `/accounts/password_change/` | `PasswordChangeView` (built-in) |
| `/register/` | кастомний view у `notes_app/views.py` |

`@login_required` або `LoginRequiredMixin` захищає всі views окрім `register`, `login`, `index`.

---

## Авторизація і IDOR захист

Всі об'єктні запити використовують scoped QuerySet — ніколи просто `Note.objects.get(pk=pk)`.

### Патерн доступу через selectors і views

```python
# notes_app/selectors.py — read: owner або group member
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
# notes_app/views.py — edit/delete: знаходимо серед доступних, змінювати може тільки owner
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

`get_note_detail` піднімає `Note.DoesNotExist` → view перетворює його на `Http404`.
Для списків покупок одне правило читання винесено в `selectors.shopping_list_access_q(user)`
(owner, `shared_with` або учасник групи); його використовують `get_shopping_list_detail` і `shop_item_toggle`.
Фільтри з `OR` через M2M (`shared_with`) завжди мають `.distinct()` — інакше `get()` падає з `MultipleObjectsReturned`.

### Що захищає

| Загроза | Захист |
|---------|--------|
| IDOR (чужа нотатка за pk) | scoped queryset по `user=user` |
| Читання чужих group notes | queryset включає `group__in=user_groups` |
| Редагування чужого об'єкту | тільки `Q(user=user)` для mutable ops |
| Масове призначення тегів | `tag_ids` фільтруються: `Tag.objects.filter(id__in=tag_ids, user=user)` |
| Учасник групи змінює чужу нотатку через API | `NoteViewSet.pin`: `note.user_id != request.user.id` → DRF `PermissionDenied` (403) |
| Учасник групи виключає інших або видаляє групу | `selectors.can_manage_group()` → `PermissionDenied` (403) |
| Open redirect через `?next=` | `url_has_allowed_host_and_scheme()` у `tag_create` |

---

## Групове ділення

| Модель | Механізм |
|--------|---------|
| `Note` | `group = FK(Group, SET_NULL)` — члени групи бачать нотатку |
| `ShoppingList` | `group = FK(Group, SET_NULL)` **і** `shared_with = M2M(User)` |
| `TodoList` | `shared_with = M2M(User)` — пряме ділення з користувачами |
| `ChatMessage` | через Group — тільки члени групи підключаються до чату |

### Власник групи: `GroupOwnership`

Вбудований `Group` не має поля «власник», тому `notes_app/models.py` додає модель `GroupOwnership`
(`group = OneToOneField(Group, CASCADE, related_name='ownership')`, `owner = FK(User, SET_NULL, null=True)`),
міграція `0005_groupownership`.

| Дія | Хто може |
|-----|----------|
| бачити групу, нотатки, чат | будь-який учасник |
| додати учасника | будь-який учасник |
| покинути групу | будь-який учасник |
| виключити іншого учасника | власник або superuser (`selectors.can_manage_group`) |
| видалити групу (і з нею, через CASCADE, історію чату) | власник або superuser |

- `services.create_group()` робить творця власником в одній транзакції.
- `services.remove_user_from_group()`: якщо виходить власник — власність переходить учаснику з найменшим `pk`; якщо учасників немає — `owner = None`.
- Групи, створені до міграції, власника не мають: керувати ними може лише superuser (у т. ч. призначити власника в admin, `GroupOwnershipAdmin`).

---

## WebSocket авторизація

Перевірка відбувається на трьох рівнях:

1. **Origin** — `notes_project/asgi.py` обгортає WebSocket-стек в `AllowedHostsOriginValidator`:
   handshake зі сторінки чужого домену (заголовок `Origin` не з `ALLOWED_HOSTS`) відхиляється ще до consumer'а.
   Це захист від Cross-Site WebSocket Hijacking.
2. **`GroupChatConsumer.connect()`** — `scope["user"].is_authenticated` і `check_access(group_pk, user)` через
   `database_sync_to_async`. Відмова — `reject(code)`: `accept()`, потім `close(code=4001/4003/4004)`, без `group_add()` і без history.
   Так браузер отримує причину в `event.code`, а `group_chat.js` не перепідключається.
3. **Повторна перевірка на відкритому з'єднанні:**
    - `receive()` викликає `check_access()` перед збереженням кожного повідомлення → не учасник → `close(code=4003)`, групи немає → `close(code=4004)`;
    - `services.remove_user_from_group()` після коміту (`transaction.on_commit`) надсилає в channel layer подію
      `member.removed` → `member_removed()` закриває сокет саме цього користувача з кодом `4003`;
    - `services.delete_group()` надсилає `group.deleted` → `group_deleted()` закриває всі сокети групи з кодом `4004`.

| Код закриття | Коли |
|--------------|------|
| `4001` | анонім під час `connect()` |
| `4003` | не учасник під час `connect()` або доступ відкликано (виключили, вийшов з групи) |
| `4004` | групи немає під час `connect()` або її видалено |

---

## CSRF

Django CSRF middleware активна за замовчуванням (`CsrfViewMiddleware` у `MIDDLEWARE`).

WebSocket з'єднання не підлягають CSRF (окремий протокол); авторизація через session cookie.

---

## `DebugExceptionMiddleware`

!!! warning "Лише для розробки"
    `notes_project/middleware.py` реалізує `DebugExceptionMiddleware`, який повертає повний traceback у браузер.
    У `notes_project/settings.py` він додається в `MIDDLEWARE` **лише всередині `if DEBUG:`**, тому з `DJANGO_DEBUG=0` не активний.
    Ніколи не вмикай `DEBUG` у production: traceback розкриває шляхи, версії і значення змінних.
    Так само view не повинні перехоплювати `Exception`, щоб повернути traceback:
    при `DEBUG=False` Django сам віддає стандартну сторінку 500 і пише помилку в лог.

---

## Паролі та SECRET_KEY

- Паролі хешуються Django PBKDF2 за замовчуванням.
- `SECRET_KEY` читається з environment variable (`.env` → `docker-compose.yml`).
- `DEBUG` читається з `DJANGO_DEBUG` (`"1"` → `True`, за замовчуванням `False`).
- `ALLOWED_HOSTS` читається з `DJANGO_ALLOWED_HOSTS` (через кому); до нього додаються `WEB_HOST` і `NGROK_DOMAIN`, якщо задані. `'*'` не використовується.
- Secure cookies і HSTS вмикаються `DJANGO_SECURE=1` (`DJANGO_HSTS_SECONDS`, `DJANGO_SSL_REDIRECT`). Перевірка: `python manage.py check --deploy`.

Перевіряють тести `GroupOwnershipViewTest`, `GroupShoppingListAccessTest`, `GroupChatAccessRevokedTest`, `WebSocketOriginTest`.

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| `Note.objects.get(pk=pk)` без фільтра за користувачем | IDOR: чужа нотатка за `pk` | scoped QuerySet `Q(user=user) \| Q(group__in=user_groups)` |
| `OR`-фільтр через M2M без `.distinct()` | дублікати рядків, `get()` → `MultipleObjectsReturned` | `.distinct()` |
| `?next=` без перевірки | open redirect на чужий сайт | `url_has_allowed_host_and_scheme()` |
| API-дія без перевірки власника | учасник групи змінює чужу нотатку | `note.user_id != request.user.id` → `PermissionDenied` |
| керувати групою може будь-який учасник | видалення групи з усією історією чату | `GroupOwnership` + `can_manage_group()` |
| членство перевіряється лише в `connect()` | виключений учасник далі пише в чат | `check_access()` у `receive()` + подія `member.removed` |
| відмова через `close()` до `accept()` | браузер бачить `1006`, клієнт перепідключається без кінця | `accept()` + `close(code=4001/4003/4004)` |
| view перехоплює `Exception` і віддає traceback | витік шляхів, версій, змінних | не перехоплювати; при `DEBUG=False` Django віддає сторінку 500 |

**Документація:**

- [Безпека в Django](https://docs.djangoproject.com/en/5.2/topics/security/), [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [`DEBUG`](https://docs.djangoproject.com/en/5.2/ref/settings/#debug), [Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
- [Q-об'єкти](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects), [`distinct()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#distinct), [`MultipleObjectsReturned`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#multipleobjectsreturned)
- [`OneToOneField`](https://docs.djangoproject.com/en/5.2/ref/models/fields/#onetoonefield), [`Group`](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/#group-model), [Міграції](https://docs.djangoproject.com/en/5.2/topics/migrations/), [`on_commit`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)
- [`LoginView` і `next`](https://docs.djangoproject.com/en/5.2/topics/auth/default/#django.contrib.auth.views.LoginView), [OWASP: Unvalidated Redirects](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)
- [DRF permissions](https://www.django-rest-framework.org/api-guide/permissions/), [Channels security](https://channels.readthedocs.io/en/stable/topics/security.html), [Channels authentication](https://channels.readthedocs.io/en/stable/topics/authentication.html)

---

**Далі →** [Налаштування](setup.md) — як підняти все це в себе.
