---
title: "Django seed data: a management command to seed the database"
description: "To keep the application from being empty after the start, write a manage.py command that creates users and records."
---

# Django seed data: a management command to seed the database

**In short.** To keep the application from being empty after the start, write a `manage.py` command that creates users and records. Here it is `python manage.py seed_demo_data`: it adds three users, notes, a group and chat messages.

What you already have: the stack and the tests in Docker. What this page adds: **demo data** — the `seed_demo_data` command with users for Dmytro, Olena and Taras.

> **`seed_demo_data`** is a Django management command that fills the database with demo data for development.
> It lets you see the application right away with realistic notes, groups and chat.

---

## Why seed data

**Problem:** on the first `docker compose up` the database is empty. You see an empty application — no notes, no groups, the chat is silent. It is hard to show what a real application looks like and hard to check the group features.

**Solution:** the seed command creates realistic demo data:

- 3 users with passwords — you can log in right away
- Groups with members — you can test group notes and chat in different tabs
- Different kinds of notes (personal, group, pinned, with reminders) — all the functionality is visible
- Messages in group chats — the chat doesn't look empty

---

## What `seed_demo_data` creates

### Users

The demo data tells the book's story: Dmytro writes the application for himself, his mother Olena and his friend Taras.

| Login | Password | Who it is |
|-------|--------|------|
| `demo_dmytro` | `demo1234` | Dmytro, learning Django and writing the application. Member and owner of the «Сім'я» (Family) and «Команда» (Team) groups |
| `demo_olena` | `demo1234` | Olena, Dmytro's mother, lives in another city. Member of «Сім'я» |
| `demo_taras` | `demo1234` | Taras, Dmytro's friend, a mobile developer. Member of «Команда» |

Each user has their own `UserProfile` (time zone `Europe/Kyiv`).

### Groups and members

| Group | Members |
|-------|---------|
| `demo_сім'я` ("Сім'я", "Family") | dmytro, olena |
| `demo_команда` ("Команда", "Team") | dmytro, taras |

In the DB the group name carries the `demo_` prefix (that prefix is what `--reset` uses). The first member is the group owner (`GroupOwnership`), so Dmytro manages both groups. Dmytro sees the group notes and chat of both groups; Olena only those of «Сім'я», Taras only those of «Команда». Olena and Taras see nothing shared by each other.

### Each user's notes

Each user has their own set of notes:

| Type | Dmytro | Olena | Taras |
|-----|--------|-------|-------|
| Total | 10 (priorities 1–3) | 6 (priorities 1–4) | 6 (priorities 1–3) |
| Pinned (`is_pinned=True`) | 4 | 2 | 1 |
| Reminders (`Reminder`) | 4 | 4 | 2 |
| Group | 3 (2 in «Сім'я», 1 in «Команда») | 2 (in «Сім'я») | 2 (in «Команда») |

Examples: Dmytro has «Чому я пишу свій застосунок нотаток» (Why I'm writing my own notes app), «ORM: Note, Notebook, Tag», «Рецепт маминого борщу» (Mum's borscht recipe, in «Сім'я»), «Тарас просить JSON» (Taras asks for JSON, in «Команда»); Olena has «Прийом у лікаря» (Doctor's appointment, priority 4, in «Сім'я»), «Сирники для Дмитра» (Syrnyky for Dmytro); Taras has «Мобільний клієнт для нотаток Дмитра» (A mobile client for Dmytro's notes), «Питання до API Дмитра» (Questions about Dmytro's API).

Reminders are set to a specific hour, Kyiv time. Two of them are already in the past («Здати аналізи натщесерце», get blood tests on an empty stomach, for Olena; «Подзвонити мамі перед поїздкою», call mum before the trip, for Dmytro) and are created with `is_sent=True`, so Celery does not send them. The rest are in the future, including «Прийом у лікаря о 10:00 — взяти паспорт і направлення» (doctor's appointment at 10:00, take the passport and the referral) and the daily «Випити таблетку від тиску» (take the blood pressure pill).

### Other data

- **Notebooks:** Dmytro: «Вчу Django» (default), «Сім'я», «Особисте»; Olena: «Домашнє» (default), «Здоров'я»; Taras: «Ідеї застосунків» (default), «Робота»
- **Tags:** each user has their own, with colors: Dmytro `django`, `сім'я`, `ідеї`, `важливо`, `перечитати`, `особисте`; Olena `рецепти`, `здоров'я`, `сім'я`, `важливо`; Taras `ідеї`, `mobile`, `api`, `важливо`
- **TodoList:** 5 lists, the first two TodoItems in each are done. Dmytro shared «Справи для мами» (Things to do for mum) with Olena (`shared_with`) and «API для Тараса» with Taras; Taras shared «Мобільний клієнт нотаток» with Dmytro
- **ShoppingList:** 4 lists, the first item in each is purchased. Olena's «Продукти на тиждень» (Groceries for the week, the milk is already bought) and Dmytro's «Ліки для мами» (Medicine for mum) belong to «Сім'я»; Taras's «Субота: кодимо разом» (Saturday: coding together) belongs to «Команда»; Dmytro's «Для дому» (For the home) is personal
- **ChatMessages:** 20 messages in «Команда» (Taras asks for JSON for his app) and 10 in «Сім'я» («Я вже купила молоко!», "I've already bought the milk!")

---

## `SEED_DEMO_DATA=1` at startup

When `SEED_DEMO_DATA=1` is set in `.env`, seeding runs automatically on every `docker compose up` via `entrypoint.sh`:

```sh
# entrypoint.sh
if [ "${SEED_DEMO_DATA:-0}" = "1" ]; then
    seed_args="--force"
    if [ "${SEED_DEMO_RESET:-0}" = "1" ]; then
        seed_args="--force --reset"
    fi
    log "Seeding demo data with args: ${seed_args}"
    python manage.py seed_demo_data ${seed_args}
fi
```

```yaml
# docker-compose.yml
web:
  environment:
    SEED_DEMO_DATA: ${SEED_DEMO_DATA:-1}
    # ↑ If .env does not contain SEED_DEMO_DATA — default 1 (seeding enabled)
    SEED_DEMO_RESET: ${SEED_DEMO_RESET:-0}
```

```bash
# .env:
SEED_DEMO_DATA=1   # enables auto-seeding on every docker compose up
```

---

## Commands

```bash
# First run (SEED_DEMO_DATA=1 in .env → automatic on docker compose up):
docker compose up

# Manually — first time (empty DB):
docker compose exec web python manage.py seed_demo_data

# Manually — reset and refill (DB already exists):
docker compose exec web python manage.py seed_demo_data --reset
# --reset: deletes all demo_* users and related data → seeds again

# Without the stack (separate container — only if the DB already has data from a previous up):
docker compose run --rm web python manage.py seed_demo_data
```

!!! note "`--force` in entrypoint.sh"
    `entrypoint.sh` runs `seed_demo_data --force` (or `--force --reset` when `SEED_DEMO_RESET=1`).
    `--force` lets the seed run even when `DEBUG=False`; it does not delete existing data.
    The command is idempotent (`update_or_create`), so running it again creates no duplicates.
    `--reset` first deletes the demo data, then seeds again.

---

## Check that the seed worked

```bash
# Quick check through the shell:
docker compose exec web python manage.py shell -c "
from django.contrib.auth.models import User
from notes_app.models import Note, ChatMessage
from django.contrib.auth.models import Group

print('Users:', User.objects.count())
print('Notes:', Note.objects.count())
print('Groups:', Group.objects.count())
print('ChatMessages:', ChatMessage.objects.count())
"

# Expected output:
# Users: 3
# Notes: 22
# Groups: 2
# ChatMessages: 30 (or more)
# (on a clean DB; the command also prints its own summary after seeding)
```

```bash
# Or directly in PostgreSQL:
docker compose exec db psql -U notes_user -d notes_db -c "
SELECT username FROM auth_user WHERE username LIKE 'demo_%';
"
#  demo_dmytro
#  demo_olena
#  demo_taras
```

---

## Testing group features with two accounts

The seed lets you test real scenarios:

### Scenario: group note

```
1. Browser 1: log in as demo_dmytro
2. Browser 2 (or Private window): log in as demo_olena
3. Dmytro: open the «Рецепт маминого борщу» note from the "Сім'я" group
4. Olena: open the same note (visible through group membership)
```

### Scenario: real-time group chat

```
1. Browser 1: demo_olena → Groups → "demo_сім'я" → Chat
2. Browser 2: demo_dmytro → Groups → "demo_сім'я" → Chat
3. Olena: type «Я вже купила молоко!» → Enter
4. Dmytro: the message appears instantly (WebSocket!)
```

### Scenario: data isolation

```
1. demo_taras: tries to open demo_dmytro's personal note «Подарунки на день народження»
2. → 404 (the note does not belong to Taras and is not attached to a shared group)
3. demo_olena: tries to open a note of demo_dmytro
4. → 404 if it is a personal note or a «Команда» note, 200 if it is from "Сім'я"
```

---

## `.env` configuration for dev

```bash
# .env (copy from .env.example)

POSTGRES_DB=notes_db
POSTGRES_USER=notes_user
POSTGRES_PASSWORD=notes_password_dev

SECRET_KEY=dev-secret-key-not-for-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

REDIS_URL=redis://redis:6379/0
DATABASE_URL=postgres://notes_user:notes_password_dev@db:5432/notes_db

# Seed demo data on every docker compose up:
SEED_DEMO_DATA=1

# ngrok (only needed for public access)
NGROK_AUTHTOKEN=          # get it at ngrok.com
NGROK_DOMAIN=             # your static domain (ngrok free tier: 1 static domain)
```

Copy the template:

```bash
cp .env.example .env
# Edit: add NGROK_AUTHTOKEN and NGROK_DOMAIN if needed
```

---

## Debugging: when the seed doesn't work

### `CommandError: Demo data disabled`

```
CommandError: Demo data seeding is disabled when DEBUG=False. Use --force to override.
```

**Cause:** `seed_demo_data` checks `DEBUG = True`. In production it is disabled by default so it doesn't overwrite real data.

**Solution:** `entrypoint.sh` already passes `--force`, so this error only happens when you run it manually without the flag.

```bash
# Correct for a manual run with DEBUG=False:
docker compose exec web python manage.py seed_demo_data --force
```

### `IntegrityError: duplicate key`

The current command is idempotent: it uses `update_or_create`, so running it again without `--reset` does **not** cause this error. It can only happen in your own seed commands that use `create()`, or when the data was changed by hand:

```
django.db.utils.IntegrityError: duplicate key value violates unique constraint
"auth_user_username_key"
DETAIL: Key (username)=(demo_dmytro) already exists.
```

**Solution:**
```bash
docker compose exec web python manage.py seed_demo_data --reset
# --reset deletes existing demo_ users before creating new ones
```

### DB is not initialized

```
django.db.utils.OperationalError: could not connect to server
```

**Cause:** you tried to run the seed before `docker compose up` or after `docker compose down -v`.

**Solution:**
```bash
docker compose up -d
# Wait until the web container becomes healthy
docker compose ps    # web: healthy?
docker compose exec web python manage.py seed_demo_data
```

---

## Demo accounts after seeding

After a successful seed you can open `http://localhost` and log in:

```
http://localhost/accounts/login/
  Username: demo_dmytro
  Password: demo1234
```

Dmytro sees:

- Personal notes with different priorities and tags
- Pinned notes at the top of the list
- Group notes from «Сім'я» and «Команда» (his own, his mother's and Taras's)
- Todo lists with several tasks
- Shopping lists with groceries
- Group chats of both groups with message history

---

## In the book

- [Part X. Linux and DevOps](../../10_linux_and_devops/README.md) — Docker, docker compose, volume management
- [Part XI. Deployment](../../11_deployment/README.md) — production deploy, environment variables, `.env` files

---

## Official documentation

- [Django: Management Commands](https://docs.djangoproject.com/en/5.2/howto/custom-management-commands/) — how to write your own management commands
- [Django: Fixtures vs management commands](https://docs.djangoproject.com/en/5.2/howto/initial-data/) — the difference between fixtures and custom seed commands

---

**Next →** [Development Workflow](development_workflow.md) — how to work with all of this every day.
