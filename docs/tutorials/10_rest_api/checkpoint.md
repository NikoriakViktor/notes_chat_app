---
title: "Перевірка Django REST API: чек-лист, помилки 400, 403, 404"
description: "Крок 10 готовий, якщо API без входу закрите, список показує лише доступні нотатки, а закріпити чужу групову нотатку не можна: відповідь 403."
---

# Перевірка Django REST API: чек-лист, помилки 400, 403, 404

**Коротко.** Крок 10 готовий, якщо API без входу закрите, список показує лише доступні нотатки, а закріпити чужу групову нотатку не можна: відповідь `403`. Нижче – реальний вивід тестів, типові помилки й питання.

## Перевір, що крок робочий { #check }

Тести API (з кореня репозиторію):

```text
$ docker compose run --rm web python manage.py test notes_app.tests.test_api -v 2
...
Ran 4 tests in 0.959s

OK
```

Відповіді API для аноніма і Боба — таблиця з реальної сесії в розділі [ViewSet і роутер](viewset_and_router.md#session). Коротко, що має бути:

```text
anon  GET  /api/notes/            403
bob   GET  /api/notes/            200   лише «Список покупок»
bob   GET  /api/notes/1/          404   особиста нотатка Аліси
bob   POST /api/notes/            201   власник — bob
bob   POST /api/notes/            400   {"priority": 9} без title
bob   POST /api/notes/2/pin/      200   is_pinned: true
```

## Чекліст { #checklist }

- [ ] `djangorestframework` у `requirements.txt`, `"rest_framework"` в `INSTALLED_APPS`.
- [ ] `REST_FRAMEWORK`: `SessionAuthentication` і `IsAuthenticated`.
- [ ] `NoteOutputSerializer` має явний `fields` без `user` і `group`; `priority_label` з `get_priority_display`.
- [ ] `NoteInputSerializer` не має полів `user`, `id`, `is_pinned`.
- [ ] `NoteViewSet` — `viewsets.ViewSet`, не `ModelViewSet`; у `notes_app/api.py` немає `Note.objects`.
- [ ] Читання — `selectors.get_user_notes` / `selectors.get_note_detail`; зміни — `services.create_note` / `services.toggle_pin_note`.
- [ ] `Note.DoesNotExist` перетворюється на `NotFound` → `404`.
- [ ] `router.register("notes", NoteViewSet, basename="api-note")`, `path("api/", include(router.urls))` стоїть перед `path("", include("notes_app.urls", ...))`.
- [ ] `test_api` — 4 тести, `OK`; IDOR-тест падає, якщо в `list` поставити `Note.objects.all()`.
- [ ] Browsable API відкривається на `http://localhost:8001/api/notes/` після входу.
- [ ] Можеш пояснити, що зміниться в коді й тестах, якщо підключити JWT ([Що далі](jwt_and_cache.md#jwt)).

## Типові помилки { #mistakes }

| Симптом | Причина | Що зробити |
|---|---|---|
| `ModuleNotFoundError: No module named 'rest_framework'` | пакет не встановлено в образі | `docker compose build web` після зміни `requirements.txt` |
| `/api/notes/` повертає HTML-сторінку 404 застосунку | `path("", include("notes_app.urls"))` стоїть раніше за `api/` | перестав `api/` вище |
| `AssertionError: basename argument not specified, and could not automatically determine the name from the viewset, as it does not have a .queryset attribute.` | у `ViewSet` немає `queryset` | `router.register(..., basename="api-note")` |
| Боб бачить усі нотатки | у ViewSet `Note.objects.all()` замість selector-а | тільки selectors |
| `POST` з браузерного JS → `403 CSRF Failed` | `SessionAuthentication` вимагає CSRF | заголовок `X-CSRFToken` з cookie `csrftoken` |
| тест чекає `401`, отримує `403` | перший клас автентифікації — `SessionAuthentication` | так і має бути; `401` буде з JWT першим |

## Самоперевірка { #self-check }

1. Чому для входу і виходу API окремі серіалізатори?
2. Чому чужа нотатка повертає `404`, а не `403`?
3. Що станеться з API, якщо правило доступу в `get_user_notes` зміниться?
4. Навіщо `basename` у `router.register`?
5. Чим `force_authenticate` у тесті відрізняється від справжнього входу?

??? success "Відповіді"

    1. Вихід показує поля, які клієнт може бачити; вхід — лише ті, що він може задавати. Інакше клієнт міг би надіслати `user` чи `is_pinned` і змінити те, що вирішує сервер.
    2. Selector не знаходить нотатку поза доступом користувача. `404` не розкриває, що нотатка з таким id існує.
    3. Воно зміниться і для API, і для HTML-частини одночасно — обидва входи використовують той самий selector.
    4. Роутер бере ім'я маршрутів з `queryset` ViewSet-а. У `viewsets.ViewSet` його немає, тож ім'я задаємо самі: `api-note-list`, `api-note-detail`, `api-note-pin`.
    5. Він одразу ставить `request.user`, не проходячи логін, сесію і CSRF. Тест перевіряє правила API, а вхід перевіряють інші тести.

## Що далі { #next }

**Точка росту.** API відповідає за тими самими правилами доступу, але впізнає людину за сесією браузера. Мобільному застосунку зручніший токен, а список, який запитують щохвилини, просить кешу. Обидва наступні кроки ти вже можеш зробити самостійно.

- [Notes Chat App: огляд проєкту](../../12_final_project/README.md) — наступна сторінка: увесь застосунок однією картиною.
- [JWT і токени для API](../../07_auth_and_security/jwt_tokens_full.md) і [Кешування в Django](../../06_application_architecture/django_cache_full.md) — дві вправи для API.
