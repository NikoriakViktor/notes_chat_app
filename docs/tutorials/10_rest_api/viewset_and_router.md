---
title: "DRF ViewSet і router: адреси API з одного класу"
description: "ViewSet тримає всі дії з нотатками в одному класі: list, retrieve, create і власну дію pin."
---

# DRF ViewSet і router: адреси API з одного класу

**Коротко.** `ViewSet` тримає всі дії з нотатками в одному класі: `list`, `retrieve`, `create` і власну дію `pin`. Router сам створює для них адреси, наприклад `/api/notes/` і `/api/notes/5/pin/`.

Що вже є: `NoteSerializer`. Що додає ця сторінка: **`NoteViewSet` і роутер** — URL `/api/notes/` поверх тих самих selectors і services.

## `NoteViewSet`: лише координація { #viewset }

!!! tip "Інтерактивна схема"
    [REST API нотаток: список, створення, 400, 403, 405](../../interactive/rest_api_flow.html){ target=_blank }

```python
# notes_app/api.py
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from . import selectors, services
from .models import Note


class NoteViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def _get_note(self, request, pk):
        try:
            return selectors.get_note_detail(request.user, pk)
        except Note.DoesNotExist:
            raise NotFound("Нотатку не знайдено.")

    def list(self, request):
        notes = selectors.get_user_notes(request.user, search=request.query_params.get("search"))
        return Response(NoteOutputSerializer(notes, many=True).data)

    def retrieve(self, request, pk=None):
        return Response(NoteOutputSerializer(self._get_note(request, pk)).data)

    def create(self, request):
        data = NoteInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        note = services.create_note(user=request.user, **data.validated_data)
        return Response(NoteOutputSerializer(note).data, status=201)

    @action(detail=True, methods=["post"])
    def pin(self, request, pk=None):
        note = self._get_note(request, pk)
        # Читати групову нотатку може кожен учасник групи, а змінювати — лише власник
        # (так само, як у views.note_edit). Без цієї перевірки API обходило б правило HTML-частини.
        if note.user_id != request.user.id:
            raise PermissionDenied("Змінювати нотатку може лише її власник.")
        note = services.toggle_pin_note(note)
        return Response(NoteOutputSerializer(note).data)
```

Кожен метод — три рядки за однією схемою: **прочитати або перевірити → викликати selector чи service → серіалізувати**.

| Метод | HTTP | Що викликає |
|---|---|---|
| `list` | `GET /api/notes/` | `selectors.get_user_notes(user, search=...)` — нотатки користувача і його груп, `select_related`/`prefetch_related` |
| `retrieve` | `GET /api/notes/<id>/` | `selectors.get_note_detail(user, pk)` |
| `create` | `POST /api/notes/` | `NoteInputSerializer` → `services.create_note(user=request.user, ...)` |
| `pin` | `POST /api/notes/<id>/pin/` | `selectors.get_note_detail` → перевірка власника (`PermissionDenied`, 403) → `services.toggle_pin_note(note)` |

### Чому `ViewSet`, а не `ModelViewSet`

`ModelViewSet` з `queryset = Note.objects.all()` дає повний CRUD одним рядком, і саме тому він небезпечний тут: він працює з **усіма** нотатками і зберігає їх через серіалізатор, в обхід services. Довелося б переписувати `get_queryset`, `perform_create` і права. `viewsets.ViewSet` нічого не робить сам — ми явно пишемо кожну дію і явно кличемо selectors і services.

### Чому чужа нотатка — `404`, а не `403`

`get_note_detail` шукає нотатку лише серед `Q(user=user) | Q(group__in=user_groups)`. Для Боба особиста нотатка Аліси **не існує** → `Note.DoesNotExist` → `NotFound`. Відповідь `403` сказала б «така нотатка є, але не твоя» — і дозволила б перебором id дізнатися, які нотатки існують.

### `pin`: читати може учасник групи, змінювати — лише власник { #pin-owner }

`_get_note()` повертає нотатку, яку користувач має право **бачити**: власну або групову. Для `retrieve` цього досить. А `pin` **змінює** нотатку, тому в ньому друге правило — те саме, що в HTML-частині (`views.note_edit`): `note.user_id != request.user.id` → `PermissionDenied`.

Групову нотатку Боб **бачить** (`GET /api/notes/2/` → `200`), тож приховувати її існування нема сенсу: DRF перетворює `PermissionDenied` на `403` з полем `detail`. Перевіряє тест `test_group_member_cannot_pin_others_note` (див. [Тести API](testing.md)).

**Документація:**

- [DRF: Permissions](https://www.django-rest-framework.org/api-guide/permissions/) — `has_permission` / `has_object_permission`: таку перевірку можна винести в permission-клас
- [DRF: `PermissionDenied`](https://www.django-rest-framework.org/api-guide/exceptions/#permissiondenied)

---

## Роутер: адреси з одного класу { #router }

```python
# notes_project/urls.py
from rest_framework.routers import DefaultRouter

from notes_app.api import NoteViewSet

# REST API: /api/notes/, /api/notes/<id>/, /api/notes/<id>/pin/ (див. notes_app/api.py)
router = DefaultRouter()
router.register("notes", NoteViewSet, basename="api-note")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    # Django built-in auth: login, logout, password change
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("notes_app.urls", namespace="notes_app")),
] + debug_toolbar_urls()
```

`DefaultRouter` дивиться, які методи є у ViewSet, і сам будує маршрути: `list`/`create` → `api/notes/`, `retrieve` → `api/notes/<pk>/`, `@action(detail=True)` `pin` → `api/notes/<pk>/pin/`. `basename="api-note"` потрібен, бо в `ViewSet` немає `queryset`, з якого роутер узяв би ім'я; з нього утворюються імена маршрутів `api-note-list`, `api-note-detail`, `api-note-pin`.

`/api/` має стояти **перед** `path("", include("notes_app.urls", ...))`, щоб маршрути застосунку не перехопили його.

---

## Що відповідає API: реальна сесія { #session }

Аліса і Боб у групі «Сім'я». В Аліси дві нотатки: особиста (`id=1`) і «Список покупок» (`id=2`) у групі. Запити зроблено через тестовий клієнт DRF на PostgreSQL 16 у Docker:

```text
anon  GET  /api/notes/            403 {"detail": "Реквізити перевірки достовірності не надані."}
bob   GET  /api/notes/            200 [{"id": 2, "title": "Список покупок", "content": "", "priority": 1, "priority_label": "🟢 Низький", "is_pinned": false, "notebook": null}]
bob   GET  /api/notes/1/          404 {"detail": "Нотатку не знайдено."}
bob   POST /api/notes/            201 {"id": 3, "title": "Нотатка Боба", "content": "", "priority": 4, "priority_label": "🔴 Терміново", "is_pinned": false, "notebook": null}
bob   POST /api/notes/            400 {"title": ["Це поле обов'язкове."], "priority": ["\"9\" не є коректним вибором."]}
bob   POST /api/notes/2/pin/      403 {"detail": "Змінювати нотатку може лише її власник."}
bob   GET  /api/notes/?search=покуп 200 [{"id": 2, "title": "Список покупок", "content": "", "priority": 1, "priority_label": "🟢 Низький", "is_pinned": false, "notebook": null}]
```

Що тут видно:

- **Анонім — `403`, не `401`.** `SessionAuthentication` не задає заголовок `WWW-Authenticate`, тож DRF відповідає `403`. З JWT буде `401` (див. [Що далі: JWT і кеш](jwt_and_cache.md)).
- **Боб бачить лише нотатку групи.** Особиста нотатка Аліси не в списку, а за прямим id — `404`.
- **Власник нової нотатки — Боб**, хоча в тілі запиту про власника нічого немає.
- **Боб не може закріпити нотатку групи** — `403`: бачити її може, а змінювати — лише власниця ([чому](#pin-owner)); `is_pinned` лишається `false`.
- **`?search=`** доходить до `get_user_notes(search=...)`.

### Спробувати самому в браузері

```bash
docker compose up -d
```

Увійди на `http://localhost:8001/accounts/login/` (демо-користувачі — з `seed_demo_data`, див. [Seed Data](../09_deployment/seed_data.md)) і відкрий `http://localhost:8001/api/notes/`. DRF покаже **Browsable API** — HTML-сторінку з тим самим JSON і формою для `POST`: сесія і CSRF-токен підставляються самі.

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| Дія, що змінює об'єкт, перевіряє лише доступ на читання | учасник групи змінює чужу нотатку через API, хоча в HTML не може | перевірка власника → `PermissionDenied` (403) |
| `403` для чужої особистої нотатки | перебором id можна дізнатися, які нотатки існують | `NotFound` (404) |

---

**Поглиблено:** [REST API: Django REST Framework](../../06_application_architecture/drf_rest_api_full.md) — що відбувається в `APIView.dispatch()`, `has_permission` і `has_object_permission`, пагінація, throttling.

**Далі:** [Тести API](testing.md).
