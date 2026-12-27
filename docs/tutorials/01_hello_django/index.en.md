---
title: "Django first app tutorial: a page, a model and the admin"
description: "In step 1 you install Django, open the first page, “Hello, Django!”, save a note in the database through the admin and show it in an HTML template."
---

# Django first app tutorial: a page, a model and the admin

**In short.** In step 1 you install Django, open the first page, “Hello, Django!”, save a note in the database through the admin and show it in an HTML template. The result is a small working project, `hello_project`.

**Where we are in the story.** Dmytro's notes are scattered: paper scraps on the fridge, "Saved Messages" in a messenger, three different apps, and the shopping list for his mother gets lost in a chat nobody rereads. Dmytro knows Python and decides to build his own place for notes, and to learn Django along the way. But first he has to understand how a browser talks to a server at all, so the first step is the smallest possible site, in a separate learning project.

> You will go from an **empty folder** to a full-fledged Django site with view functions,
> URL routing, an admin panel and your first model.
>
> **Learning project:** `hello_project` — a standalone application (SQLite, no PostgreSQL).
> This is the first step of the evolution. The final architecture will appear later.

---

## Step outcome

```
http://localhost:8000/        →  Hello, Django!
http://localhost:8000/about/  →  Це моя перша сторінка на Django!
http://localhost:8000/notes/  →  Список нотаток з HTML-шаблоном
http://localhost:8000/admin/  →  Адмін-панель (superuser)
```

---

## What you will learn

- How Django handles an HTTP request (the Request/Response cycle)
- Project structure: `startproject` vs `startapp`
- `manage.py` commands: runserver, migrate, createsuperuser, shell
- View functions: `HttpResponse`, `render`
- URL routes: `path()`, `include()`, `app_name`
- Django Admin: Users, Groups, registering models
- Your first model: `models.Model`, migrations, the ORM shell

---

## Structure after completing the step

```
hello_django/
├── venv/                      ← virtual environment
├── db.sqlite3                 ← SQLite database
├── manage.py                  ← CLI orchestrator
├── requirements.txt
├── hello_project/             ← project configuration
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
└── hello_app/                 ← our first app
    ├── models.py              ← Note model
    ├── views.py               ← index, about, note_list
    ├── urls.py                ← /, /about/, /notes/
    ├── admin.py               ← NoteAdmin
    ├── migrations/
    └── templates/
        └── hello_app/
            └── note_list.html
```

---

## Learning state vs Notes Chat App

| | hello_project (this step) | notes_chat_app (the final goal) |
|-|--------------------------|-------------------------------|
| Database | SQLite | PostgreSQL |
| Running | `python manage.py runserver` | Docker Compose |
| Auth | Basic admin | `@login_required`, Groups, IDOR protection |
| Views | `HttpResponse` + `render` | 15+ FBVs with selectors/services |
| Templates | A single `note_list.html` | A full Bootstrap 5 SaaS hierarchy |

---

## Reading order for this step

1. **[Environment and first run](environment.md)** — venv, Django, startproject, the first run
2. **[Project structure](project_structure.md)** — anatomy of Request/Response, manage.py, settings.py
3. **[URLs and Views](urls_and_views.md)** — view functions, URL patterns, reverse()
4. **[Django Admin](admin.md)** — the admin panel, your first model, the ORM shell
5. **[Templates](templates.md)** — your first HTML template, render(), the MVT architecture
6. **[Checkpoint](checkpoint.md)** — checklist, common mistakes, practical exercises

---

**Theory for this step:** [Part I. Web Foundation](../../01_web_foundations/README.md) and [Part II. Django Core](../../02_django_core/README.md): HTTP, the request path, URLs, views.

**Next →** [Environment and First Run](environment.md) — the first move: a virtual environment and an empty project that opens in the browser.
