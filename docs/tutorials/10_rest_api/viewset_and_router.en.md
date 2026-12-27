---
title: "DRF ViewSet and router example: API URLs from one class"
description: "A ViewSet keeps all actions on notes in one class: list, retrieve, create and a custom action, pin."
---

# DRF ViewSet and router example: API URLs from one class

**In short.** A `ViewSet` keeps all actions on notes in one class: `list`, `retrieve`, `create` and a custom action, `pin`. The router creates the addresses for them itself, for example `/api/notes/` and `/api/notes/5/pin/`.

What you already have: `NoteSerializer`. What this page adds: **`NoteViewSet` and the router** — the `/api/notes/` URLs on top of the same selectors and services.

## `NoteViewSet`: coordination only { #viewset }

!!! tip "Interactive diagram"
    [Notes REST API: list, create, 400, 403, 405](../../interactive/rest_api_flow.html){ target=_blank } (in Ukrainian)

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
        # Any group member may read a group note, but only the owner may modify it
        # (the same as in views.note_edit). Without this check the API would bypass the HTML rule.
        if note.user_id != request.user.id:
            raise PermissionDenied("Змінювати нотатку може лише її власник.")
        note = services.toggle_pin_note(note)
        return Response(NoteOutputSerializer(note).data)
```

Every method is three lines following one pattern: **read or validate → call a selector or service → serialize**.

| Method | HTTP | What it calls |
|---|---|---|
| `list` | `GET /api/notes/` | `selectors.get_user_notes(user, search=...)`: the notes of the user and their groups, `select_related`/`prefetch_related` |
| `retrieve` | `GET /api/notes/<id>/` | `selectors.get_note_detail(user, pk)` |
| `create` | `POST /api/notes/` | `NoteInputSerializer` → `services.create_note(user=request.user, ...)` |
| `pin` | `POST /api/notes/<id>/pin/` | `selectors.get_note_detail` → owner check (`PermissionDenied`, 403) → `services.toggle_pin_note(note)` |

### Why `ViewSet` and not `ModelViewSet`

`ModelViewSet` with `queryset = Note.objects.all()` gives full CRUD in one line, and that is exactly why it is dangerous here: it works with **all** notes and saves them through the serializer, bypassing the services. You would have to override `get_queryset`, `perform_create` and the permissions. `viewsets.ViewSet` does nothing on its own: we write every action explicitly and call the selectors and services explicitly.

### Why someone else's note is `404` and not `403`

`get_note_detail` looks for the note only among `Q(user=user) | Q(group__in=user_groups)`. For Bob, Alice's personal note **does not exist** → `Note.DoesNotExist` → `NotFound`. A `403` response would say "this note exists, but it is not yours", and would let someone find out which notes exist by iterating over ids.

### `pin`: a group member may read, only the owner may modify { #pin-owner }

`_get_note()` returns a note the user is allowed to **see**: their own or a group one. That is enough for `retrieve`. But `pin` **modifies** the note, so it has a second rule — the same as in the HTML part (`views.note_edit`): `note.user_id != request.user.id` → `PermissionDenied`.

Bob **sees** the group note (`GET /api/notes/2/` → `200`), so hiding its existence makes no sense: DRF turns `PermissionDenied` into a `403` with a `detail` field. Checked by the test `test_group_member_cannot_pin_others_note` (see [API tests](testing.md)).

**Documentation:**

- [DRF: Permissions](https://www.django-rest-framework.org/api-guide/permissions/) — `has_permission` / `has_object_permission`: this check can be moved into a permission class
- [DRF: `PermissionDenied`](https://www.django-rest-framework.org/api-guide/exceptions/#permissiondenied)

---

## The router: addresses from one class { #router }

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

`DefaultRouter` looks at which methods the ViewSet has and builds the routes itself: `list`/`create` → `api/notes/`, `retrieve` → `api/notes/<pk>/`, `@action(detail=True)` `pin` → `api/notes/<pk>/pin/`. `basename="api-note"` is needed because the `ViewSet` has no `queryset` the router could take a name from; it produces the route names `api-note-list`, `api-note-detail`, `api-note-pin`.

`/api/` must come **before** `path("", include("notes_app.urls", ...))` so that the application routes don't catch it.

---

## What the API returns: a real session { #session }

Alice and Bob are in the group «Сім'я». Alice has two notes: a personal one (`id=1`) and «Список покупок» (`id=2`) in the group. The requests were made through the DRF test client on PostgreSQL 16 in Docker:

```text
anon  GET  /api/notes/            403 {"detail": "Реквізити перевірки достовірності не надані."}
bob   GET  /api/notes/            200 [{"id": 2, "title": "Список покупок", "content": "", "priority": 1, "priority_label": "🟢 Низький", "is_pinned": false, "notebook": null}]
bob   GET  /api/notes/1/          404 {"detail": "Нотатку не знайдено."}
bob   POST /api/notes/            201 {"id": 3, "title": "Нотатка Боба", "content": "", "priority": 4, "priority_label": "🔴 Терміново", "is_pinned": false, "notebook": null}
bob   POST /api/notes/            400 {"title": ["Це поле обов'язкове."], "priority": ["\"9\" не є коректним вибором."]}
bob   POST /api/notes/2/pin/      403 {"detail": "Змінювати нотатку може лише її власник."}
bob   GET  /api/notes/?search=покуп 200 [{"id": 2, "title": "Список покупок", "content": "", "priority": 1, "priority_label": "🟢 Низький", "is_pinned": false, "notebook": null}]
```

What this shows:

- **An anonymous user gets `403`, not `401`.** `SessionAuthentication` does not set the `WWW-Authenticate` header, so DRF responds with `403`. With JWT it will be `401` (see [What's next: JWT and cache](jwt_and_cache.md)).
- **Bob sees only the group note.** Alice's personal note is not in the list, and by its direct id it is `404`.
- **The owner of the new note is Bob**, even though the request body says nothing about the owner.
- **Bob cannot pin the group note** — `403`: he may see it, but only the owner may modify it ([why](#pin-owner)); `is_pinned` stays `false`.
- **`?search=`** reaches `get_user_notes(search=...)`.

### Try it yourself in the browser

```bash
docker compose up -d
```

Log in at `http://localhost:8001/accounts/login/` (the demo users come from `seed_demo_data`, see [Seed Data](../09_deployment/seed_data.md)) and open `http://localhost:8001/api/notes/`. DRF shows the **Browsable API**: an HTML page with the same JSON and a form for `POST`, with the session and CSRF token filled in automatically.

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| An action that modifies an object checks only read access | a group member modifies someone else's note via the API, though not in HTML | an owner check → `PermissionDenied` (403) |
| `403` for someone else's personal note | id enumeration reveals which notes exist | `NotFound` (404) |

---

**In depth:** [REST API: Django REST Framework](../../06_application_architecture/drf_rest_api_full.md): what happens in `APIView.dispatch()`, `has_permission` and `has_object_permission`, pagination, throttling.

**Next:** [API tests](testing.md).
