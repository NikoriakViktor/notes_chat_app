---
title: "JWT у Django REST Framework: автентифікація і права доступу"
description: "JWT – це підписаний токен для входу в API без cookie. Як додати simplejwt до Django REST Framework: access, refresh, запити curl, тести й помилки."
---

# JWT у Django REST Framework: автентифікація і права доступу

**Коротко.** JWT – це підписаний токен, з яким мобільний застосунок входить в API без cookie. У Django REST Framework його додає `djangorestframework-simplejwt`: клієнт отримує короткий access і довгий refresh, а кожен запит надсилає із заголовком `Authorization: Bearer`.

Що вже є: сесії й права для браузера. Що додає ця сторінка: **токен замість cookie** — для клієнтів без браузера, як-от мобільний застосунок Тараса. CSRF і XSS тут лише згадуються; що це за атаки, пояснюють [Архітектура безпеки](django_security_architecture_full.md) і [Основи безпеки](security_foundations_full.md) далі в цій частині.

> **Для кого:** читачі, які вже мають REST API на DRF ([REST API: Django REST Framework](../06_application_architecture/drf_rest_api_full.md)) з входом через сесію і хочуть відкрити його мобільному застосунку, боту чи фронтенду на іншому домені.
>
> **Головне питання глави:** чим токен відрізняється від сесії, як влаштований JWT і як підключити його до DRF через `djangorestframework-simplejwt`.
>
> **Передумови:** [Автентифікація](auth_basics_full.md), [Сесії](sessions_flow_full.md), [REST API: Django REST Framework](../06_application_architecture/drf_rest_api_full.md).
> **Рівень:** Intermediate → Advanced.
> **Пов'язані глави:** [Права доступу](permissions_full.md), [OWASP Top 10](owasp_top_10_full.md), [Архітектура безпеки Django](django_security_architecture_full.md).

!!! info "Стан коду"
    У Notes Chat App JWT **не підключено**: API в `notes_app/api.py` використовує `SessionAuthentication` — той самий вхід, що й HTML-частина (`REST_FRAMEWORK` у `notes_project/settings.py`), а `djangorestframework-simplejwt` немає в `requirements.txt`. Код і вивід нижче — з **окремого мінімального проєкту** (Django 5.2.20, DRF 3.18.3, djangorestframework-simplejwt 5.5.1, SQLite): тести й `curl` справді запускались. Як підключити JWT до Notes Chat App — у розділі [«JWT у Notes Chat App»](#notes-chat-app).

---

## Яку проблему вирішує тема { #problem }

API Notes Chat App пускає того, хто увійшов через `/accounts/login/`: браузер отримує cookie `sessionid` і сам надсилає її з кожним запитом, а для `POST` ще й CSRF-токен. Для сторінок на тому самому домені це ідеально.

Тепер до API приходять інші клієнти:

- **мобільний застосунок** — у нього немає браузера, cookie і форми логіну Django;
- **Telegram-бот чи скрипт** — їм незручно розбирати HTML-форму і CSRF;
- **фронтенд на іншому домені** (`app.example.com` → `api.example.com`) — cookie між доменами обмежені політиками браузера.

Усім їм потрібен спосіб сказати «це я» **в самому запиті**, без cookie: заголовок `Authorization`. Те, що в ньому передають, — **токен**.

---

## Ментальна модель { #mental-model }

**Сесія — номерок у гардеробі.** Сервер тримає список «номерок 7 → пальто Аліси». На номерку нічого не написано; щоб дізнатись, чий він, сервер щоразу дивиться в список (таблиця `django_session`).

**JWT — посвідчення з печаткою.** На ньому написано «Аліса, дійсне до 12:15» і стоїть печатка, яку вміє ставити лише сервер (підпис ключем `SECRET_KEY`). Перевірити посвідчення можна без жодного списку — досить перевірити печатку і термін.

| | Сесія (cookie `sessionid`) | JWT (заголовок `Authorization: Bearer ...`) |
|---|---|---|
| Де зберігається стан | на сервері, у `django_session` | у самому токені |
| Як перевіряється | запит до сховища сесій | перевірка підпису і `exp`, без БД |
| Як передається | браузер сам надсилає cookie | клієнт сам додає заголовок |
| CSRF | потрібен захист | не потрібен: браузер не додає заголовок сам |
| Вийти / відкликати | видалити сесію — діє миттєво | токен дійсний до `exp`; для відкликання — blacklist |
| Кому підходить | браузер на тому самому домені | мобільні, боти, сторонні клієнти, інші домени |

Через неможливість миттєво відкликати JWT токенів **два**:

- **access** — короткий (тут 15 хвилин), ходить з кожним запитом;
- **refresh** — довгий (тут 7 днів), ходить лише на `/api/token/refresh/`, щоб отримати новий access.

Якщо access вкрали — у зловмисника 15 хвилин. Refresh надсилається рідко й лише на одну адресу, тому його легше захистити.

```mermaid
sequenceDiagram
    participant C as Клієнт (мобільний)
    participant T as /api/token/
    participant A as /api/notes/
    participant R as /api/token/refresh/

    C->>T: POST username + password
    T-->>C: 200 {access, refresh}
    C->>A: GET + Authorization: Bearer access
    A-->>C: 200 [нотатки]
    Note over C,A: минуло 15 хвилин, access прострочений
    C->>A: GET + Bearer access
    A-->>C: 401 token_not_valid
    C->>R: POST {refresh}
    R-->>C: 200 {access}
    C->>A: GET + Bearer новий access
    A-->>C: 200 [нотатки]
```

---

## Як влаштований JWT { #anatomy }

JWT — три частини в Base64URL, через крапку: `header.payload.signature`.

```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9      ← header:  {"alg": "HS256", "typ": "JWT"}
.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhw...  ← payload: дані (claims)
.617t-j3az9bCD_csIPEuh82pwJgmjwZK6Fxkg... ← signature: HMAC-SHA256(header.payload, SECRET_KEY)
```

Payload справжнього access-токена з прикладу нижче, розкодований:

```text
{'token_type': 'access', 'exp': 1796430892, 'iat': 1796429992, 'jti': 'b365f8bbadbf4a7996bc1db9d30445d7', 'user_id': '1'}
```

| Claim | Що означає |
|---|---|
| `token_type` | `access` чи `refresh` — simplejwt не прийме refresh замість access |
| `exp` | коли закінчується (Unix-час); `exp - iat = 900` с = 15 хвилин |
| `iat` | коли видано |
| `jti` | унікальний id токена — по ньому працює blacklist |
| `user_id` | чий токен; DRF за ним знаходить `request.user` |

!!! warning "Payload не зашифрований"
    Його розкодує будь-хто, як ми щойно зробили. Підпис гарантує лише, що payload **ніхто не змінив**. Паролів, email, ролей «для зручності» в JWT не кладуть.

---

## Мінімальний незалежний приклад { #example }

Той самий проєкт `api_project`, що в главі [Кешування в Django](../06_application_architecture/django_cache_full.md): модель `Note(user, title, is_pinned)`.

### Встановлення і налаштування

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

- `JWTAuthentication` **першим**: тоді запит без облікових даних отримує `401` із заголовком `WWW-Authenticate: Bearer realm="api"`, а не `403` (див. «Очікують `401`, отримують `403`» у [главі про DRF](../06_application_architecture/drf_rest_api_full.md)).
- `SessionAuthentication` лишається: Browsable API і адмінка далі працюють через вхід у браузері.
- `"rest_framework_simplejwt"` в `INSTALLED_APPS` потрібен для перекладів повідомлень і, пізніше, для blacklist.

### Маршрути для токенів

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

Самі view API **не змінюються**: `request.user` для них однаковий, звідки б він не прийшов — із сесії чи з токена.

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

### Сесія через `curl`

Сервер `python manage.py runserver 8765`, користувач `alice` з паролем `pass-alice`. Токени скорочено `…`.

Без токена:

```text
$ curl -i http://127.0.0.1:8765/api/notes/
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer realm="api"
{"detail":"Authentication credentials were not provided."}
```

Отримати пару токенів:

```text
$ curl -X POST http://127.0.0.1:8765/api/token/ \
       -H 'Content-Type: application/json' \
       -d '{"username":"alice","password":"pass-alice"}'
{"refresh":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIs…","access":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwi…"}
```

Створити і прочитати нотатки з access-токеном:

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

Оновити access за refresh-токеном:

```text
$ curl -X POST http://127.0.0.1:8765/api/token/refresh/ \
       -H 'Content-Type: application/json' -d "{\"refresh\":\"$REFRESH\"}"
{"access":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tl…"}
```

Підроблений або зіпсований токен:

```text
$ curl -i http://127.0.0.1:8765/api/notes/ -H "Authorization: Bearer abc"
HTTP/1.1 401 Unauthorized
{"detail":"Given token not valid for any token type","code":"token_not_valid","messages":[{"token_class":"AccessToken","token_type":"access","message":"Token is invalid"}]}
```

### Тести

`APIClient.credentials()` додає заголовок до всіх наступних запитів тестового клієнта:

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

`CacheTests` — тести з глави [Кешування в Django](../06_application_architecture/django_cache_full.md#example), той самий проєкт.

---

## JWT у Notes Chat App { #notes-chat-app }

Що зміниться, якщо підключити JWT до API нотаток. Це **вправа**: у коді проєкту цих змін немає.

1. `djangorestframework-simplejwt` — у `requirements.txt` поруч із `djangorestframework`.
2. `"rest_framework_simplejwt"` — в `INSTALLED_APPS`.
3. У `REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]` — `JWTAuthentication` першим, `SessionAuthentication` другим: HTML-частина, адмінка і Browsable API працюють як раніше.
4. Блок `SIMPLE_JWT` з часом життя токенів.
5. У `notes_project/urls.py` поруч із `path("api/", include(router.urls))` — `api/token/` і `api/token/refresh/`.
6. `notes_app/api.py` **не змінюється**: `NoteViewSet` бере `request.user` і далі віддає його в selectors і services, тож захист від IDOR (чужа нотатка → `404`) працює і з токеном.
7. Тест `test_login_required` у `notes_app/tests/test_api.py` чекає `403` — після кроку 3 анонім отримає `401`. Тест треба оновити: це очікувана зміна поведінки, а не регресія.

Що **не** чіпати:

- **WebSocket-чат.** `AuthMiddlewareStack` в `asgi.py` читає сесійну cookie з handshake. Браузер не вміє додати заголовок `Authorization` до WebSocket, тому чат лишається на сесії.
- **HTML-views.** Вони працюють з формами і `@login_required`, JWT їм нічого не дає.

---

## Типові помилки { #mistakes }

### 1. Access-токен на дні

`ACCESS_TOKEN_LIFETIME=timedelta(days=30)` — «щоб не морочитись з refresh». Тепер вкрадений токен працює місяць, і відкликати його нічим. Access — хвилини, refresh — дні.

### 2. JWT у `localStorage` браузерного фронтенду

Будь-який XSS на сторінці читає `localStorage` і забирає токен. Для браузера на тому самому домені краще лишити сесію (`HttpOnly` cookie, JavaScript її не бачить). JWT — для клієнтів, у яких немає браузера.

### 3. Чутливі дані в payload

Payload лише закодований, не зашифрований. Email, телефон, ролі в ньому прочитає кожен, хто побачив токен.

### 4. Logout, який нічого не робить

Клієнт «виходить» — видаляє токен у себе. Але сам токен дійсний до `exp`. Для справжнього виходу — `rest_framework_simplejwt.token_blacklist` в `INSTALLED_APPS`, `ROTATE_REFRESH_TOKENS` і `BLACKLIST_AFTER_ROTATION` у `SIMPLE_JWT` і view, що додає refresh у blacklist.

### 5. Слабкий або спільний `SECRET_KEY`

Простим HS256-підписом токени підписує `SECRET_KEY`. Хто його знає, той випускає токени від імені будь-кого. Ключ — лише зі змінної середовища, різний для dev і production. Зміна ключа робить недійсними всі видані токени, а заразом і всі сесії.

### 6. Чекають `403`, отримують `401` (або навпаки)

Код для аноніма залежить від **першого** класу автентифікації. `JWTAuthentication` задає `WWW-Authenticate` → `401`; `SessionAuthentication` не задає → `403`.

---

## Debugging { #debugging }

| Симптом | Причина | Що зробити |
|---|---|---|
| `401 Authentication credentials were not provided.` з токеном | заголовок не дійшов: `Bearer` з помилкою, nginx чи проксі прибрав `Authorization` | перевір `AUTH_HEADER_TYPES`; `curl -v` показує, що реально надіслано |
| `401 token_not_valid`, `Token is expired` | минув `exp` access-токена | `POST /api/token/refresh/` |
| `401 token_not_valid`, `Token is invalid` | токен зіпсовано або підписано іншим `SECRET_KEY` | перевір, що dev-токен не надсилається на production |
| `401` на `/api/token/` | невірні логін або пароль, або `is_active=False` | `authenticate()` у `manage.py shell` |
| з токеном усе гаразд, але `404` | токен чужого користувача: selector не бачить нотатку | так і задумано — див. IDOR у [Права доступу](permissions_full.md) |

Розкодувати payload, щоб перевірити `exp` і `user_id`:

```python
import base64, json
payload = token.split(".")[1]
payload += "=" * (-len(payload) % 4)
print(json.loads(base64.urlsafe_b64decode(payload)))
```

---

## Security implications { #security }

- **Лише HTTPS.** Токен у заголовку — це пароль на 15 хвилин. Через HTTP його побачить кожен у мережі.
- **Короткий access, ротація refresh** з blacklist для довгих сесій.
- **Обмеження частоти на `/api/token/`** — DRF throttling (`AnonRateThrottle`) від перебору паролів (OWASP A07).
- **Токен не замінює перевірку доступу.** JWT відповідає на «хто ти?» (AuthN). «Що тобі можна?» (AuthZ) — як і раніше, selectors з `Q(user=user) | Q(group__in=…)` ([Права доступу](permissions_full.md), OWASP A01).
- **Не логувати заголовок `Authorization`** — логи читає більше людей, ніж базу.

---

## Performance implications { #performance }

- `JWTAuthentication` перевіряє підпис без звернення до сховища сесій, але потім **один запит** за `User` (`user_id` з payload). Порівняно з сесією, де запитів два (`django_session` + `auth_user`), різниця невелика.
- Blacklist повертає запит до БД на кожне оновлення токена — це ціна відкликання.
- Головна вигода JWT — не швидкість, а **незалежність від cookie і домену**.

---

## Контрольні питання { #questions }

1. Чим JWT відрізняється від сесійної cookie за тим, де зберігається стан?
2. Навіщо два токени, access і refresh?
3. Чому JWT в заголовку не потребує CSRF-захисту?
4. Чи можна прочитати payload без `SECRET_KEY`? А змінити?
5. Чому порядок `DEFAULT_AUTHENTICATION_CLASSES` змінює код відповіді для аноніма?
6. Чому чат Notes Chat App лишається на сесії навіть після підключення JWT?
7. Як вийти так, щоб вкрадений refresh-токен перестав працювати?

??? success "Відповіді"

    1. Сесія — на сервері (`django_session`), cookie несе лише id. JWT несе дані в собі, сервер перевіряє підпис і `exp` без сховища.
    2. Access часто ходить мережею і живе хвилини, тож його крадіжка обмежена в часі. Refresh довгий, але надсилається рідко і на одну адресу.
    3. CSRF працює, бо браузер **сам** додає cookie до запиту з чужого сайту. Заголовок `Authorization` браузер сам не додає — його ставить код клієнта.
    4. Прочитати — так, це лише Base64URL. Змінити — ні: підпис перестане сходитись.
    5. DRF бере `WWW-Authenticate` з першого класу. `JWTAuthentication` його задає → `401`; `SessionAuthentication` ні → `403`.
    6. Браузерний WebSocket не вміє надіслати заголовок `Authorization`; `AuthMiddlewareStack` бере користувача з сесійної cookie handshake.
    7. Увімкнути `token_blacklist`, ротацію refresh і view виходу, що додає refresh у blacklist.

---

## Що читати далі { #next }

- [REST API: Django REST Framework](../06_application_architecture/drf_rest_api_full.md) — API нотаток, до якого підключається JWT.
- [Сесії](sessions_flow_full.md) — альтернатива для браузера.
- [OWASP Top 10](owasp_top_10_full.md) — A01 і A07.
- Документація: [Simple JWT](https://django-rest-framework-simplejwt.readthedocs.io/), [DRF Authentication](https://www.django-rest-framework.org/api-guide/authentication/).

---

**Далі →** [Архітектура безпеки](django_security_architecture_full.md) — від входу й прав — до захистів, які Django вмикає сам: CSRF, XSS, clickjacking, HTTPS-налаштування.
