---
title: "Django REST Framework tutorial: serializers and ViewSets"
description: "Django REST Framework adds a REST API to Django. A first API step by step: serializer, ViewSet, router, permissions, tests and common mistakes."
---

# Django REST Framework tutorial: serializers and ViewSets

**In short.** Django REST Framework (DRF) is a library that adds a REST API to Django. A serializer turns models into JSON and checks incoming data, a ViewSet describes the actions, and a router creates the URLs. A first API needs a model, a serializer, a ViewSet and one line in `urls.py`.

**What you already have.** Dmytro's selectors and services give data to HTML pages. In the story a REST API appears later, when Taras asks "Give me JSON" for his mobile app. You can read this chapter now, because it rests on the same layers, or come back to it after [Part VII](../07_auth_and_security/README.md), which explains the permissions and tokens already used here.

> **Who it's for:** readers who already have a Django application with models, views and templates (Parts II–V) and want to give the same data to **programs**: a mobile app, a JavaScript frontend, a Telegram bot, a dashboard.
>
> **The chapter's main question:** how to add a REST API to Django so that it is secure (everyone sees only their own data), thin (no business logic in the view) and consistent with the rest of the application?
>
> **Prerequisites:** [Django ORM](../03_database_and_orm/django_orm_full.md), [Views](../02_django_core/views_full.md), [Services and Selectors](services_selectors_full.md), HTTP methods and status codes ([HTTP and HTTPS](../01_web_foundations/http_https.md)).
> **Level:** Intermediate.
> **Related chapters:** [Serializers — Transport Layer](django_serializers_full.md) (Input and Output serializers in depth), [Django Ninja](django_ninja_templates_full.md) (an alternative to DRF), [Permissions](../07_auth_and_security/permissions_full.md).

---

## What problem it solves

The Django view from [Part II](../02_django_core/views_full.md) returns HTML: `render(request, "note_list.html", context)`. That is enough for a browser. But a mobile app, a JavaScript frontend or a bot does not need HTML. It needs **JSON** and a predictable **REST API**: resources with addresses, HTTP methods used for their purpose, honest status codes.

You can write an API in "bare" Django:

```python
import json
from django.http import JsonResponse

def note_list_api(request):
    if request.method == "GET":
        notes = [{"id": n.id, "title": n.title} for n in Note.objects.filter(user=request.user)]
        return JsonResponse(notes, safe=False)
    if request.method == "POST":
        data = json.loads(request.body)          # and if it is not JSON?
        if not data.get("title"):                # and the other fields? length? type?
            return JsonResponse({"error": "title required"}, status=400)
        ...                                      # and so on for every resource and method
```

Every endpoint repeats the same work: parse the body, check the fields, turn the model into a dictionary, choose the response code, check permissions, split the list into pages. **Django REST Framework (DRF)** takes this routine away:

| Routine | What DRF gives |
|---|---|
| model ↔ JSON, checking incoming data | **serializers** |
| parsing a body in any format | `request.data` (JSON, form and multipart parsers) |
| JSON, or an HTML page for a person | `Response` + **renderers** and content negotiation |
| CRUD for a resource | **ViewSet** and a **router** |
| who you are and what you may do | **authentication** and **permissions** |
| pages, filters, rate limits | pagination, filtering, throttling |

---

## Mental model

DRF is a **translator at the border of the application**. Inside are models, selectors, services, ordinary Python. Outside are HTTP and JSON. Between them DRF:

- **on the way in** checks *who* has come (authentication), *whether they may* do it (permissions) and *whether the data is correct* (serializer);
- **on the way out** turns Python objects into JSON (serializer + renderer).

There should be no business logic in the DRF layer: like an ordinary view, a **ViewSet only coordinates** (see [Services and Selectors](services_selectors_full.md)).

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    C["client: a mobile app,<br>a JS frontend, a bot"] -- "HTTP + JSON" --> R["router<br>/api/notes/"]
    R --> V["ViewSet<br>coordinates"]
    V --> A["authentication<br>who are you?"]
    V --> P["permissions<br>are you allowed?"]
    V --> S["serializer<br>JSON ↔ Python, validation"]
    V --> SEL["selectors<br>reading"]
    V --> SRV["services<br>changes"]
    SEL --> M["models, ORM"]
    SRV --> M

    class C step
    class R,V success
    class A,P,S warning
    class SEL,SRV,M step
```

---

## Key concepts

| Concept | What it is | Its counterpart in plain Django |
|---|---|---|
| `Request` | a wrapper around `HttpRequest`: `request.data`, `request.query_params`, `request.user` | `request.POST`, `request.GET` |
| `Response` | a response with Python data; the renderer picks the format | `JsonResponse` / `render` |
| **Serializer** | a description of fields: conversion and validation | `Form` |
| **ModelSerializer** | a serializer that takes its fields from a model | `ModelForm` |
| `APIView` | a class-based view with authentication, permissions and exception handling | `View` |
| generic views | ready `ListCreateAPIView`, `RetrieveUpdateDestroyAPIView` | `ListView`, `UpdateView` |
| **ViewSet** | one class with the actions `list`, `create`, `retrieve`, `update`, `partial_update`, `destroy` | several views |
| **Router** | builds URLs from a ViewSet | hand-written `path()` |
| `@action` | your own ViewSet action: `/api/notes/{id}/pin/` | a separate view |
| Authentication | determines `request.user`: session, token, JWT | `AuthenticationMiddleware` |
| Permission | decides whether the action is allowed | `@login_required`, checks in the view |
| Pagination | splits a list into pages | `Paginator` |
| Renderer | Python data → JSON or HTML (the browsable API) | a template |

---

## How it works inside

Every DRF view descends from `APIView`. Its `dispatch()` method does the same thing for each request:

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    D["dispatch(request)"] --> INIT["initialize_request<br>HttpRequest → Request"]
    INIT --> AUTH{"perform_authentication<br>who are you?"}
    AUTH --> PERM{"check_permissions<br>is this action allowed?"}
    PERM -- no --> E403["403 / 401<br>NotAuthenticated, PermissionDenied"]
    PERM -- yes --> TH{"check_throttles<br>not too often?"}
    TH -- no --> E429["429 Throttled"]
    TH -- yes --> H["handler: list / create / pin …"]
    H --> OBJ{"get_object → check_object_permissions<br>is this object allowed?"}
    OBJ -- no --> E404["404 / 403"]
    OBJ -- yes --> RESP["Response(data)"]
    H -- "ValidationError in the serializer" --> E400["400 + errors by field"]
    RESP --> REND["finalize_response:<br>JSON or HTML renderer"]

    class D,INIT,H,RESP step
    class AUTH,PERM,TH,OBJ decision
    class E403,E429,E404,E400 error
    class REND success
```

Important consequences:

- **Exceptions become responses.** DRF catches `raise NotFound(...)`, `raise ValidationError(...)` and `raise PermissionDenied(...)` anywhere in a handler and turns them into `404`, `400` and `403` with a JSON body: `{"detail": …}` or errors by field.
- **Permissions are checked at two levels.** `has_permission()` runs before the handler ("may this user create notes at all"), and `has_object_permission()` runs only when the handler calls `get_object()` ("may they touch this particular note"). If you do not use `get_object()`, you have to check the object yourself: see "Common mistakes".
- **`401` or `403`.** When there is no authentication, DRF returns `401` only if the **first** class in `DEFAULT_AUTHENTICATION_CLASSES` can ask for credentials with the `WWW-Authenticate` header (`BasicAuthentication`, `TokenAuthentication`). With `SessionAuthentication` first, it is `403`.
- **Content negotiation.** DRF returns one and the same `Response` as JSON (`Accept: application/json`, `curl`) or as an HTML page of the browsable API (a browser).

---

## The full lifecycle

!!! tip "Interactive diagram"
    [Notes REST API: list, create, 400, 403, 405](../interactive/rest_api_flow.html){ target=_blank } (in Ukrainian)

A `POST /api/notes/` request from a logged-in user:

```mermaid
sequenceDiagram
    participant C as client
    participant U as urls.py + router
    participant V as NoteViewSet
    participant A as auth + permissions
    participant IS as NoteInputSerializer
    participant SRV as services.create_note
    participant DB as PostgreSQL
    participant OS as NoteOutputSerializer
    C->>U: POST /api/notes/ {"title": "Bob's note", "priority": 4}
    U->>V: dispatch → create(request)
    V->>A: SessionAuthentication, IsAuthenticated
    A-->>V: request.user = bob
    V->>IS: NoteInputSerializer(data=request.data)
    IS->>IS: is_valid(): title ≤ 200, priority ∈ 1..4
    alt the data is invalid
        IS-->>C: 400 {"priority": ["…is not a valid choice."]}
    else the data is valid
        V->>SRV: create_note(user=request.user, **validated_data)
        SRV->>DB: INSERT (transaction.atomic)
        DB-->>SRV: Note
        V->>OS: NoteOutputSerializer(note).data
        OS-->>C: 201 {"id": 3, "title": "Bob's note", …}
    end
```

Notice that **the server sets the owner** (`user=request.user`), not the client. The input serializer simply does not accept a `user` field in the request body.

---

## A minimal standalone example

Below is a minimal standalone example: a `Note` model without an owner and an API "out of the box". The same API with note owners and access rules is in the section [Example from Notes Chat App](#notes-chat-app) below.

**1. Installation and settings.**

```bash
pip install djangorestframework drf-spectacular
```

```python
# hello_project/settings.py
INSTALLED_APPS = [
    # ...
    "rest_framework",
    "drf_spectacular",
    "hello_app",
]

REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 3,
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
```

**2. The serializer.**

```python
# hello_app/serializers.py
from rest_framework import serializers
from .models import Note


class NoteSerializer(serializers.ModelSerializer):
    priority_label = serializers.CharField(source="get_priority_display", read_only=True)

    class Meta:
        model = Note
        fields = ["id", "title", "content", "is_pinned", "priority", "priority_label", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_title(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Заголовок має містити щонайменше 3 символи.")
        return value
```

In `python manage.py shell` (Django 5.2.17, DRF 3.18.1):

```python
>>> good = NoteSerializer(data={"title": "  Прочитати про REST  ", "priority": 4, "id": 999})
>>> good.is_valid(), good.validated_data
(True, {'title': 'Прочитати про REST', 'priority': 4})
>>> bad = NoteSerializer(data={"title": "ok", "priority": 7})
>>> bad.is_valid(); bad.errors
False
{'title': [ErrorDetail(string='Заголовок має містити щонайменше 3 символи.', code='invalid')], 'priority': [ErrorDetail(string='"7" не є коректним вибором.', code='invalid_choice')]}
```

`id: 999` was ignored, because the field is read-only; `validate_title` removed the spaces; the errors were collected for all fields at once. The messages are in Ukrainian: the first one is ours, from `validate_title` ("the title must have at least 3 characters"), and DRF translates its own ("7 is not a valid choice") according to `LANGUAGE_CODE = "uk"`.

**3. The ViewSet and the router.**

```python
# hello_app/api.py
from rest_framework import viewsets
from .models import Note
from .serializers import NoteSerializer


class NoteViewSet(viewsets.ModelViewSet):
    queryset = Note.objects.all()
    serializer_class = NoteSerializer
```

```python
# hello_project/urls.py
from rest_framework.routers import DefaultRouter
from hello_app.api import NoteViewSet

router = DefaultRouter()
router.register("notes", NoteViewSet, basename="note")

urlpatterns = [
    # ...
    path("api/", include(router.urls)),
]
```

Two lines of ViewSet, and you have `GET/POST /api/notes/` and `GET/PUT/PATCH/DELETE /api/notes/{id}/`. Real responses from `runserver` (fragments):

```text
$ curl -s -X POST http://127.0.0.1:8000/api/notes/ -H "Content-Type: application/json" -d '{"title": "Без входу"}' -w "\n%{http_code}\n"
{"detail":"Реквізити перевірки достовірності не надані."}
403
$ curl -s -u admin:demo1234 -X POST http://127.0.0.1:8000/api/notes/ -H "Content-Type: application/json" -d '{"title": "ok", "priority": 9}' -w "\n%{http_code}\n"
{"title":["Заголовок має містити щонайменше 3 символи."],"priority":["\"9\" не є коректним вибором."]}
400
$ curl -s -u admin:demo1234 -X DELETE http://127.0.0.1:8000/api/notes/4/ -o /dev/null -w "%{http_code}\n"
204
```

The first request came without a login, so DRF answered that no credentials were provided. The second has a title that is too short and a priority that does not exist. The third deletes a note and returns no body.

This is enough for a learning project without users. For an application where every note has an owner it is **not**: `Note.objects.all()` in the ViewSet would give everyone all the notes. The next section shows how to do it properly.

---

## Example from Notes Chat App { #notes-chat-app }

!!! info "State of the code"
    The REST API is part of Notes Chat App: [`notes_app/api.py`](https://github.com/NikoriakViktor/notes_chat_app/blob/main/notes_app/api.py), the routes in `notes_project/urls.py`, the `REST_FRAMEWORK` settings in `notes_project/settings.py`, the tests in [`notes_app/tests/test_api.py`](https://github.com/NikoriakViktor/notes_chat_app/blob/main/notes_app/tests/test_api.py) (they run in CI). The API is built **on top of the existing** `selectors.py` and `services.py`, and nothing in them was changed. The output and tests below come from real runs (Django 5.2.20, DRF 3.18.3, PostgreSQL 16).

Notes Chat App already has everything the API needs:

| What the API needs | What the code already has |
|---|---|
| the notes of the user and their groups, search | `selectors.get_user_notes(user, *, archived=False, notebook=None, tag=None, search=None)` |
| one note with an access check | `selectors.get_note_detail(user, note_id)`, which raises `Note.DoesNotExist` for someone else's note |
| creation with a transaction and tags | `services.create_note(*, user, title, content='', notebook=None, priority=1, group=None, tag_ids=None)` |
| pin / unpin | `services.toggle_pin_note(note)` |

So the ViewSet only coordinates and does **not** use `Note.objects` directly (the file `notes_app/api.py` without the module docstring):

```python
# notes_app/api.py
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from . import selectors, services
from .models import Note


class NoteOutputSerializer(serializers.ModelSerializer):
    """What the client sees: an explicit list of fields, without user and group."""
    priority_label = serializers.CharField(source="get_priority_display", read_only=True)
    notebook = serializers.CharField(source="notebook.title", default=None, read_only=True)

    class Meta:
        model = Note
        fields = ["id", "title", "content", "priority", "priority_label", "is_pinned", "notebook"]


class NoteInputSerializer(serializers.Serializer):
    """What the client may send. The server sets the owner, not the client."""
    title = serializers.CharField(max_length=200)
    content = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=Note.PRIORITY_CHOICES, default=Note.PRIORITY_LOW)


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

It is connected in `notes_project/settings.py` and `notes_project/urls.py` (fragments; the project has them with comments):

```python
# notes_project/settings.py
INSTALLED_APPS = [
    # ... "channels",
    "rest_framework",
    "notes_app",
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
```

```python
# notes_project/urls.py
from rest_framework.routers import DefaultRouter
from notes_app.api import NoteViewSet

router = DefaultRouter()
router.register("notes", NoteViewSet, basename="api-note")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    # ...
]
```

Why it is done this way:

- **`viewsets.ViewSet`, not `ModelViewSet`.** `ModelViewSet` builds everything around `queryset` and `serializer.save()`, so the creation logic would end up in the serializer, past `services.create_note` with its transaction and tag check. A `ViewSet` with explicit `list` and `create` leaves the rules where they already are.
- **Two serializers.** The input one describes what the client *may send* (without `user`, `group`, `is_pinned`), the output one what the client *will see*. Details are in the chapter [Serializers — Transport Layer](django_serializers_full.md).
- **The selector checks access.** `get_note_detail` filters by `Q(user=user) | Q(group__in=user_groups)`: for the API someone else's note simply does not exist, so the answer is `404` and not `403`. The client does not even learn that such an `id` exists.
- **`pin` checks the owner too.** The selector answers the question "may they see it", and any group member may see a group note. Only the owner may change it, so there is a separate check before `toggle_pin_note()`. Here `403` hides nothing: Bob already sees this note in his list.

The scenario: Alice and Bob are in the group «Сім'я» (Family); Alice has one personal note («Особиста нотатка Аліси») and one group note («Список покупок», a shopping list). The requests go through DRF's test client (`APIClient`):

```python
client = APIClient()
print(client.get("/api/notes/").status_code, client.get("/api/notes/").data)
client.force_authenticate(bob)
print([n["title"] for n in client.get("/api/notes/").data])
print(client.get(f"/api/notes/{private.pk}/").status_code, client.get(f"/api/notes/{private.pk}/").data)
denied = client.post(f"/api/notes/{shared.pk}/pin/")
print(denied.status_code, denied.data)
created = client.post("/api/notes/", {"title": "Нотатка Боба", "priority": 4, "user": alice.pk}, format="json")
print(created.status_code, created.data)
print("власник:", Note.objects.get(pk=created.data["id"]).user.username)
client.force_authenticate(alice)
print([n["title"] for n in client.get("/api/notes/").data])
print(client.post(f"/api/notes/{private.pk}/pin/").data["is_pinned"])
```

```text
403 {'detail': ErrorDetail(string='Реквізити перевірки достовірності не надані.', code='not_authenticated')}
['Список покупок']
404 {'detail': ErrorDetail(string='Нотатку не знайдено.', code='not_found')}
403 {'detail': ErrorDetail(string='Змінювати нотатку може лише її власник.', code='permission_denied')}
201 {'id': 3, 'title': 'Нотатка Боба', 'content': '', 'priority': 4, 'priority_label': '🔴 Терміново', 'is_pinned': False, 'notebook': None}
власник: bob
['Список покупок', 'Особиста нотатка Аліси']
True
```

- Bob sees only the group note; Alice's personal note is `404` for him.
- Bob tried to pin the group note and got `403`: only its owner may change a note.
- Bob tried to send `"user": alice.pk`. The field was ignored, and the owner is `bob`.
- Bob's note is not in Alice's list: it is not a group note.

The tests, in the style of [Part VIII](../08_testing_and_quality/django_testing_full.md):

```python
# notes_app/tests/test_api.py
from django.contrib.auth.models import Group, User
from rest_framework.test import APITestCase

from notes_app import services


class NoteApiTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass-alice")
        self.bob = User.objects.create_user("bob", password="pass-bob")
        self.family = Group.objects.create(name="Сім'я")
        self.alice.groups.add(self.family)
        self.bob.groups.add(self.family)
        self.private = services.create_note(user=self.alice, title="Особиста нотатка Аліси")
        self.shared = services.create_note(user=self.alice, title="Список покупок", group=self.family)

    def test_login_required(self):
        self.assertEqual(self.client.get("/api/notes/").status_code, 403)

    def test_bob_sees_only_group_notes(self):
        self.client.force_authenticate(self.bob)
        titles = [n["title"] for n in self.client.get("/api/notes/").data]
        self.assertEqual(titles, ["Список покупок"])
        self.assertEqual(self.client.get(f"/api/notes/{self.private.pk}/").status_code, 404)

    def test_create_sets_owner_from_request(self):
        self.client.force_authenticate(self.bob)
        response = self.client.post("/api/notes/", {"title": "Нотатка Боба", "priority": 4}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["priority_label"], "🔴 Терміново")
        self.assertEqual(services.Note.objects.get(pk=response.data["id"]).user, self.bob)

    def test_pin_toggles(self):
        self.client.force_authenticate(self.alice)
        first = self.client.post(f"/api/notes/{self.private.pk}/pin/").data["is_pinned"]
        second = self.client.post(f"/api/notes/{self.private.pk}/pin/").data["is_pinned"]
        self.assertEqual((first, second), (True, False))

    def test_group_member_cannot_pin_others_note(self):
        """A group member sees the group note, but only the owner may modify it."""
        self.client.force_authenticate(self.bob)
        response = self.client.post(f"/api/notes/{self.shared.pk}/pin/")
        self.assertEqual(response.status_code, 403)
        self.shared.refresh_from_db()
        self.assertFalse(self.shared.is_pinned)
```

```text
$ DATABASE_URL=postgres://notes:notes@localhost:5432/notes_api_demo python manage.py test notes_app.tests.test_api
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.....
----------------------------------------------------------------------
Ran 5 tests in 1.822s

OK
Destroying test database for alias 'default'...
```

---

## Common mistakes

### 1. `ModelViewSet` with `Note.objects.all()` in an application with owners

```python
class NoteViewSet(viewsets.ModelViewSet):
    queryset = Note.objects.all()          # ❌ everyone sees and changes ALL notes
    serializer_class = NoteSerializer
    permission_classes = [IsAuthenticated]
```

`IsAuthenticated` checks only that the user has **logged in**, not that the note is **theirs**. `GET /api/notes/17/` will return someone else's note: this is an IDOR (Insecure Direct Object Reference, see [Permissions](../07_auth_and_security/permissions_full.md)). The fix is a queryset limited to the user: a `get_queryset()` that calls a selector, or an explicit check, as in the example above.

### 2. `fields = "__all__"`

A `ModelSerializer` with `"__all__"` for `User` returns the password hash, `is_superuser` and `is_staff`, and on writing would let the client change them. For `Note` it opens `user` and `group`: the client could create a note in someone else's name. **Always list the fields explicitly**, and better still, use separate input and output serializers.

### 3. `serializer.save()` without `is_valid()`

```python
serializer = NoteInputSerializer(data=request.data)
serializer.save()      # AssertionError: You must call `.is_valid()` before calling `.save()`.
```

The right way is `serializer.is_valid(raise_exception=True)`: DRF returns `400` with the errors by itself.

### 4. Business logic in the serializer

A `def create(self, validated_data)` in a serializer that sends emails and creates reminders and tags is the same problem as a fat view. A serializer is the transport boundary: check the data and convert it. State changes belong in `services.py`.

### 5. Expecting `401`, getting `403`

See "How it works inside": the code depends on the **first** authentication class. For an API with tokens (`TokenAuthentication` first) it will be `401` with `WWW-Authenticate: Token`.

### 6. `SessionAuthentication` and CSRF

With session authentication DRF requires a CSRF token for `POST`, `PUT`, `PATCH` and `DELETE`. A browser frontend on the same domain sends it in the `X-CSRFToken` header. A mobile app uses neither a session nor CSRF, so it needs token authentication (Part VII).

---

## Debugging

| Symptom | What to check |
|---|---|
| `400`, and it is unclear why | the response body: DRF writes an error for each field; in the shell, `serializer.is_valid(); serializer.errors` |
| `403` without explanation | whether the user is logged in (`request.user`), `DEFAULT_PERMISSION_CLASSES`, CSRF for session authentication |
| `404` for an existing `id` | the selector or `get_queryset()` filters by user, which is exactly right for other people's objects |
| `404` for the whole `/api/` | `include(router.urls)` in `urls.py`; `print(router.urls)` shows all the generated routes |
| a slow list | the number of SQL queries: `django.db.connection.queries` with `DEBUG=True`; the debug toolbar does not embed itself in JSON responses but works on the browsable API pages |
| a field does not appear in the response | whether it is in `Meta.fields`; for `source="notebook.title"`, whether the relation is `None` (you need `default=None`) |

The **browsable API** is the fastest way to debug: log in through `/accounts/login/` and open `/api/notes/` in a browser. You will see the response, the headers and a form for `POST`.

---

## Security implications

- **Object access matters most.** Every request to a specific object has to pass an owner or group check. In Notes Chat App the selectors with `Q(user=user) | Q(group__in=…)` already do this, so the API has to use them and not `Note.objects`.
- **Reading and changing are different rights.** A group member reads a group note, and only the owner changes it.
- **The owner comes from `request.user`, never from the request body.**
- **Explicit fields** in serializers; separate input and output serializers.
- **Authentication for an API:** sessions for a browser on the same domain (with CSRF); tokens or JWT for mobile and third-party clients, only over HTTPS (Part VII, [OWASP Top 10](../07_auth_and_security/owasp_top_10_full.md): A01 Broken Access Control, A07 Identification and Authentication Failures).
- **Throttling** (`DEFAULT_THROTTLE_CLASSES`, `DEFAULT_THROTTLE_RATES`) limits the rate of password guessing and scripts.
- **The browsable API in production** can be turned off by leaving only `JSONRenderer` in `DEFAULT_RENDERER_CLASSES`.

---

## Performance implications

- **N+1 in serializers.** The field `notebook = CharField(source="notebook.title")` follows the relation for **every** note. `selectors.get_user_notes` already does `select_related('notebook', 'group')` and `prefetch_related('tags')`, so a list with any number of notes runs a fixed number of queries. Details: [Query optimization](../03_database_and_orm/query_optimization.md).
- **Pagination.** A list without pagination returns every record; for large collections use `PageNumberPagination` or `CursorPagination` (stable when records are being added).
- **Serialization is not free.** On thousands of objects a `ModelSerializer` is noticeably slower than `values()`; for heavy reports write a separate selector that returns dictionaries.

---

## Architectural consequences

**One model, three entrances.** HTML views, the admin and the API work with the same models and **the same selectors and services**. The rule "a view only coordinates" now means that both `views.py` and `api.py` are thin, and there is one copy of the logic.

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    B["browser"] --> VW["views.py<br>HTML, forms"]
    MOB["mobile app,<br>JS, bot"] --> API["api.py<br>DRF ViewSet"]
    ST["staff"] --> ADM["admin.py"]
    VW --> SEL["selectors.py"]
    API --> SEL
    VW --> SRV["services.py"]
    API --> SRV
    SEL --> M["models.py"]
    SRV --> M
    ADM --> M

    class B,MOB,ST step
    class VW,API,ADM success
    class SEL,SRV warning
    class M decision
```

**DRF, Django Ninja or FastAPI** (see also the comparison in the chapter [Django Ninja](django_ninja_templates_full.md)):

| | DRF | Django Ninja | FastAPI |
|---|---|---|---|
| Base | Django | Django | Starlette, separate from Django |
| Validation | serializers | Pydantic schemas from types | Pydantic |
| CRUD | ViewSet + router | functions with decorators | functions with decorators |
| OpenAPI / Swagger | a package (drf-spectacular) | built in | built in |
| Async | limited | yes | yes |
| Ecosystem | the largest: filters, JWT, throttling, documentation | smaller | large, but outside Django |
| When | a large Django project, a lot of standard CRUD, the team knows DRF | a Django project where you want types and async | a separate API service without Django |

---

## Check yourself

1. Which two jobs does a serializer do? How does `Serializer` differ from `ModelSerializer`?
2. What does `APIView.dispatch()` do before it calls the handler?
3. How does `has_permission()` differ from `has_object_permission()`? When is the second one not called?
4. Why is it better to build the API in Notes Chat App on `viewsets.ViewSet` with selectors and services than on `ModelViewSet`?
5. Why does someone else's note return `404` and not `403`?
6. What decides whether an unauthenticated client gets `401` or `403`?
7. How does `select_related` in a selector affect the speed of serializing a list?
8. When would you choose DRF, and when Django Ninja or FastAPI?

??? success "Answers"

    1. It converts objects to JSON-compatible data, and it checks and converts incoming data. In a `Serializer` you describe the fields yourself; a `ModelSerializer` takes them from the model and can `create` and `update`.
    2. It wraps `HttpRequest` in `Request`, runs authentication, checks permissions and throttling, and turns exceptions into responses.
    3. The first is for the action in general (before the handler), the second for a specific object, and only when the handler calls `get_object()`. In your own handlers without `get_object()` the selector checks the object.
    4. So that creation and changes go through `services` (transactions, the tag check) and reading goes through `selectors` with access limits; the logic is not duplicated between the HTML views and the API.
    5. The selector does not find a note outside the user's access; `404` does not reveal that such an `id` exists.
    6. The first class in `DEFAULT_AUTHENTICATION_CLASSES`: if it sets `WWW-Authenticate` (Basic, Token), it is `401`, otherwise (Session) `403`.
    7. Without it each note makes a separate query for its notebook (N+1); with it there is one `JOIN` for the whole list.
    8. DRF suits a large Django project with standard CRUD that needs the ecosystem; Ninja suits a Django project with types and async; FastAPI suits a separate API service without Django.

---

## What to read next

- [Serializers — Transport Layer](django_serializers_full.md): Input and Output serializers, the order of validation, turning domain errors into HTTP.
- [Permissions](../07_auth_and_security/permissions_full.md) and [OWASP Top 10](../07_auth_and_security/owasp_top_10_full.md): IDOR and access control.
- [JWT and API tokens](../07_auth_and_security/jwt_tokens_full.md): login for mobile and third-party clients without cookies.
- [Caching in Django](django_cache_full.md): when the API reads the same thing again and again.
- [Step 10. REST API](../tutorials/10_rest_api/index.md): the same API step by step in the Zero to Hero path.
- [Django Testing](../08_testing_and_quality/django_testing_full.md): `APITestCase` and the test database.
- [Django Ninja](django_ninja_templates_full.md): another approach to an API in Django.
- Documentation: [Django REST framework](https://www.django-rest-framework.org/), [drf-spectacular](https://drf-spectacular.readthedocs.io/).

---

**Next →** [Serializers](django_serializers_full.md) — the API works; now a closer look at the boundary between HTTP and the domain: how a serializer checks the input and formats the output.
