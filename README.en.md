# Notes Chat App

[Українська](README.md) · **English**

An educational Django repository that takes a student from web foundations to a finished Django application with notes, lists, group access, and a WebSocket chat.

## About the project

`Notes Chat App` shows how a Django application grows:

- from URL routing and function-based views;
- to models, migrations, the ORM, and query optimization;
- to forms, templates, Bootstrap, and Crispy Forms;
- to services/selectors, authentication, permissions, and tests;
- to ASGI, Django Channels, and a WebSocket chat;
- to thinking about Docker, Redis, PostgreSQL, and deployment.

The project UI uses the name `CrispyNotes`. The Django project package is `notes_project`, and the Django app is `notes_app`.

## Features

| Area | Implementation |
| --- | --- |
| Notes | CRUD, search, notebooks, tags, priority, pinned |
| Todo lists | lists, items, toggle, direct sharing |
| Shopping lists | items, quantity, estimated price, sharing |
| Groups | creating groups, members, group-owned notes/shopping lists |
| Chat | real-time group chat via Django Channels |
| Auth | registration, login/logout, password change/reset templates |
| Tests | models, services, forms, views, consumers, Selenium |

## Technologies

- Python 3.12 in the audit environment.
- Django `>=5.2,<6.0`.
- Bootstrap 5 and Bootstrap Icons.
- `django-crispy-forms` + `crispy-bootstrap5`.
- Django Channels, Daphne, Uvicorn, `channels-redis`.
- PostgreSQL only: without `DATABASE_URL`, `settings.py` raises an exception (SQLite is not used).
- PostgreSQL and Redis via environment variables.
- Selenium, coverage, GitHub Actions.

## Try it in the cloud

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/NikoriakViktor/notes_chat_app)

You need the address of a free Neon database. Step by step: [Render and Neon](docs/11_deployment/deploy_15b_render_neon.en.md). Demo logins: `demo_dmytro`, `demo_olena`, `demo_taras`, password `demo1234`.

## Quick start

```bash
git clone https://github.com/NikoriakViktor/notes_chat_app.git
cd notes_chat_app

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Main URLs

| URL | Purpose |
| --- | --- |
| `/` | home page |
| `/register/` | registration |
| `/accounts/login/` | login |
| `/notes/` | notes |
| `/todo/` | todo lists |
| `/shopping/` | shopping lists |
| `/groups/` | groups |
| `/groups/<pk>/chat/` | chat HTML page |
| `/ws/groups/<pk>/chat/` | WebSocket endpoint |
| `/admin/` | Django admin |

## Architecture

```mermaid
flowchart TD
    Browser["Browser"] --> URLs["notes_project/urls.py"]
    URLs --> AppURLs["notes_app/urls.py"]
    AppURLs --> Views["notes_app/views.py"]
    Views --> Forms["notes_app/forms.py"]
    Views --> Selectors["notes_app/selectors.py"]
    Views --> Services["notes_app/services.py"]
    Selectors --> Models["notes_app/models.py"]
    Services --> Models
    Models --> DB["PostgreSQL"]
    Browser --> JS["group_chat.js"]
    JS --> ASGI["notes_project/asgi.py"]
    ASGI --> Consumer["notes_app/consumers.py"]
    Consumer --> ChannelLayer["InMemory or Redis channel layer"]
```

## Documentation

The book is built with [Zensical](https://zensical.org/) (the successor of Material for MkDocs) from the same `mkdocs.yml`.
Zensical doesn't run `mkdocs-static-i18n`, so `tools/build_site.py` builds both languages: Ukrainian into `site/`,
English (`*.en.md`, menu labels from `nav_translations`) into `site/en/`.

**Online:** https://nikoriak.dev/notes_chat_app/

### Local preview

```bash
source .venv/bin/activate
pip install -r requirements-docs.txt
python tools/build_site.py
python -m http.server -d site 8000
```

Open in your browser: **http://localhost:8000** (English: **http://localhost:8000/en/**).

Fallback: MkDocs from the same `mkdocs.yml` (reloads whenever a `.md` file changes):

```bash
pip install -r requirements-mkdocs.txt
mkdocs serve
```

### Publishing to GitHub Pages

```bash
git add mkdocs.yml requirements-docs.txt requirements-mkdocs.txt tools/build_site.py docs/ .github/workflows/docs.yml
git commit -m "docs: update documentation"
git push
```

GitHub Actions automatically builds the site (Zensical) and deploys it to the `gh-pages` branch.
If Zensical breaks: **Actions → Docs — Build & Deploy → Run workflow**, `builder` = `mkdocs`.
Status: https://github.com/NikoriakViktor/notes_chat_app/actions

> **First deploy:** go to **Settings → Pages**, choose Source = `gh-pages` / `/ (root)`, and click Save.

### Documentation structure

| Section | Description |
|--------|------|
| [Book](docs/00_getting_started/README.md) | 12 modules: Web → Django → DB → Forms → Frontend → Architecture → Auth → Testing → Async → Linux → Deploy |
| [Notes Chat App](docs/12_final_project/README.md) | Architecture, models, tests, and deployment of the final project |
| [Practice](docs/tutorials/README.md) | Tutorials and labs |
| [Reference](docs/reference/README.md) | Cheatsheets, glossary, troubleshooting |
| [For teachers](docs/TEACHING_GUIDE.md) | Teaching guide, learning path |

## Learning path

1. [Getting started](docs/00_getting_started/README.md)
2. [Web foundations](docs/01_web_foundations/README.md)
3. [Django core](docs/02_django_core/README.md)
4. [Database and ORM](docs/03_database_and_orm/README.md)
5. [Forms and validation](docs/04_forms_and_validation/README.md)
6. [Frontend and templates](docs/05_frontend_and_templates/README.md)
7. [Application architecture](docs/06_application_architecture/README.md)
8. [Auth and security](docs/07_auth_and_security/README.md)
9. [Testing and quality](docs/08_testing_and_quality/README.md)
10. [Async and realtime](docs/09_async_and_realtime/README.md)
11. [Linux and DevOps](docs/10_linux_and_devops/README.md)
12. [Deployment](docs/11_deployment/README.md)
13. [Final project](docs/12_final_project/README.md)

## Demo data (`seed_demo_data`)

This command fills the database with realistic examples for a quick start and for demonstrations.

### Commands

```bash
# Regular run (idempotent — does not duplicate data that already exists)
python manage.py seed_demo_data

# Delete all demo data and create it again
python manage.py seed_demo_data --reset

# Allow running with DEBUG=False (production-guard bypass)
python manage.py seed_demo_data --force

# Via Docker
docker compose run --rm web python manage.py seed_demo_data
docker compose run --rm web python manage.py seed_demo_data --reset
```

### Automatic run in Docker

`SEED_DEMO_DATA=1` in `docker-compose.yml` → the seeder runs automatically when the container starts, via `entrypoint.sh` with the `--force` flag (which bypasses the production guard when `DEBUG=False`).

### Demo users

Password for all of them: **`demo1234`**

The demo data tells the book's story: Dmytro learns Django and writes the application for himself, his mother and his friend. The demo content itself is in Ukrainian (it is the real data created by the seeder), so the values below are kept as-is, with English glosses in parentheses.

| Login | Name | Email | Who it is |
|-------|------|-------|--------|
| `demo_dmytro` | Дмитро (Dmytro) | dmytro@demo.example.com | learns Django, writes the application; owner of both groups |
| `demo_olena` | Олена (мама) (Olena, mum) | olena@demo.example.com | Dmytro's mother, lives in another city |
| `demo_taras` | Тарас (Taras) | taras@demo.example.com | Dmytro's friend, a mobile developer |

### Demo groups

| Group name | Members |
|-------------|----------|
| `demo_сім'я` (Сім'я, Family) | demo_dmytro, demo_olena |
| `demo_команда` (Команда, Team) | demo_dmytro, demo_taras |

### What gets created

| Object | Count | Details |
|--------|-----------|--------|
| Users | 3 | dmytro, olena, taras |
| Groups | 2 | Сім'я (Family), Команда (Team) |
| Tags | 14 | each user has their own: Dmytro 6, Olena 4, Taras 4 |
| Notebooks | 7 | Dmytro 3 (Вчу Django/Learning Django, Сім'я/Family, Особисте/Personal), Olena 2, Taras 2 |
| Notes | 22 | Dmytro 10, Olena 6, Taras 6; with tags, priorities and pinned notes; 7 group notes |
| Reminders | 10 | past (already sent) and future ones, including «Прийом у лікаря о 10:00» (doctor's appointment at 10:00) |
| Todo lists | 5 | with items and sharing between users («Справи для мами»/Things to do for mum, «API для Тараса»/API for Taras) |
| Shopping lists | 4 | with prices and quantities; «Продукти на тиждень» (Groceries for the week) and «Ліки для мами» (Medicine for mum) belong to the «Сім'я» group |
| Chat messages | 30 | 20 in «Команда» (Taras asks for JSON) and 10 in «Сім'я» («Я вже купила молоко!», "I've already bought the milk!") |

### Tags

Dmytro: `django` · `сім'я` · `ідеї` · `важливо` · `перечитати` · `особисте`
Olena: `рецепти` · `здоров'я` · `сім'я` · `важливо`
Taras: `ідеї` · `mobile` · `api` · `важливо`

(django · family · ideas · important · re-read · personal · recipes · health · mobile · api)

### Notes

Dmytro:

- Чому я пишу свій застосунок нотаток — Why I'm writing my own notes app *(django, важливо — pinned)*
- Django: шлях запиту — Django: the path of a request *(django)*
- ORM: Note, Notebook, Tag *(django, перечитати — pinned)*
- Групи: спільне з мамою й Тарасом — Groups: shared with mum and Taras *(django, ідеї)*
- Channels: чат групи — Channels: the group chat *(django)*
- Рецепт маминого борщу — Mum's borscht recipe *(сім'я — pinned, in the «Сім'я» group)*
- Документи для мами — Documents for mum *(сім'я, важливо — in the «Сім'я» group)*
- Подарунки на день народження — Birthday gifts *(сім'я, ідеї — personal)*
- Тарас просить JSON — Taras asks for JSON *(ідеї, django — pinned, in the «Команда» group)*
- Плани на вихідні — Weekend plans *(особисте)*

Olena: Прийом у лікаря — Doctor's appointment *(priority 4, pinned, in the «Сім'я» group)*, Ліки — Medicine, Сирники для Дмитра — Syrnyky for Dmytro *(in the «Сім'я» group)*, Дні народження — Birthdays, Комунальні платежі — Utility bills, Варення на зиму — Jam for the winter.

Taras: Мобільний клієнт для нотаток Дмитра — A mobile client for Dmytro's notes *(pinned, in the «Команда» group)*, Офлайн-режим — Offline mode, Чекліст перед релізом — Pre-release checklist, Питання до API Дмитра — Questions about Dmytro's API *(in the «Команда» group)*, Голосові нотатки для Олени — Voice notes for Olena, Стендап із замовником — Stand-up with the client.

### Idempotency

Running `seed_demo_data` again (without `--reset`) **does not duplicate** data — it uses `update_or_create` keyed by username / title. It is safe to run multiple times.

To fully reset the demo data (only `demo_*` objects, without touching real users' data):

```bash
python manage.py seed_demo_data --reset
```

## ngrok — public access from outside

[ngrok](https://ngrok.com) creates a secure tunnel from a public URL to your local port 80 (nginx).
It is handy for showing the project without deploying it, or for testing webhooks.

Your static domain: **`https://fawn-natural-mayfly.ngrok-free.app`**

### Option 1: via Docker Compose (recommended)

Add to `.env`:

```env
NGROK_AUTHTOKEN=your_ngrok_authtoken_here
NGROK_DOMAIN=fawn-natural-mayfly.ngrok-free.app
```

> **Important:** if ngrok is already running locally (`ngrok http 80`), stop it before `docker compose up`. A single static domain cannot be active twice (error `ERR_NGROK_334`).

Start it:

```bash
docker compose up -d
```

The ngrok service starts automatically and opens a tunnel to nginx:80.
ngrok web interface: **http://localhost:4040**

**Network architecture:** all services live in a single explicit Docker network, `app-net`. ngrok starts only after nginx passes its health check (`GET /accounts/login/ → 200`), which eliminates the `ERR_NGROK_8012` error (it could not resolve the hostname `nginx`).

### Option 2: locally (without Docker)

First start the stack (`docker compose up -d`), then in a separate terminal:

#### Linux

```bash
# Installation
curl -sSL https://ngrok-agent.s3.amazonaws.com/ngrok.asc \
  | sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null \
  && echo "deb https://ngrok-agent.s3.amazonaws.com bookworm main" \
  | sudo tee /etc/apt/sources.list.d/ngrok.list \
  && sudo apt update && sudo apt install ngrok

# Authentication
ngrok config add-authtoken YOUR_AUTHTOKEN

# Start
ngrok http --url=fawn-natural-mayfly.ngrok-free.app 80
```

#### macOS

```bash
# Installation
brew install ngrok

# Authentication
ngrok config add-authtoken YOUR_AUTHTOKEN

# Start
ngrok http --url=fawn-natural-mayfly.ngrok-free.app 80
```

#### Windows

```powershell
# Installation via winget
winget install ngrok

# Authentication
ngrok config add-authtoken YOUR_AUTHTOKEN

# Start
ngrok http --url=fawn-natural-mayfly.ngrok-free.app 80
```

> You can find the token in [ngrok Dashboard → Your Authtoken](https://dashboard.ngrok.com/get-started/your-authtoken). Keep it as safe as a password and never commit it to git.

## Tests

```bash
docker compose run --rm web python manage.py check
docker compose run --rm web python manage.py test
```

The async HTTP demo modules are not present in the current working tree and are not described as an active feature. The real async component of the project is the WebSocket chat via ASGI, Channels, and `GroupChatConsumer`.

## Docker stack

The full stack runs via `docker compose up --build`:

| Service | Role |
|--------|------|
| `db` (PostgreSQL 16) | database |
| `redis` (Redis 7) | channel layer for WebSocket and Celery broker |
| `web` (Uvicorn/ASGI) | Django application on port 8001 |
| `nginx` (1.27) | reverse proxy on port 80, serves staticfiles |
| `celery-worker` | Celery worker for background tasks (`notes_app/tasks.py`) |
| `celery-beat` | Celery beat, the periodic task scheduler |
| `ngrok` | public tunnel → nginx:80 (profile `tunnel`) |
| `selenium` | Chrome for E2E tests (profile `test`) |
| `selenium-tests` | one-off run of the Selenium E2E tests (profile `test`) |

All services are connected to the shared bridge network `app-net`. The dependency chain with health checks: `db` → `redis` → `web` → `nginx` → `ngrok`.

## Future development

- Move `SECRET_KEY` and `ALLOWED_HOSTS` into environment variables.
- Add production-ready logging and monitoring.
- If the async HTTP demo needs to come back, restore `async_views.py`, `async_selectors.py`, and `async_services.py` together with their routes.
