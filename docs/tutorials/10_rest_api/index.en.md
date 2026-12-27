---
title: "Django REST API tutorial: JSON for a mobile application"
description: "In step 10 notes become available as JSON, so that a mobile application can show them."
---

# Django REST API tutorial: JSON for a mobile application

**In short.** In step 10 notes become available as JSON, so that a mobile application can show them. Django REST Framework is added on top of the existing selectors and services, so the access rules are the same for the site and the API.

**Where we are in the story.** Taras is a mobile developer, and a page in the browser is not enough for him: "Give me JSON, and I'll show your notes in my app." Dmytro adds an API with Django REST Framework on top of the same selectors and services, so the access rules for HTML and for JSON are the same: Taras sees his own notes and the group's notes, but not his mother's.

> The learning project: **notes_chat_app**, the same one as in Steps 5–9.
>
> **Result:** the notes are available not only to the browser but also to programs: `GET/POST /api/notes/`, `GET /api/notes/<id>/`, `POST /api/notes/<id>/pin/`, as JSON, with the same access rules as the HTML part.

!!! warning "Prerequisites"
    Before you start, make sure you have completed:

    - [Step 3. CRUD and architecture](../03_crud_and_architecture/services_and_selectors.md): selectors and services
    - [Step 5. Auth and security](../05_auth_and_security/object_permissions.md): IDOR and access through groups
    - [Step 6. Testing](../06_testing/index.md): `TestCase`, running tests in Docker

---

## The problem

The application is deployed ([Step 9](../09_deployment/index.md)), and the notes live in PostgreSQL. But you can reach them only from a browser: every view returns HTML.

Now other clients appear: a mobile app, a Telegram bot, a script that collects the pinned notes every morning. They don't need HTML. They need **JSON** and predictable addresses. The rules stay the same: Bob sees his own notes and the notes of his groups, but not Alice's personal notes.

You could write an API by hand with `JsonResponse`, but then every endpoint repeats body parsing, field checks, error codes and the login check. **Django REST Framework (DRF)** takes this routine away.

---

## What you will learn

- **Serializers**: "what the client sees" (output) and "what the client may send" (input), kept separate
- **`ViewSet` and the router**: CRUD addresses from one class
- **An API on top of selectors and services**: not a single `Note.objects` in the API layer
- **IDOR protection in the API**: someone else's note → `404`
- **`APITestCase`**: API tests with `force_authenticate`
- **What's next:** JWT for mobile clients and a cache for heavy reads

---

## The learning project

The same `notes_chat_app`. This step adds:

- `djangorestframework` in `requirements.txt` and `"rest_framework"` in `INSTALLED_APPS`
- `REST_FRAMEWORK` in `notes_project/settings.py`
- `notes_app/api.py`: the serializers and `NoteViewSet`
- the `/api/` routes in `notes_project/urls.py`
- `notes_app/tests/test_api.py`: 4 tests, also run in CI (`.github/workflows/django-tests.yml`)

`selectors.py` and `services.py` **do not change**: the API uses what is already there.

---

## The resulting architecture

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    B["browser"] --> VW["views.py<br>HTML, forms"]
    MOB["mobile app,<br>bot, script"] --> API["api.py<br>NoteViewSet"]
    VW --> SEL["selectors.py<br>reading + access"]
    API --> SEL
    VW --> SRV["services.py<br>changes"]
    API --> SRV
    SEL --> M["models.py"]
    SRV --> M

    class B,MOB step
    class VW,API success
    class SEL,SRV warning
    class M decision
```

Two entry points, one logic. If an access rule changes in a selector tomorrow, it changes for both HTML and the API.

---

## Reading order

1. **[Serializers](serializers.md)**: installing DRF, `NoteOutputSerializer` and `NoteInputSerializer`
2. **[ViewSet and router](viewset_and_router.md)**: `NoteViewSet`, `@action pin`, `DefaultRouter`, real requests and responses
3. **[API tests](testing.md)**: `APITestCase`, the IDOR test, running in Docker and CI
4. **[What's next: JWT and cache](jwt_and_cache.md)**: when a session is not enough and when the database computes the same thing again
5. **[Checkpoint](checkpoint.md)**: verification, checklist, self-check

**How it works inside:** the chapter [REST API: Django REST Framework](../../06_application_architecture/drf_rest_api_full.md): the request lifecycle in DRF, permissions, common mistakes, DRF vs Django Ninja vs FastAPI.

---

## What's next in the story

The API works: Taras sees the notes in his mobile app. But Dmytro notices that most of the new code is now serializers, JSON and input validation, while Taras needs neither templates nor forms. Dmytro decides to try a framework built specifically for APIs: FastAPI. The story continues in the News Hub book: [the notes route on FastAPI](https://nikoriak.dev/news_hub/notes_tutorial/), with the same notes, Pydantic schemas instead of serializers, and SQLAlchemy instead of the Django ORM.

---

**Next →** [Serializers](serializers.md) — we start with how a note becomes JSON and how the data coming from Taras's app is checked.
