---
title: "Безпека Django: вхід, сесії, права, JWT і OWASP Top 10"
description: "Безпека Django починається з двох питань: хто цей користувач і що йому можна. Перше вирішують вхід, сесія або JWT, друге – права, групи й перевірка власника."
---

# Безпека Django: вхід, сесії, права, JWT і OWASP Top 10

**Коротко.** Безпека Django починається з двох питань: хто цей користувач і що йому можна. Перше вирішують вхід, сесія або JWT, друге – права, групи й перевірка власника. Далі частина пояснює CSRF, XSS, SQL-ін'єкції та OWASP Top 10.

**Де ми в історії.** Нотатки Дмитра вже живуть у базі, їх зручно додавати через форми, а код розкладено по selectors і services. Тепер застосунком хочуть користуватися ще двоє: мама Олена — для списку покупок і нагадувань, і друг Тарас — для спільних нотаток їхньої групи «Команда». Отже, кожен має входити під своїм іменем і бачити лише своє, а спільне — тільки через групу. Ця частина пояснює, як Django відповідає на два питання: «хто ти?» і «що тобі можна?».

**Authentication (AuthN):** хто ти? → перевірка credentials → сесія.
**Authorization (AuthZ):** що ти маєш право робити? → object-level permissions.

`@login_required` — це тільки AuthN. Без object-level permission → IDOR-вразливість.

**Передумови:** Частини II, VI.
**Рівень:** Intermediate → Advanced.

---

## Розділи

| Документ | Що вивчимо |
|----------|-----------|
| [Автентифікація](auth_basics_full.md) | `authenticate()`, `login()`, `logout()`, `request.user`, password hashing |
| [Сесії](sessions_flow_full.md) | session engine, `SESSION_COOKIE_HTTPONLY`, `CSRF_COOKIE_SECURE`, lifecycle |
| [Права доступу](permissions_full.md) | `@login_required`, object-level permission, `Q`-scoped QuerySet, IDOR |
| [JWT і токени для API](jwt_tokens_full.md) | сесія vs токен, будова JWT, access і refresh, `djangorestframework-simplejwt`, blacklist |
| [Архітектура безпеки Django](django_security_architecture_full.md) | middleware order, CSRF, clickjacking, XSS, SQL injection |
| [Основи безпеки](security_foundations_full.md) | CIA тріада, threat modeling, принцип найменших привілеїв |
| [Типові помилки](security_misconceptions_full.md) | `@login_required` ≠ permission, публічний `pk`, масове призначення |
| [OWASP Top 10](owasp_top_10_full.md) | A01–A10: Injection, Broken Auth, XSS, IDOR, Misconfig, ... |
| [Zero Trust](zero_trust_full.md) | "ніколи не довіряй, завжди перевіряй", network perimeter myth |
| [SIEM](siem_full.md) | логування подій безпеки, аналіз інцидентів |

---

## Ключові концепти

**IDOR (Insecure Direct Object Reference):**

```python
# ❌ ВРАЗЛИВО: будь-який залогінений user може читати чужу нотатку
@login_required
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk)  # pk=42 → чужа нотатка!
    return render(request, 'note_detail.html', {'note': note})

# ✅ БЕЗПЕЧНО: Q-scoped queryset
@login_required
def note_detail(request, pk):
    note = selectors.get_note_detail(user=request.user, note_id=pk)
    if not note:
        raise Http404
    return render(request, 'note_detail.html', {'note': note})
```

**Q-filter у selector — захист від IDOR:**

```python
# selectors.py
def get_note_detail(user, note_id):
    user_groups = user.groups.all()
    return Note.objects.filter(
        Q(user=user) | Q(group__in=user_groups),
        pk=note_id
    ).select_related('notebook', 'group').prefetch_related('tags').first()

def get_note_for_edit(user, pk):
    # ред/видалення — тільки власник (не group members)
    return Note.objects.filter(user=user, pk=pk).first()
```

**Session lifecycle:**

```text
POST /accounts/login/ (username, password)
  → authenticate() → User або None
  → login(request, user)
      → create session: {_auth_user_id: 42, ...} → DB/cache
      → Set-Cookie: sessionid=abc123; HttpOnly; SameSite=Lax
  → redirect /

GET /notes/ (Cookie: sessionid=abc123)
  → SessionMiddleware: session['_auth_user_id'] = 42
  → AuthenticationMiddleware: request.user = User(pk=42)
  → @login_required → OK
```

**Матриця дозволів Notes Chat App:**

| Об'єкт | Читання | Редагування/Видалення |
|--------|---------|----------------------|
| Note | `owner OR group member` | `owner only` |
| Notebook / Tag | `owner` | `owner` |
| TodoList | `owner OR shared_with` | `owner` |
| ShoppingList | `owner OR shared_with OR group` | `owner` |
| ChatMessage | `group members (WS)` | — |
| Group (виключити учасника, видалити групу) | `group members` | `owner` (`GroupOwnership`) або superuser |

**Security settings у Notes Chat App:**

```python
# settings.py
SESSION_COOKIE_HTTPONLY = True    # JS не може читати cookie
SESSION_COOKIE_SAMESITE = 'Lax'  # захист від CSRF через cookie
X_FRAME_OPTIONS         = 'DENY'  # clickjacking захист

# HTTPS-налаштування вмикаються через env (DJANGO_SECURE=1 на сервері з HTTPS):
_SECURE = os.environ.get("DJANGO_SECURE", "0") == "1"
SESSION_COOKIE_SECURE = _SECURE   # session cookie тільки по HTTPS
CSRF_COOKIE_SECURE    = _SECURE   # CSRF cookie тільки по HTTPS
SECURE_SSL_REDIRECT   = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"  # HTTP → HTTPS (якщо не робить nginx)
```

Через env, бо локально сайт працює по `http://`, а cookie з прапорцем `Secure` браузер по HTTP не надсилає.
Документація: [SSL/HTTPS](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https), [`SESSION_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#session-cookie-secure), [`CSRF_COOKIE_SECURE`](https://docs.djangoproject.com/en/5.2/ref/settings/#csrf-cookie-secure), [`SECURE_SSL_REDIRECT`](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-ssl-redirect).

**WebSocket аутентифікація:**

```python
# consumers.py
async def connect(self):
    user = self.scope['user']
    if not user.is_authenticated:
        await self.reject(4001)  # ← anonymous → відмова з кодом
        return
    self.group_pk = int(self.scope['url_route']['kwargs']['group_pk'])
    access = await self.check_access(self.group_pk, user)
    if access != 'ok':          # ← групи немає (4004) / не член групи (4003)
        await self.reject(4004 if access == 'not_found' else 4003)
        return
    ...
    await self.accept()

async def reject(self, code):
    # accept() + close(code): браузер бачить код причини, а не 1006
    await self.accept()
    await self.close(code=code)
```

---

## Де це у Notes Chat App

| Файл | Що показує |
|------|-----------|
| `notes_app/views.py` | `@login_required` на всіх view, `Http404` при None з selector |
| `notes_app/selectors.py` | `Q(user=user) \| Q(group__in=...)` — core IDOR захист |
| `notes_app/consumers.py` | `check_access()` у `connect()` і повторно в `receive()`; відмова — `close(code=4001/4003/4004)` |
| `notes_project/asgi.py` | `AllowedHostsOriginValidator` — перевірка `Origin` для WebSocket |
| `notes_project/settings.py` | `SESSION_COOKIE_HTTPONLY`, `X_FRAME_OPTIONS`, `SECURE_SSL_REDIRECT` |
| `notes_app/tests/test_views.py` | IDOR-тести: alice не може читати bob's note |

---

## Зв'язок з іншими частинами

```text
Частина VII: @login_required + Q-scoped selector
  → Частина VIII: IDOR test (alice GET /notes/bob_pk/ → 404)
  → Частина IX: WebSocket connect() → check_access()
```

**Zero to Hero:** [Крок 5. Auth і безпека](../tutorials/05_auth_and_security/index.md) — додавання auth до notes_chat_app, перший IDOR-тест.

**Lab:** написати bug (без object-level permission) → написати тест що його ловить → виправити.

---

## Контрольні питання

- Яка різниця між AuthN і AuthZ? Що з них перевіряє `@login_required`?
- Що таке IDOR? Наведи приклад вразливого коду і виправленого.
- Чому `Q(user=user) | Q(group__in=user_groups)` захищає від IDOR при читанні?
- Чому для редагування/видалення використовується тільки `Q(user=user)` без `Q(group...)`?
- Що таке `HttpOnly` у cookie? Від якої атаки захищає?
- Що Django перевіряє при кожному запиті через `CsrfViewMiddleware`?
- Чому `SecurityMiddleware` повинен бути першим у `MIDDLEWARE`?

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| `ALLOWED_HOSTS = ['*']` | Django приймає будь-який `Host`, отруєні посилання (напр., у листі скидання пароля) | явний список у `DJANGO_ALLOWED_HOSTS` |
| `SESSION_COOKIE_SECURE = True` прямо в коді | локально по `http://` не вдається увійти | `DJANGO_SECURE=1` лише на сервері з HTTPS |
| керувати групою може будь-який учасник | учасник виключає інших або видаляє групу разом з історією чату | `GroupOwnership` + `selectors.can_manage_group()` → `PermissionDenied` |
| WebSocket без перевірки `Origin` | чужий сайт відкриває чат від імені користувача (CSWSH) | `AllowedHostsOriginValidator` в `asgi.py` |
| членство перевіряється лише в `connect()` | виключений учасник далі пише в чат | `check_access()` і в `receive()` |

Документація: [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [Host header](https://docs.djangoproject.com/en/5.2/topics/security/#host-headers-virtual-hosting), [`Group`](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/#group-model), [`PermissionDenied`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#permissiondenied), [Channels security](https://channels.readthedocs.io/en/stable/topics/security.html).

---

**Далі →** [Автентифікація](auth_basics_full.md) — почни з різниці між «хто ти?» і «що тобі можна?»: на ній тримається решта частини.

Після частини — [Частина VIII. Testing і Quality](../08_testing_and_quality/README.md): як довести, що все правильно.
