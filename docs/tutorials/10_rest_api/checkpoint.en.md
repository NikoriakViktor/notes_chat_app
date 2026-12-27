---
title: "Django REST API checklist: 400, 403 and 404 errors"
description: "Step 10 is done if the API is closed without login, the list shows only the notes you may see, and you cannot pin someone else's group note: the answer is 403."
---

# Django REST API checklist: 400, 403 and 404 errors

**In short.** Step 10 is done if the API is closed without login, the list shows only the notes you may see, and you cannot pin someone else's group note: the answer is `403`. Below are real test output, common errors and questions.

## Check that the step works { #check }

The API tests (from the repository root):

```text
$ docker compose run --rm web python manage.py test notes_app.tests.test_api -v 2
...
Ran 4 tests in 0.959s

OK
```

The API responses for an anonymous user and Bob are in the real session table in [ViewSet and router](viewset_and_router.md#session). In short, what you should get:

```text
anon  GET  /api/notes/            403
bob   GET  /api/notes/            200   only «Список покупок»
bob   GET  /api/notes/1/          404   Alice's personal note
bob   POST /api/notes/            201   owner: bob
bob   POST /api/notes/            400   {"priority": 9} without title
bob   POST /api/notes/2/pin/      200   is_pinned: true
```

## Checklist { #checklist }

- [ ] `djangorestframework` in `requirements.txt`, `"rest_framework"` in `INSTALLED_APPS`.
- [ ] `REST_FRAMEWORK`: `SessionAuthentication` and `IsAuthenticated`.
- [ ] `NoteOutputSerializer` has an explicit `fields` without `user` and `group`; `priority_label` comes from `get_priority_display`.
- [ ] `NoteInputSerializer` has no `user`, `id`, `is_pinned` fields.
- [ ] `NoteViewSet` is a `viewsets.ViewSet`, not a `ModelViewSet`; `notes_app/api.py` has no `Note.objects`.
- [ ] Reads go through `selectors.get_user_notes` / `selectors.get_note_detail`; changes through `services.create_note` / `services.toggle_pin_note`.
- [ ] `Note.DoesNotExist` turns into `NotFound` → `404`.
- [ ] `router.register("notes", NoteViewSet, basename="api-note")`, and `path("api/", include(router.urls))` comes before `path("", include("notes_app.urls", ...))`.
- [ ] `test_api`: 4 tests, `OK`; the IDOR test fails if you put `Note.objects.all()` in `list`.
- [ ] The Browsable API opens at `http://localhost:8001/api/notes/` after login.
- [ ] You can explain what changes in the code and the tests if you add JWT ([What's next](jwt_and_cache.md#jwt)).

## Common mistakes { #mistakes }

| Symptom | Cause | What to do |
|---|---|---|
| `ModuleNotFoundError: No module named 'rest_framework'` | the package is not installed in the image | `docker compose build web` after changing `requirements.txt` |
| `/api/notes/` returns the application's HTML 404 page | `path("", include("notes_app.urls"))` comes before `api/` | move `api/` higher |
| `AssertionError: basename argument not specified, and could not automatically determine the name from the viewset, as it does not have a .queryset attribute.` | the `ViewSet` has no `queryset` | `router.register(..., basename="api-note")` |
| Bob sees all notes | the ViewSet uses `Note.objects.all()` instead of a selector | selectors only |
| `POST` from browser JS → `403 CSRF Failed` | `SessionAuthentication` requires CSRF | the `X-CSRFToken` header from the `csrftoken` cookie |
| a test expects `401` and gets `403` | the first authentication class is `SessionAuthentication` | that is expected; `401` comes with JWT first |

## Self-check { #self-check }

1. Why does the API have separate serializers for input and output?
2. Why does someone else's note return `404` and not `403`?
3. What happens to the API if the access rule in `get_user_notes` changes?
4. Why is `basename` needed in `router.register`?
5. How does `force_authenticate` in a test differ from a real login?

??? success "Answers"

    1. The output shows the fields the client may see; the input only those it may set. Otherwise the client could send `user` or `is_pinned` and change what the server decides.
    2. The selector does not find a note outside the user's access. `404` does not reveal that a note with that id exists.
    3. It changes for both the API and the HTML part at once: both entry points use the same selector.
    4. The router takes the route names from the ViewSet's `queryset`. A `viewsets.ViewSet` doesn't have one, so we set the name ourselves: `api-note-list`, `api-note-detail`, `api-note-pin`.
    5. It sets `request.user` right away, without going through login, the session and CSRF. The test checks the API rules; other tests check the login.

## What's next { #next }

**Growth point.** The API follows the same access rules, but it recognises a person by a browser session. A token suits a mobile app better, and a list requested every minute asks for a cache. You can now take both of these steps on your own.

- [Notes Chat App: project overview](../../12_final_project/README.md): the next page, the whole application in one picture.
- [JWT and API tokens](../../07_auth_and_security/jwt_tokens_full.md) and [Caching in Django](../../06_application_architecture/django_cache_full.md): two exercises for the API.
