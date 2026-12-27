---
title: "JWT і кеш для Django API: коли вони потрібні"
description: "Мобільний застосунок не має cookie сесії, тому для нього зручний JWT: токен додають до кожного запиту. Кеш потрібен, коли база часто рахує те саме."
---

# JWT і кеш для Django API: коли вони потрібні

**Коротко.** Мобільний застосунок не має cookie сесії, тому для нього зручний JWT: токен додають до кожного запиту. Кеш потрібен, коли база часто рахує те саме. У застосунку нотаток їх ще немає, це дві вправи з посиланнями на повні приклади.

API працює. Наступні дві проблеми з'являються, щойно ним починають користуватися всерйоз. У коді Notes Chat App **ні JWT, ні кешу немає** — це дві вправи, і для кожної в книзі є повна глава з перевіреним мінімальним прикладом.

---

## Проблема 1: мобільний застосунок не має сесії { #jwt }

`SessionAuthentication` спирається на cookie `sessionid`, яку браузер отримує після `/accounts/login/`. У мобільного застосунку чи бота немає ні браузера, ні форми логіну. Їм потрібно передавати «це я» в заголовку:

```text
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

Рішення — **JWT** через пакет `djangorestframework-simplejwt`: `POST /api/token/` з логіном і паролем повертає пару токенів `access` + `refresh`, далі клієнт ходить з `access` у заголовку.

Що зміниться в Notes Chat App:

| Файл | Зміна |
|---|---|
| `requirements.txt` | `djangorestframework-simplejwt` |
| `notes_project/settings.py` | `"rest_framework_simplejwt"` в `INSTALLED_APPS`; `JWTAuthentication` **першим** у `DEFAULT_AUTHENTICATION_CLASSES`, `SessionAuthentication` — другим; блок `SIMPLE_JWT` |
| `notes_project/urls.py` | `api/token/` і `api/token/refresh/` |
| `notes_app/api.py` | **нічого**: `request.user` той самий |
| `notes_app/tests/test_api.py` | `test_login_required` чекає `401` замість `403` |

Чат на WebSocket лишається на сесії: браузерний WebSocket не вміє надіслати заголовок `Authorization`.

**Глава:** [JWT і токени для API](../../07_auth_and_security/jwt_tokens_full.md) — сесія vs токен, будова JWT, access і refresh, реальна сесія `curl`, тести, blacklist і вихід, безпека.

---

## Проблема 2: база рахує те саме знову і знову { #cache }

Мобільний застосунок оновлює екран кожні кілька секунд. Кожен запит — ті самі selectors і ті самі запити в PostgreSQL, хоча нотатки змінились двічі за день.

Рішення — **кеш Django**: обчислене значення кладуть у Redis під ключем з `user_id` і беруть звідти, доки воно не застаріло. Головне правило: **хто змінює дані (service), той видаляє кеш**.

Що зміниться в Notes Chat App:

| Файл | Зміна |
|---|---|
| `notes_project/settings.py` | `CACHES` з `django.core.cache.backends.redis.RedisCache` на окремій базі Redis (DB 0 — Channels, DB 1 — Celery) |
| `notes_app/selectors.py` | `cache.get_or_set(key, compute, timeout)` для важких читань; ключ містить `user.pk` |
| `notes_app/services.py` | `cache.delete(key)` у кожному service, що змінює ці дані |
| тести | `cache.clear()` у `setUp`, `assertNumQueries(0)` для повторного читання |

**Глава:** [Кешування в Django](../../06_application_architecture/django_cache_full.md) — рівні кешу, бекенди, `get_or_set` і видалення, що кешувати в Notes Chat App і що ні, типові помилки.

---

**Далі:** [Контрольна точка](checkpoint.md).
