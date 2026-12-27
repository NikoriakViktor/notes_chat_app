---
title: "Django Celery Docker Compose setup: celery.py, tasks and beat"
description: "Create celery.py next to settings.py, set the Redis address in CELERY_BROKER_URL, write a function with @shared_task and add a schedule."
---

# Django Celery Docker Compose setup: celery.py, tasks and beat

**In short.** Create `celery.py` next to `settings.py`, set the Redis address in `CELERY_BROKER_URL`, write a function with `@shared_task` and add a schedule. In Docker Compose run the worker and beat separately, and only one beat.

What you already have: the Celery picture: the worker, Beat and Redis as the broker. What this page adds: **the implementation** — `celery.py`, the task, the settings and two new services in `docker-compose.yml`.

## What to install

Before you start, make sure these packages are in `requirements.txt`:

```
celery==5.3.6
redis==5.0.1
python-dateutil==2.9.0
```

`python-dateutil` is needed for `relativedelta`: precise date arithmetic (months, years). The standard `timedelta` cannot count months correctly.

---

## Step 1: `celery.py`: initializing the Celery app

First you need to create the Celery app. It is a Python object that knows about the project's settings and tasks.

```python
# notes_project/celery.py
import os
from celery import Celery

# Tell Django where to find settings.py
# This is needed BEFORE Celery tries to import Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'notes_project.settings')

# Create the Celery app named after our Django project
app = Celery('notes_project')

# Load the configuration from Django's settings.py
# namespace='CELERY' means: read only variables that start with CELERY_
# For example: CELERY_BROKER_URL, CELERY_RESULT_BACKEND, CELERY_BEAT_SCHEDULE
app.config_from_object('django.conf:settings', namespace='CELERY')

# Automatically finds tasks.py in every INSTALLED_APP
# Without this you would have to import every tasks.py by hand
app.autodiscover_tasks()
```

**Why `namespace='CELERY'`?**

Celery looks in `settings.py` only for variables that start with `CELERY_`:

```python
# settings.py
CELERY_BROKER_URL = '...'         # ✅ will be found
CELERY_BEAT_SCHEDULE = {...}      # ✅ will be found
BROKER_URL = '...'                # ❌ old style, ignored
```

### Connecting to Django through `__init__.py`

```python
# notes_project/__init__.py
from .celery import app as celery_app

__all__ = ('celery_app',)
```

**Why is this needed?**

When Django starts, it executes `notes_project/__init__.py`. This line guarantees that `celery_app` is loaded **before** any code starts using `@shared_task`.

Without it, this situation could occur:

```
Worker starts → imports notes_app.tasks → @shared_task does not know which app to bind to → error
```

With this line:

```
Worker starts → notes_project/__init__.py → celery_app already exists → @shared_task binds to it ✓
```

---

## Step 2: `tasks.py`: the background task

```python
# notes_app/tasks.py
import logging

from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def send_reminder_notifications(batch_size=100):
    # Import inside the function prevents circular imports.
    # tasks.py is imported before Django is fully initialized,
    # so importing models at module level can raise AppRegistryNotReady.
    from .models import Reminder

    now = timezone.now()

    # 1. Atomically "claim" a batch of reminders.
    with transaction.atomic():
        batch = list(
            Reminder.objects
            # FOR UPDATE SKIP LOCKED: lock the rows; a parallel run of the task
            # SKIPS the locked rows instead of waiting or taking them a second time.
            # of=('self',): lock only the Reminder rows, not note and auth_user from the JOIN.
            .select_for_update(skip_locked=True, of=('self',))
            # select_related('note__user') solves N+1:
            # 1 SQL query with a JOIN: SELECT reminder.*, note.*, auth_user.*
            .select_related('note__user')
            .filter(remind_at__lte=now, is_sent=False)
            .order_by('remind_at')[:batch_size]
        )
        if not batch:
            return 0
        # Mark is_sent=True BEFORE sending the emails, still under the lock:
        # no later run will see these reminders.
        Reminder.objects.filter(pk__in=[r.pk for r in batch]).update(is_sent=True)
        for reminder in batch:
            _schedule_next(reminder, now)
    # ← COMMIT: the locks are released, the marks and the next repeats are saved.

    # 2. Send the emails outside the transaction.
    #    SMTP can take seconds to answer; we do not hold database locks all that time.
    sent = 0
    for reminder in batch:
        user = reminder.note.user
        # (a User can be created without an email by the default UserCreationForm)
        if not user.email:
            # There is nowhere to send the email: the reminder stays is_sent=True,
            # otherwise every Beat run would take it again. But not silently: log it.
            logger.warning(
                'Нагадування %s не надіслано: у користувача %s немає email',
                reminder.pk, user.pk,
            )
            continue
        try:
            send_mail(
                subject=f'Нагадування: {reminder.note.title}',
                message=reminder.message or f'Час нагадування для «{reminder.note.title}».',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                # fail_silently=False: we must SEE an SMTP error to reset is_sent.
                fail_silently=False,
            )
            sent += 1
        except Exception:
            # One SMTP failure does not stop the processing of the other reminders:
            # log it and reset is_sent=False → the next run will try again.
            logger.exception('Не вдалося надіслати нагадування %s', reminder.pk)
            Reminder.objects.filter(pk=reminder.pk).update(is_sent=False)
    return sent   # Celery stores the number of emails as the task result


def _schedule_next(reminder, now=None):
    """Creates the next reminder for repeating notes."""
    if reminder.repeat_pattern == 'none':
        return  # one-off: nothing to do

    from .models import Reminder
    from dateutil.relativedelta import relativedelta

    # relativedelta instead of timedelta for months:
    # timedelta(days=30) for January 31 gives March 1 in 2024 (March 2 in a non-leap year), skipping February!
    # relativedelta(months=1) for January 31 gives February 28/29 (correct)
    delta_map = {
        'daily':   relativedelta(days=1),
        'weekly':  relativedelta(weeks=1),
        'monthly': relativedelta(months=1),
    }
    delta = delta_map.get(reminder.repeat_pattern)
    if not delta:
        return

    # The next repeat is never in the past: if the worker was down for a long time,
    # take the nearest FUTURE moment instead of creating the missed repeats in a batch.
    now = now or timezone.now()
    next_at = reminder.remind_at + delta
    while next_at <= now:
        next_at += delta

    # get_or_create is an idempotent step: a repeated run (for example, after
    # a failed email) finds the already created reminder and makes no duplicate.
    Reminder.objects.get_or_create(
        note=reminder.note,
        remind_at=next_at,
        repeat_pattern=reminder.repeat_pattern,
        defaults={'message': reminder.message, 'is_sent': False},
    )
```

### Why the task must be idempotent

An **idempotent** task gives the same result no matter how many times it runs with the same data. For `send_reminder_notifications` this means one email per reminder and one "next" reminder per repeat, even if the task ran twice.

It runs twice more often than it seems:

| Situation | What happens |
|---|---|
| A run takes longer than 60 seconds | Beat queues the next task while the previous one is still sending emails. Two workers run at the same time |
| Redelivery by the broker | with `acks_late=True` Celery acknowledges a task **after** it runs, so after a worker crash it is executed again ("at least once"). `notes_project/settings.py` does not enable `acks_late`, but an idempotent task is ready for it too |
| Two Beats (a deployment mistake) | Two identical tasks every minute (see [Why Worker and Beat are separate services](#why-worker-and-beat-are-separate-services)) |
| A manual `send_reminder_notifications.delay()` during a Beat run | The same overlap |

So the task follows the **"claim, then act"** scheme:

| Step | Code | What it guarantees |
|---|---|---|
| Claim | `select_for_update(skip_locked=True, of=('self',))` inside `transaction.atomic()` | a parallel run does not take the same rows |
| Mark before acting | `.update(is_sent=True)` still inside the transaction, one `UPDATE` for the whole batch | after the commit the row no longer matches `is_sent=False` |
| Next repeat | `_schedule_next()` with `get_or_create` in the same transaction | a repeated call does not create a duplicate |
| Side effects after the commit | `send_mail()` outside `atomic()` | SMTP does not hold locks in the database |
| Rolling back the mark | `except` → `update(is_sent=False)` + `logger.exception` | the email is not lost: the next run retries |
| No "burst" after downtime | `while next_at <= now: next_at += delta` | the next repeat is always in the future |
| A user without an email | `logger.warning(...)`, `is_sent` stays `True` | the reminder does not loop every minute, and the skip is visible in the worker log |
| Result | `return sent` | the Celery log shows how many emails went out |

**How retries really work.** `send_reminder_notifications` has no `autoretry_for` or `self.retry()`: the task does not fail on an SMTP error, it sets `is_sent=False` itself. The retry is the next Beat run (`CELERY_BEAT_SCHEDULE`, every 60 s), and there is no attempt limit: while SMTP is down, the reminder is tried every minute. `autoretry_for=(Exception,)`, `retry_backoff=True` and `max_retries=3` belong to another task, `send_email_message`.

Step by step: two overlapping runs. For clarity `batch_size=2` (100 by default). At 10:00 three reminders are overdue: R11 (`none`, alice), R12 (`daily`, bob), R13 (`none`, carol).

```mermaid
flowchart TD
    subgraph S1["10:00:00 · worker 1: claim"]
        direction LR
        A1["BEGIN<br>FOR UPDATE SKIP LOCKED LIMIT 2"] --> A2["R11 (none, alice)<br>R12 (daily, bob)"] --> A3["R11, R12<br>locked"]
    end
    subgraph S2["10:00:00 · worker 2: duplicate task"]
        direction LR
        B1["the same query<br>is_sent=False"] --> B2{"R11, R12<br>locked?"} --> B3["yes: skips them<br>takes only R13"]
    end
    subgraph S3["worker 1: mark before sending"]
        direction LR
        C1["UPDATE is_sent=TRUE<br>R11, R12"] --> C2["_schedule_next(R12)<br>R14 for tomorrow 10:00"] --> C3["COMMIT<br>locks released"]
    end
    subgraph S4["worker 1: emails after the commit"]
        direction LR
        D1["send_mail(R11)<br>success"] --> D2["send_mail(R12)<br>OSError: SMTP down"] --> D3["R12: is_sent=False<br>logger.exception"]
    end
    subgraph S5["10:01:00 · next Beat run"]
        direction LR
        E1["claims R12<br>again"] --> E2["_schedule_next(R12)<br>get_or_create: R14 exists"] --> E3["send_mail(R12)<br>success, no duplicate"]
    end
    S1 --> S2 --> S3 --> S4 --> S5

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
    class A1,B1,C2,E2 step
    class A2,C1,E1 warning
    class A3,B3,C3,D1,E3 success
    class B2 decision
    class D2 error
    class D3 warning
```

!!! warning "Limitations"
    * If the worker crashes **after** the commit but **before** `send_mail()`, the email is not sent: "at most one email" was chosen over "at least one".
    * The number of retries is not limited: for a permanently broken address, production adds an attempt counter or a separate status.
    * `select_for_update(skip_locked=True)` is supported by PostgreSQL, MySQL 8+ and Oracle; SQLite has no row locking.

In the book: [Transactions and concurrency](../../03_database_and_orm/transactions_concurrency_full.md), [Django Tasks](../../06_application_architecture/django_tasks_full.md).

**Documentation:** [Celery: Tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html) · [Django: `select_for_update()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update) · [Django: `transaction.atomic()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#django.db.transaction.atomic) · [Django: `get_or_create()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#get-or-create) · [Django: Logging](https://docs.djangoproject.com/en/5.2/topics/logging/)

### Why `@shared_task` and not `@app.task`

```python
# ❌ DON'T DO THIS: hard coupling to a specific app
from notes_project.celery import app

@app.task
def send_reminder_notifications():
    ...
```

```python
# ✅ CORRECT: the task binds to the active app at run time
from celery import shared_task

@shared_task
def send_reminder_notifications():
    ...
```

The difference matters:

- `@app.task` requires importing a specific Celery app → circular imports
- `@shared_task` binds to whichever Celery app is active → portable between projects, no circular imports

### `relativedelta` vs `timedelta` for months

```python
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

d = datetime(2024, 1, 31)

# timedelta counts in days and knows nothing about months
d + timedelta(days=30)        # → 2024-03-01 (February skipped entirely!)
d + timedelta(days=28)        # → 2024-02-28 (but for October this is wrong)

# relativedelta knows about months and their length
d + relativedelta(months=1)   # → 2024-02-29 (2024 is a leap year, correct!)
datetime(2024, 3, 31) + relativedelta(months=1)  # → 2024-04-30 (correct, April has 30 days)
```

---

## Step 3: `settings.py`: Celery configuration

```python
# notes_project/settings.py (end of the file)

# REDIS_URL is set through env: redis://redis:6379/0
# (the URL for Channels, DB 0)
# Replace /0 with /1: Celery uses DB 1 so it doesn't conflict with Channels
_CELERY_REDIS = _REDIS_URL.replace("/0", "/1") if _REDIS_URL else "redis://localhost:6379/1"

# Broker: where the Worker goes for tasks
CELERY_BROKER_URL = _CELERY_REDIS

# Result Backend: where execution results are stored
CELERY_RESULT_BACKEND = _CELERY_REDIS

# Timezone: Beat uses it to compute the schedule
CELERY_TIMEZONE = TIME_ZONE   # from Django settings: 'Europe/Kyiv'

# Serialization: JSON is safer than Pickle (no arbitrary code execution)
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]

# The schedule for Beat
CELERY_BEAT_SCHEDULE = {
    # An arbitrary name, shown in the Beat logs
    "send-reminders-every-minute": {
        # The full dotted path to the task: Beat finds it through autodiscover
        "task": "notes_app.tasks.send_reminder_notifications",
        # schedule=60.0 means every 60 seconds
        # You can also use: crontab(minute='*/5') for every 5 minutes
        "schedule": 60.0,
    },
}
```

### Configuring the email backend for dev

In development there is no real SMTP server. Use the console backend: it prints email right in the terminal:

```python
# settings.py
if DEBUG:
    # Prints email to the terminal instead of actually sending it
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    # Production: real SMTP (Gmail, SendGrid, etc.)
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')

DEFAULT_FROM_EMAIL = 'noreply@notes.example.com'
```

When an email is sent with the console backend, you will see this in the `celery-worker` logs:

```
Content-Type: text/plain; charset="utf-8"
MIME-Version: 1.0
Content-Transfer-Encoding: 7bit
Subject: =?utf-8?b?0J3QsNCz0LDQtNGD0LLQsNC90L3Rjzog...?=
From: noreply@notes.example.com
To: alice@example.com
Date: Mon, 16 Jun 2026 10:00:00 -0000
Message-ID: <...>

Час нагадування для «Зустріч о 14:00».
```

### `schedule=60.0` vs `crontab`

Two ways to define a schedule:

```python
# Option 1: every N seconds (float or int)
"schedule": 60.0        # every 60 seconds
"schedule": 3600        # every hour

# Option 2: crontab, like Linux cron
from celery.schedules import crontab

"schedule": crontab(minute='*/1')          # every minute
"schedule": crontab(hour=9, minute=0)      # every day at 09:00
"schedule": crontab(day_of_week='monday')  # every Monday
```

For reminders `60.0` is simpler and sufficient. Every minute we check whether there are overdue reminders.

---

## Step 4: Docker Compose: two new services

```yaml
# docker-compose.yml (add to the services: section)
  celery-worker:
    build: .
    # -A notes_project  → read celery.py from notes_project/
    # worker            → worker mode (not beat!)
    # -l info           → logging level
    # --concurrency=2   → 2 parallel task execution processes
    command: celery -A notes_project worker -l info --concurrency=2
    volumes:
      - .:/app
    environment:
      DATABASE_URL: postgres://notes_user:notes_pass@db:5432/notes_db
      REDIS_URL: redis://redis:6379/0
      DJANGO_SETTINGS_MODULE: notes_project.settings
    depends_on:
      db:
        condition: service_healthy   # waits until PostgreSQL is ready
      redis:
        condition: service_healthy   # waits until Redis is ready
    networks:
      - app-net

  celery-beat:
    build: .
    # beat is the scheduler mode
    # Beat only puts tasks in the queue, it does NOT run them
    command: celery -A notes_project beat -l info
    volumes:
      - .:/app
    environment:
      DATABASE_URL: postgres://notes_user:notes_pass@db:5432/notes_db
      REDIS_URL: redis://redis:6379/0
      DJANGO_SETTINGS_MODULE: notes_project.settings
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - app-net
```

### Why Worker and Beat are separate services

```
╔══════════════════╗       ╔══════════════════╗
║   celery-beat    ║       ║  celery-worker   ║
║                  ║       ║                  ║
║  Every minute:   ║──────►║  Runs the task   ║
║  "a new task"    ║       ║  send_reminder.. ║
║                  ║       ║                  ║
║  Instances: 1    ║       ║  Instances: 1+   ║
╚══════════════════╝       ╚══════════════════╝
         │                          │
         └──────── Redis ───────────┘
                  (broker)
```

**Why Beat = 1 instance?**

If you run two Beats:

```
Beat 1 at 10:00:00: "queueing the send_reminder_notifications task"
Beat 2 at 10:00:00: "queueing the send_reminder_notifications task"
→ The Worker runs the task TWICE
```

An idempotent task will not send a second email (`skip_locked=True`, `is_sent=True`), but the double work remains. Idempotency is insurance against overlaps you cannot avoid (a long run, redelivery), not a licence to run two Beats.

The Worker can be scaled horizontally (`--concurrency=4`, or several `celery-worker` services). Beat is always one.

### Checking after startup

```bash
docker compose up -d

# Check the Worker logs; you should see:
docker compose logs celery-worker
# [2026-06-16 10:00:00,000: INFO/MainProcess] celery@abc123 ready.
# [2026-06-16 10:00:00,001: INFO/MainProcess] [tasks]
# [2026-06-16 10:00:00,001: INFO/MainProcess]   . notes_app.tasks.send_reminder_notifications

# Check the Beat logs; you should see:
docker compose logs celery-beat
# [2026-06-16 10:00:00,000: INFO/MainProcess] beat: Starting...
# [2026-06-16 10:00:00,000: INFO/MainProcess] Scheduler: Sending due task send-reminders-every-minute (notes_app.tasks.send_reminder_notifications)
```

If the Worker logs do **not** contain `notes_app.tasks.send_reminder_notifications` in the `[tasks]` list, `autodiscover_tasks()` did not find the task. Check that `notes_app` is in `INSTALLED_APPS`.

---

## Step 5: The URL for the JSON endpoint

For the browser to get reminders, it needs a URL:

```python
# notes_project/urls.py or notes_app/urls.py
from notes_app import views

urlpatterns = [
    # ... other URLs ...
    path('reminders/check/', views.reminders_check, name='reminders_check'),
]
```

---

## How to queue a task manually (without Beat)

In production Beat queues tasks automatically. But for testing you can queue a task manually:

```python
# Django shell or other code
from notes_app.tasks import send_reminder_notifications

# Option 1: delay() is syntactic sugar for apply_async()
send_reminder_notifications.delay()

# Option 2: apply_async() has more options
send_reminder_notifications.apply_async()
# or with a 30-second delay:
send_reminder_notifications.apply_async(countdown=30)

# Option 3: call it directly like a regular function (WITHOUT the queue, for tests)
send_reminder_notifications()
```

In tests we use option 3: we call the function directly, without the Worker and Redis. This lets us test the logic without Celery running.

---

## Common errors and their causes

| Mistake | Consequence | The right way |
|---|---|---|
| `send_mail()` before marking `is_sent=True`, with no locks | two runs send two emails | claim the rows with `select_for_update(skip_locked=True)` and mark them in `atomic()`, emails after the commit |
| `Reminder.objects.create()` for the next repeat | duplicate repeats on a repeated run | `get_or_create(note, remind_at, repeat_pattern)` |
| `remind_at + delta` without a check | after downtime, a series of "past" reminders | `while next_at <= now: next_at += delta` |
| `fail_silently=True` and `is_sent=True` whatever the result | the email is silently lost | `fail_silently=False`, in `except` set `is_sent=False` back and `logger.exception` |
| `send_mail()` inside `transaction.atomic()` | locks are held while SMTP answers | side effects after the commit |
| `if not user.email: continue` with no log | the reminder silently becomes "sent" | `logger.warning(...)` before `continue` |

### `ModuleNotFoundError: No module named 'celery'`

```
Solution: add celery to requirements.txt and rebuild: docker compose up --build
```

### The Worker does not find the task: `[tasks]` is empty

```
Cause: notes_app is not in INSTALLED_APPS, or tasks.py contains a syntax error

Check:
  docker compose logs celery-worker | grep "tasks"
  docker compose run --rm web python -c "from notes_app.tasks import send_reminder_notifications; print('OK')"
```

### Beat does not queue tasks

```
Cause: REDIS_URL points to the wrong place, or Beat is not connected to Redis

Check:
  docker compose logs celery-beat | grep "ERROR"
  docker compose exec redis redis-cli ping  # should answer PONG
```

### Email does not arrive in dev

```
Cause: EMAIL_BACKEND is not set to console.EmailBackend

Check settings.py and the celery-worker logs:
  docker compose logs celery-worker | grep "Subject"
```

---

## In the book

- [Part VI. Application architecture](../../06_application_architecture/README.md): `@shared_task` design patterns, idempotency, retry logic
- [Part III. Models, Database and the ORM](../../03_database_and_orm/README.md): `update_fields`, `select_related`, the N+1 problem

---

## Official documentation

- [Celery: @shared_task](https://docs.celeryq.dev/en/stable/reference/celery.app.shared_tasks.html)
- [Celery: Calling Tasks (.delay vs .apply_async)](https://docs.celeryq.dev/en/stable/userguide/calling.html)
- [Celery: Beat Schedule](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html#entries)
- [Celery: Tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html): idempotency, redelivery
- [Django: `select_for_update()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update)
- [Django: send_mail](https://docs.djangoproject.com/en/5.2/topics/email/#send-mail)
- [Django: EMAIL_BACKEND](https://docs.djangoproject.com/en/5.2/topics/email/#email-backends)
- [python-dateutil: relativedelta](https://dateutil.readthedocs.io/en/stable/relativedelta.html)
- [Docker Compose: depends_on](https://docs.docker.com/compose/compose-file/05-services/#depends_on)

---

**Next →** [Browser Notifications](browser_notifications.md) — the email goes out; but his mother looks at the open tab more often than at her mail.
