---
title: "Django practice exercises: three levels on a real project"
description: "Three levels of tasks on a finished application: add a field to a model, build a notes archive with a service and a test, prepare Docker for production."
---

# Django practice exercises: three levels on a real project

**In short.** Three levels of tasks on a finished application: add a field to a model, build a notes archive with a service and a test, prepare Docker for production. Each has steps and signs that show it worked.

What you already have: the whole application, its architecture and its tests. What this page adds: **tasks at three levels** — changing the application yourself.

Practical tasks for Notes Chat App at three difficulty levels.

---

## Level 1 — Minimal

Add a new field to the `Note` model, create and apply a migration, and show the field in the detail template.

**Steps:**

1. Add the field in `notes_app/models.py` (for example, `color = models.CharField(max_length=7, default='#808080', blank=True)`).
2. Create the migration: `docker compose run --rm web python manage.py makemigrations`.
3. Apply it: `docker compose run --rm web python manage.py migrate`.
4. Show the field in `templates/notes_app/note_detail.html`.

**Done when:**

- The migration file exists in `notes_app/migrations/`.
- `manage.py check` passes without errors.
- The template displays the field without errors.
- Existing tests pass: `docker compose run --rm web python manage.py test notes_app.tests.test_models -v 2`.

---

## Level 2 — Core

Add an archive/unarchive flow through a service, a view, a URL, and a test.

**Steps:**

1. `Note` already has an `is_archived` field; use it.
2. Add a function in `notes_app/services.py` (similar to `toggle_pin`).
3. Add a selector in `notes_app/selectors.py` to fetch archived notes.
4. Add a view in `notes_app/views.py`.
5. Add a URL in `notes_app/urls.py`.
6. Add a test in `notes_app/tests/test_services.py` or `test_views.py`.

**Done when:**

- The business logic lives in `services.py` (not in the view).
- The read query lives in `selectors.py`.
- Access rules are tested (it is impossible to archive someone else's note).
- All existing tests pass.

---

## Level 3 — Advanced

Restore the async HTTP demo or prepare Docker for production.

### Option A: Async HTTP demo

Current state: `async_views.py`, `async_selectors.py`, `async_services.py` are absent from the working tree.

Implement an async view for the note list:

- Use `async def note_list_async(request)`.
- Wrap the ORM calls with `database_sync_to_async`.
- Register the URL.
- Write a test.

### Option B: Production Docker

1. Without `SECRET_KEY`, `settings.py` silently uses a development key. Make the application refuse to start with `DJANGO_DEBUG=0` and no `SECRET_KEY`.
2. Set `DJANGO_ALLOWED_HOSTS` and `DJANGO_SECURE=1` and run `python manage.py check --deploy`.
3. Write a test: with `DJANGO_DEBUG=0` the 500 error page shows no traceback.
4. Turn off `--reload`: `UVICORN_RELOAD=0`.
5. Document all the changes.

**Done when (both options):**

- The command is documented.
- Tests / checks pass, or the blocker is described honestly.
- Existing features do not break.

---

**Next →** [The notes route on FastAPI](https://nikoriak.dev/news_hub/notes_tutorial/) — the story goes on. Taras got his JSON, and Dmytro noticed that most of the new code is serializers and input validation, while Taras needs neither templates nor forms. He tries a framework made precisely for APIs: the same notes, Pydantic schemas instead of serializers and SQLAlchemy instead of the Django ORM (the News Hub book).

Shorter tasks with solutions are at the end of steps [3](../tutorials/03_crud_and_architecture/checkpoint.md#tasks), [4](../tutorials/04_templates_and_forms/checkpoint.md#tasks), [6](../tutorials/06_testing/checkpoint.md#try-yourself) and [7](../tutorials/07_async_django/checkpoint.md#tasks) of the tutorial.
