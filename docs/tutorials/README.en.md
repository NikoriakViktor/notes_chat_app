---
title: "Django tutorial for beginners: 10 steps from zero to deploy"
description: "This is a step-by-step Django tutorial: from installation and the first page to an application with login, tests, a chat, Docker and a REST API."
---

# Django tutorial for beginners: 10 steps from zero to deploy

**In short.** This is a step-by-step Django tutorial: from installation and the first page to an application with login, tests, a chat, Docker and a REST API. Each step adds one feature and leaves a working application. You only need to know Python.

This route takes you from an empty directory to a production-ready Django application with a WebSocket chat, Docker Compose, authentication and CI.

Each step solves **one specific problem** and leaves behind a working application.

---

## The story of the route

This route follows Dmytro. It's 2021; Dmytro knows Python but doesn't know Django yet. His notes are scattered: paper scraps on the fridge, "Saved Messages" in a messenger, three different apps, and the shopping list for his mother Olena gets lost in a chat nobody rereads. Dmytro decides to build his own place for notes, and to learn Django along the way. He goes through Steps 1–4 on small learning projects, and from Step 5 on he builds the real app that his mother and his friend Taras use. Every step starts with something that hurts Dmytro: see the "What hurts Dmytro" column in the [summary table](#summary-table-of-steps).

---

## Route map

```mermaid
flowchart LR
    subgraph PREP["Preparation"]
        direction TB
        S0["0 · Environment<br>Python, pyenv, Docker"]
    end
    subgraph SOLO["Steps 1–4: standalone learning projects"]
        direction TB
        S1["1 · Hello Django<br>hello_project"] --> S2["2 · First model<br>bootstrap_notes"] --> S3["3 · CRUD + arch<br>notes_project"] --> S4["4 · Forms + UI<br>crispy_notes"]
    end
    subgraph APP["Steps 5–10: notes_chat_app"]
        direction TB
        S5["5 · Auth"] --> S6["6 · Tests"] --> S7["7 · WebSocket"] --> S8["8 · Celery"] --> S9["9 · Deployment"] --> S10["10 · REST API"]
    end
    PREP --> SOLO --> APP

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    class S0 step;
    class S1,S2,S3,S4 decision;
    class S5,S6,S7,S8,S9,S10 success;
```

Steps 1–4 are standalone learning projects.
Steps 5–10 develop **notes_chat_app** (the final production application).

---

## Route projects

```text
hello_project        ← Step 1  — views, the first model, Django Admin, SQLite
bootstrap_notes      ← Step 2  — ModelForm, CRUD, Bootstrap 5
notes_project        ← Step 3  — CRUD, selectors/services, PostgreSQL
crispy_notes         ← Step 4  — ModelForm, Bootstrap 5, template inheritance
notes_chat_app       ← Steps 5–10 — auth, testing, WebSocket, Celery, Docker, CI, REST API
```

Each standalone project is a **separate repository**, not a branch of notes_chat_app.
It shows only the concept needed at that step.

---

## Summary table of steps

| # | Name | What hurts Dmytro | Project | New concept | Knowledge | Completion criterion |
|--:|-------|-------------------|--------|---------------|-----------|---------------------|
| 0 | [Environment](#step-0-environment) | wants to learn Django: where to start? | — | Python, pyenv, Docker | — | `python -c "import django; print(django.__version__)"` |
| 1 | [Hello Django](#step-1-hello-django) | doesn't understand how a browser talks to a server | hello_project | MTV, URLconf, HttpResponse | I, II | `curl http://127.0.0.1:8000/` → 200 |
| 2 | [First model](#step-2-the-first-model) | a note can be added only in the admin | bootstrap_notes | the model and migrations in detail, ModelForm, CRUD, PRG | III, IV | a note created through `/notes/new/` |
| 3 | [CRUD + arch](#step-3-crud-and-architecture) | notebooks and tags, and the views are bloated with logic | notes_project | selectors/services, PostgreSQL | VI | a unit TestCase passes |
| 4 | [Forms + UI](#step-4-forms-and-bootstrap) | filling in the form on a phone is awkward, and every view passes the data for the menu | crispy_notes | ModelForm, Bootstrap 5 | IV, V | a crispy form in the browser |
| 5 | [Auth + security](#step-5-authentication-and-security) | his mother and Taras want in too: each must see only their own | notes_chat_app | IDOR, Q-filter, Groups | VII | the IDOR test fails without the fix and passes after it |
| 6 | [Testing](#step-6-testing) | his change may break his mother's shopping list | notes_chat_app | TransactionTestCase, Selenium | VIII | 200+ tests green |
| 7 | [WebSocket](#step-7-async-and-websocket) | "I've already bought the milk!": calls instead of chat messages | notes_chat_app | Channels, Redis, ASGI | IX | the consumer test passes |
| 8 | [Celery](#step-8-celery-and-background-tasks) | his mother forgot the "doctor's appointment at 10:00" | notes_chat_app | Celery Worker, Beat, Redis broker, HTTP polling | VI | reminders arrive by email + toast in the browser |
| 9 | [Deployment](#step-9-deployment-and-ci) | the app lives only on his laptop | notes_chat_app | Docker Compose, Nginx, CI | X | GitHub Actions: green |
| 10 | [REST API](#step-10-rest-api) | Taras: "Give me JSON" for his mobile app | notes_chat_app | DRF: serializers, ViewSet, router; then JWT and cache | VI, VII | `test_api`: 4 tests green |

---

## The ladder { #growth }

Every step adds one ability and leaves one thing missing. The next step starts from it.

| Step | What the application can already do | Growth point: what is missing |
|--:|---|---|
| 1 | a page, a table of notes, the admin | only the administrator adds a note |
| 2 | a form; create, change, delete | one table: no notebooks, no tags |
| 3 | notebooks, tags, relations; reading and writing apart from the views | every view collects the data for the menu itself, the form is awkward on a phone |
| 4 | a shared layout, a menu, convenient forms | anyone who knows the address opens the note |
| 5 | login, an owner, groups | the access rules were checked by hand, once |
| 6 | tests guard every rule | new things show up only after a page refresh |
| 7 | a live group chat | the code runs only when someone opens the site |
| 8 | reminders fire on their own | everything lives on a laptop |
| 9 | the server works without the laptop | the server returns only HTML, and the app needs JSON |
| 10 | JSON under the same access rules | tokens and a cache for the API: two exercises at the end |

---

## Step 0. Environment

**Problem:** nothing runs.

**What we install:** Python (through pyenv), Git, Docker Desktop, VS Code + the Python extension.

**Check:**

```bash
python --version        # 3.12.x
docker version          # Engine: 24+
git --version           # 2.x
python -c "import django; print(django.__version__)"  # 5.2.x
```

**New concepts:** virtual environment, PATH, Docker daemon.

---

## Step 1. Hello Django

> **Step 1:** [Django first app tutorial: a page, a model and the admin](01_hello_django/index.md) · **Older version:** [01: The first Django page](01_first_django_page.md) · [README_1](README_1.md)

**Problem:** how do you make a browser get a response from Python?

**What we build:** `hello_project`, an empty Django project with one view.

```bash
django-admin startproject hello_project .
python manage.py runserver
```

**Architecture at this step:**

```
Browser → urls.py → view function → HttpResponse
```

**New concepts:** MTV, URLconf, `HttpResponse`, `DEBUG`, `INSTALLED_APPS`.

**Common mistakes:**

- `ModuleNotFoundError: No module named 'django'`: the virtual environment is not activated
- `Error: That port is already in use`: another `runserver` is running

**Notes Chat App:** a similar structure `notes_project/urls.py` → `notes_app/views.py`, but with 15+ views instead of one.

---

## Step 2. The first model

> **Step 2:** [Django CRUD app tutorial with Bootstrap 5: a notes project](02_first_model/index.md) · **Older version:** [02: The first model](02_first_model_tutorial.md) · [README_2](README_2.md)

**Problem:** the notes are in the database, but only the admin can add or change them.

**What we build:** `bootstrap_notes`: the `Note` model with migrations, the `NoteForm` form, pages to create, change and delete a note.

```python
class Note(models.Model):
    title   = models.CharField(max_length=200)
    content = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
```

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

**Architectural change:** stateless HTTP → data is stored in SQLite between requests.

**New concepts:** `models.Model`, migration graph, `__str__`, `ForeignKey`, `on_delete`, Django Admin, QuerySet.

**Common mistakes:**

- Forgetting `makemigrations` after changing a model
- `IntegrityError: NOT NULL constraint`: a required field without a default

**Notes Chat App:** `notes_app/models.py` has 10 models with ForeignKey, M2M and `on_delete=CASCADE` / `SET_NULL`. SQLite is replaced by PostgreSQL starting from Step 3.

---

## Step 3. CRUD and architecture

> **Step 3:** [Django project architecture tutorial: models to PostgreSQL](03_crud_and_architecture/index.md) · **Older version:** [03: CRUD](03_crud.md) · [README_3](README_3.md) · **CBV:** [README_4](README_4.md)

**Problem:** the view gets fat: ORM queries, validation and HTTP logic are mixed in one function.

**What we build:** `notes_project`, CRUD with `selectors.py` and `services.py`, PostgreSQL.

**How the code gets there:**

```text
def note_list(request):
    notes = Note.objects.filter(user=request.user)  # ORM in the view
    ...

# Duplicated in 5 views → we extract it:

# selectors.py
def get_notes_for_user(user):
    return Note.objects.filter(user=user)  # read only

# services.py
def create_note(user, title, content):
    return Note.objects.create(user=user, title=title, content=content)  # mutation only
```

**Moving from SQLite → PostgreSQL:**

```text
SQLite: no full FOREIGN KEY constraints, limited concurrent writes
PostgreSQL: transactions, indexes, ON DELETE CASCADE/SET NULL, UNIQUE constraints
```

**New concepts:** PRG (Post/Redirect/Get), thin view, selector (read-only), service (mutation), `get_object_or_404`.

**Common mistakes:**

- Returning a lazy QuerySet from a selector → `SynchronousOnlyOperation` in an async context
- A mutation in a selector (a layer violation)
- `TypeError` if the view and service parameters do not match

---

## Step 4. Forms and Bootstrap

> **Step 4:** [Django dashboard tutorial: templates, forms and a sidebar](04_templates_and_forms/index.md) · **Older version:** [04: Templates + Bootstrap](04_templates_bootstrap.md) · [README_5](README_5.md)

**Problem:** the form is awkward to fill in on a phone, and every view passes the data for the menu.

**What we build:** `crispy_notes`: `ModelForm`, crispy-forms, Bootstrap 5, a SaaS dashboard.

```python
class NoteForm(forms.ModelForm):
    class Meta:
        model  = Note
        fields = ['title', 'content', 'priority']

    def clean_title(self):
        title = self.cleaned_data['title']
        if len(title) < 3:
            raise ValidationError("Заголовок занадто короткий.")
        return title
```

**Template inheritance:**

```
templates/base.html           ← DOCTYPE, head, navbar
└── templates/layouts/dashboard.html  ← sidebar, content block
    └── notes_app/note_list.html       ← a specific page
```

**FBV vs CBV:**

```text
FBV: explicit if request.method == 'POST': more code, but more transparent
CBV: CreateView, UpdateView: less boilerplate, but harder to debug
→ notes_chat_app chooses FBV for explicitness and flexibility with permissions
```

**New concepts:** `ModelForm`, `clean_<field>`, CSRF, `{{ form|crispy }}`, `{% extends %}`, `{% block %}`, `{% include %}`.

---

## Step 5. Authentication and security

> **Step 5:** [Django authentication tutorial: login, groups and passwords](05_auth_and_security/index.md) · **Older version:** [05: Auth and security](05_authentication.md) · [README_6](README_6.md)

**Problem:** anyone can read and edit other people's notes (IDOR).

**What we add to notes_chat_app:**

- `@login_required`: only authenticated users see notes
- Object-level permissions: `Note.user == request.user OR group`
- `UserProfile` (1:1 to `User`)
- `Group` sharing: several users have shared access
- Password reset flow

**The IDOR attack and the defense:**

```python
# VULNERABLE: only login is checked, not ownership
@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)  # any note at all!
    ...

# SAFE: Q-filter by owner and group
def get_note_for_user(pk, user):
    user_groups = user.groups.all()
    return get_object_or_404(
        Note,
        Q(pk=pk) & (Q(user=user) | Q(group__in=user_groups))
    )
```

**New concepts:** `request.user`, `login_required`, sessions, `UserProfile`, `Q` objects, IDOR, `AbstractBaseUser`, password hashing, `authenticate()`.

**Common mistakes:**

- `@login_required` ≠ an object-level permission → IDOR
- Checking `note.user == request.user` without accounting for group sharing

---

## Step 6. Testing

> **Step 6:** [Django testing step by step: from models to Selenium](06_testing/index.md) · **Older version:** [06: Testing](06_testing_tutorial.md) · [README_7](README_7.md)

**Problem:** refactoring breaks things nobody notices.

**Test suite architecture:**

```text
test_models.py    — check constraints, __str__, on_delete behaviour
test_services.py  — check the return value + persistence
test_forms.py     — valid data, invalid data, custom clean_
test_views.py     — Client + force_login, status codes, redirect targets
test_consumers.py — WebsocketCommunicator + TransactionTestCase (not TestCase!)
test_selenium.py  — E2E in a real browser (StaticLiveServerTestCase)
```

**Critical: TransactionTestCase for consumer tests:**

```text
TestCase wraps each test in a transaction → rollback after the test.
An async consumer reads the DB from a separate worker thread —
  that transaction is invisible to it → the setUp objects "disappear".
ALWAYS use TransactionTestCase for consumer tests.
```

**Running:**

```bash
# Unit + integration + consumer
docker compose run --rm web python manage.py test \
  notes_app.tests.test_models notes_app.tests.test_services \
  notes_app.tests.test_forms notes_app.tests.test_views \
  notes_app.tests.test_consumers -v 2

# Selenium E2E (requires the stack to be running)
docker compose up -d
docker compose exec web python manage.py test notes_app.tests.test_selenium -v 2
```

**New concepts:** AAA (Arrange/Act/Assert), `setUp`, `force_login`, `WebsocketCommunicator`, `StaticLiveServerTestCase`, CI YAML.

---

## Step 7. Async and WebSocket

> **Step 7:** [Django WebSocket chat tutorial: async views and Channels](07_async_django/index.md) · **Older version:** [07: Async and WebSocket](07_async.md) · [README_8](README_8.md) · [README_9](README_9.md)

**Problem:** HTTP request/response is not suitable for real time: 100 clients = 100 requests/sec with polling.

**How the code gets there:**

```text
HTTP polling
  setInterval(() => fetch('/new-messages/'), 1000)
  → 100 clients = 100 requests/sec: inefficient

WebSocket
  → one long-lived connection
  → the server can push events without a request from the client
  → Django Channels: an ASGI handler for WS
  → Redis channel layer: broadcast to a group
```

**The ASGI stack:**

```
Browser WS connect
  → Nginx (proxy_pass ws://)
  → Daphne ASGI server
  → ProtocolTypeRouter (asgi.py)
  → AuthMiddlewareStack  (reads the session cookie → scope["user"])
  → URLRouter (routing.py: /ws/groups/<pk>/chat/)
  → GroupChatConsumer
```

**Critical implementation details:**

```python
# asgi.py: get_asgi_application() BEFORE importing notes_app
django.setup() → get_asgi_application() → from notes_app.consumers import ...

# consumers.py: never call the sync ORM directly
history = await database_sync_to_async(
    lambda: list(ChatMessage.objects.filter(group=group_pk).values(...))
)()  # list() materializes the QuerySet BEFORE leaving the worker

# RedisChannelLayer (settings.py):
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [REDIS_URL], "socket_timeout": None},
        #                                 ^^^^^^^^^^^^^^^^^^^
        #                     None = no timeout for idle WS
    }
}
```

**New concepts:** `asyncio`, coroutine, `await`, ASGI vs WSGI, `AsyncWebsocketConsumer`, channel layer, `group_send`, `database_sync_to_async`.

---

## Step 8. Celery and background tasks

> **Step 8:** [Django Celery Redis tutorial: scheduled email reminders](08_background_tasks/index.md) · **Older version:** [08: Celery and background tasks](08_celery.md)

**Problem:** Django cannot send an email at exactly the scheduled time: a view runs only in response to a request.

**Two levels of reminders:**

```text
Email (Celery Worker)
  Celery Beat → every 60 sec → @shared_task send_reminder_notifications()
  → Reminder.filter(remind_at__lte=now, is_sent=False)
  → send_mail() → reminder.is_sent = True
  → _schedule_next() → a new Reminder if repeat_pattern ≠ none

Browser Toast (HTTP polling)
  reminders.js → every 60 sec → GET /reminders/check/
  → JsonResponse({reminders: [...]})
  → Bootstrap Toast for new ones (sessionStorage for deduplication)
```

**Redis DB allocation:**

```text
Redis DB 0 — Django Channels channel layer (WebSocket)
Redis DB 1 — Celery broker and result backend
```

**Docker Compose services:**

```yaml
celery-worker:
  command: celery -A notes_project worker -l info --concurrency=2
celery-beat:
  command: celery -A notes_project beat -l info   # exactly 1 instance!
```

**New concepts:** `@shared_task`, Celery Beat, broker, `CELERY_BEAT_SCHEDULE`, `relativedelta`, HTTP polling, Bootstrap Toast API, `sessionStorage`, `@override_settings(EMAIL_BACKEND=...)`, `mail.outbox`.

---

## Step 9. Deployment and CI

> **Step 9:** [Django Docker deployment tutorial: the whole stack in containers](09_deployment/index.md) · **Older version:** [09: Deployment](09_deployment_tutorial.md) · [README_9](README_9.md)

**Problem:** the application only works locally.

**The Docker Compose stack:**

```yaml
services:
  db:       # PostgreSQL + PostGIS
  redis:    # the channel layer for Channels
  web:      # Django (Daphne ASGI)
  nginx:    # reverse proxy, SSL termination, static files
  ngrok:    # a public HTTPS tunnel for development
  selenium: # Selenium Grid for E2E tests
```

**Production checklist:**

```text
✓ DEBUG=False
✓ SECRET_KEY — from env, not in the code
✓ DATABASE_URL — missing → Exception (no SQLite fallback!)
✓ ALLOWED_HOSTS — specific domains
✓ Static files — through Nginx, not Django
✓ DebugExceptionMiddleware — only if DEBUG=True
✓ HTTPS — CSRF_TRUSTED_ORIGINS, SESSION_COOKIE_SECURE
```

**GitHub Actions CI:**

```yaml
jobs:
  test:       # unit + integration + consumer tests
  selenium:   # E2E in Selenium Grid
```

**New concepts:** `Dockerfile`, multi-service `docker-compose.yml`, `ENTRYPOINT`, Nginx `proxy_pass`, `collectstatic`, the `.env` file, GitHub Actions workflow.

---

## Step 10. REST API

> **Tutorial:** [10: REST API](10_rest_api/index.md)

**Problem:** the notes are available only to the browser; a mobile app, a bot or a script needs JSON.

**What we build:** `notes_app/api.py`, a DRF notes API **on top of the existing** selectors and services:

```text
GET  /api/notes/            list (the user's notes and their groups' notes, ?search=)
POST /api/notes/            create; the owner is request.user
GET  /api/notes/<id>/       one note; someone else's → 404
POST /api/notes/<id>/pin/   pin / unpin
```

**Architecture at this step:**

```
browser  → views.py ─┐
                     ├─► selectors.py / services.py → models.py
program  → api.py  ──┘
```

**New concepts:** Input/Output serializers, `viewsets.ViewSet`, `@action`, `DefaultRouter`, `APITestCase`, `force_authenticate`.

**What's next in this step:** [JWT](../07_auth_and_security/jwt_tokens_full.md) for clients without a browser and a [cache](../06_application_architecture/django_cache_full.md) for repeated reads: exercises with full chapters in the book.

---

## Architectural evolution across the whole route

| Step | DB | Auth | Forms | Tests | Deploy | Background process |
|-----:|----|----|-------|-------|--------|----------------|
| 1 | SQLite | — | — | — | runserver | — |
| 2 | SQLite | — | Admin + ModelForm | — | runserver | — |
| 3 | PostgreSQL | — | raw HTML | TestCase | runserver | — |
| 4 | SQLite | — | ModelForm + crispy | Form tests | runserver | — |
| 5 | PostgreSQL | login_required + Q-filter | ModelForm | IDOR test | runserver | — |
| 6 | PostgreSQL | ✓ | ✓ | 200+ tests | runserver | — |
| 7 | PostgreSQL | ✓ | ✓ | + consumer | Daphne ASGI | — |
| 8 | PostgreSQL | ✓ | ✓ | + test_tasks | Daphne ASGI | Celery Worker + Beat |
| 9 | PostgreSQL | ✓ | ✓ | + Selenium | Docker + Nginx + CI | Celery Worker + Beat |
| 10 | PostgreSQL | + API (session) | + serializers | + test_api | Docker + Nginx + CI | Celery Worker + Beat |

---

## What's next

After finishing the Zero to Hero route:

- **[Notes Chat App Deep Dive](../12_final_project/README.md)**: a full architectural breakdown of the final application
- **[The Django book](../index.md)**: the theoretical foundation for deepening your knowledge
- **[Labs](../labs/README.md)**: practice without step-by-step hints
- **[The notes route on FastAPI](https://nikoriak.dev/news_hub/notes_tutorial/)**: the story continues as Dmytro tries a framework built specifically for APIs (the News Hub book)

---

**Next →** [Step 0 — Environment](../00_getting_started/local_setup.md) — the route starts with your workspace: Python, a virtual environment and Docker, without which no step will run.
