---
title: "Як підключити Celery до Django: celery.py, tasks.py, Docker"
description: "Створи celery.py поруч із settings.py, вкажи адресу Redis у CELERY_BROKER_URL, напиши функцію з @shared_task і додай розклад."
---

# Як підключити Celery до Django: celery.py, tasks.py, Docker

**Коротко.** Створи `celery.py` поруч із `settings.py`, вкажи адресу Redis у `CELERY_BROKER_URL`, напиши функцію з `@shared_task` і додай розклад. У Docker Compose запусти окремо worker і beat, причому beat – лише один.

Що вже є: схема Celery — worker, Beat і Redis як broker. Що додає ця сторінка: **реалізація** — `celery.py`, задача, налаштування і два нові сервіси в `docker-compose.yml`.

## Що встановити

Перед початком — переконайся що ці пакети є у `requirements.txt`:

```
celery==5.3.6
redis==5.0.1
python-dateutil==2.9.0
```

`python-dateutil` потрібен для `relativedelta` — точне обчислення дат (місяці, роки). Стандартний `timedelta` не вміє правильно рахувати місяці.

---

## Крок 1 — `celery.py`: ініціалізація Celery-додатку

Спочатку потрібно створити Celery-додаток. Це Python-об'єкт, який знає про налаштування і задачі проєкту.

```python
# notes_project/celery.py
import os
from celery import Celery

# Вказуємо Django де шукати settings.py
# Це потрібно ПЕРЕД тим як Celery спробує імпортувати Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'notes_project.settings')

# Створюємо Celery-додаток з іменем нашого Django-проєкту
app = Celery('notes_project')

# Завантажуємо конфігурацію з Django settings.py
# namespace='CELERY' означає: читати тільки змінні що починаються з CELERY_
# Наприклад: CELERY_BROKER_URL, CELERY_RESULT_BACKEND, CELERY_BEAT_SCHEDULE
app.config_from_object('django.conf:settings', namespace='CELERY')

# Автоматично знаходить tasks.py у кожному INSTALLED_APP
# Без цього треба б вручну імпортувати кожен tasks.py
app.autodiscover_tasks()
```

**Чому `namespace='CELERY'`?**

Celery шукає у `settings.py` тільки ті змінні, що починаються з `CELERY_`:

```python
# settings.py
CELERY_BROKER_URL = '...'         # ✅ знайде
CELERY_BEAT_SCHEDULE = {...}      # ✅ знайде
BROKER_URL = '...'                # ❌ старий стиль, ігнорується
```

### Підключення до Django через `__init__.py`

```python
# notes_project/__init__.py
from .celery import app as celery_app

__all__ = ('celery_app',)
```

**Навіщо це потрібно?**

Коли Django стартує, він виконує `notes_project/__init__.py`. Цей рядок гарантує що `celery_app` завантажується **до** того, як будь-який код почне використовувати `@shared_task`.

Без цього могла б виникнути ситуація:

```
Worker стартує → імпортує notes_app.tasks → @shared_task не знає до якого додатку прив'язатись → помилка
```

З цим рядком:

```
Worker стартує → notes_project/__init__.py → celery_app вже існує → @shared_task прив'язується до нього ✓
```

---

## Крок 2 — `tasks.py`: фонова задача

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
    # Імпорт всередині функції — запобігає циклічним імпортам.
    # tasks.py імпортується до того як Django повністю ініціалізований,
    # тому імпорт моделей на рівні модуля може викликати AppRegistryNotReady.
    from .models import Reminder

    now = timezone.now()

    # 1. Атомарно "захоплюємо" пачку нагадувань.
    with transaction.atomic():
        batch = list(
            Reminder.objects
            # FOR UPDATE SKIP LOCKED: блокуємо рядки; паралельний прогін задачі
            # ПРОПУСКАЄ заблоковані рядки, а не чекає і не бере їх удруге.
            # of=('self',): блокуємо лише рядки Reminder, а не note і auth_user з JOIN.
            .select_for_update(skip_locked=True, of=('self',))
            # select_related('note__user') — вирішує N+1:
            # 1 SQL запит з JOIN: SELECT reminder.*, note.*, auth_user.*
            .select_related('note__user')
            .filter(remind_at__lte=now, is_sent=False)
            .order_by('remind_at')[:batch_size]
        )
        if not batch:
            return 0
        # Позначаємо is_sent=True ДО відправки листів, ще під блокуванням:
        # будь-який наступний прогін уже не побачить ці нагадування.
        Reminder.objects.filter(pk__in=[r.pk for r in batch]).update(is_sent=True)
        for reminder in batch:
            _schedule_next(reminder, now)
    # ← COMMIT: блокування знято, позначки й наступні повтори збережено.

    # 2. Надсилаємо листи вже поза транзакцією.
    #    SMTP може відповідати секундами — блокування в БД весь цей час не тримаємо.
    sent = 0
    for reminder in batch:
        user = reminder.note.user
        # (User може бути створений без email через UserCreationForm за замовчуванням)
        if not user.email:
            # Листа надіслати нікуди: нагадування лишається is_sent=True,
            # інакше кожен прогін Beat брав би його знову. Але не мовчки — у лог.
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
                # fail_silently=False: помилку SMTP треба ПОБАЧИТИ, щоб повернути is_sent.
                fail_silently=False,
            )
            sent += 1
        except Exception:
            # Один збій SMTP не перериває обробку решти нагадувань:
            # логуємо і повертаємо is_sent=False → наступний прогін спробує ще раз.
            logger.exception('Не вдалося надіслати нагадування %s', reminder.pk)
            Reminder.objects.filter(pk=reminder.pk).update(is_sent=False)
    return sent   # Celery запише кількість листів у результат задачі


def _schedule_next(reminder, now=None):
    """Створює наступне нагадування для повторюваних нотаток."""
    if reminder.repeat_pattern == 'none':
        return  # одноразове — нічого не робимо

    from .models import Reminder
    from dateutil.relativedelta import relativedelta

    # relativedelta замість timedelta для місяців:
    # timedelta(days=30) для 31 січня дає 1 березня у 2024 (2 березня у невисокосному році) — пропускає лютий!
    # relativedelta(months=1) для 31 січня дає 28/29 лютого (коректно)
    delta_map = {
        'daily':   relativedelta(days=1),
        'weekly':  relativedelta(weeks=1),
        'monthly': relativedelta(months=1),
    }
    delta = delta_map.get(reminder.repeat_pattern)
    if not delta:
        return

    # Наступний повтор — не в минулому: якщо воркер довго не працював,
    # беремо найближчий МАЙБУТНІЙ момент, а не створюємо пропущені повтори пачкою.
    now = now or timezone.now()
    next_at = reminder.remind_at + delta
    while next_at <= now:
        next_at += delta

    # get_or_create — ідемпотентний крок: повторний прогін (наприклад, після
    # невдалого листа) знайде вже створене нагадування і не зробить дубль.
    Reminder.objects.get_or_create(
        note=reminder.note,
        remind_at=next_at,
        repeat_pattern=reminder.repeat_pattern,
        defaults={'message': reminder.message, 'is_sent': False},
    )
```

### Чому задача має бути ідемпотентною

**Ідемпотентна** задача дає той самий результат, скільки б разів її не запустили з тими самими даними. Для `send_reminder_notifications` це означає: один лист на одне нагадування і одне «наступне» нагадування для повтору, навіть якщо задача виконалась двічі.

Двічі вона виконується частіше, ніж здається:

| Ситуація | Що відбувається |
|---|---|
| Прогін триває довше 60 секунд | Beat ставить наступну задачу, поки попередня ще надсилає листи. Два воркери працюють одночасно |
| Повторна доставка брокером | з `acks_late=True` Celery підтверджує задачу **після** виконання, тож після падіння воркера її буде виконано знову («щонайменше один раз»). У `notes_project/settings.py` `acks_late` не ввімкнено, але ідемпотентна задача готова й до цього |
| Два Beat (помилка деплою) | Кожну хвилину дві однакові задачі (див. [Чому Worker і Beat — окремі сервіси](#чому-worker-і-beat--окремі-сервіси)) |
| Ручний запуск `send_reminder_notifications.delay()` під час прогону Beat | Те саме перекриття |

Тому задача працює за схемою **«захопити, потім діяти»**:

| Крок | Код | Що гарантує |
|---|---|---|
| Захоплення | `select_for_update(skip_locked=True, of=('self',))` у `transaction.atomic()` | паралельний прогін не бере ті самі рядки |
| Позначка до дії | `.update(is_sent=True)` ще в транзакції, одним `UPDATE` на всю пачку | після коміту рядок уже не підходить під `is_sent=False` |
| Наступний повтор | `_schedule_next()` з `get_or_create` у тій самій транзакції | повторний виклик не створює дубля |
| Побічні ефекти після коміту | `send_mail()` поза `atomic()` | SMTP не тримає блокування в БД |
| Відкат позначки | `except` → `update(is_sent=False)` + `logger.exception` | лист не губиться: наступний прогін повторить |
| Без «пачки» після простою | `while next_at <= now: next_at += delta` | наступний повтор завжди в майбутньому |
| Користувач без email | `logger.warning(...)`, `is_sent` лишається `True` | нагадування не крутиться щохвилини, а пропуск видно в лозі воркера |
| Результат | `return sent` | у лозі Celery видно, скільки листів пішло |

**Як насправді працюють повтори.** У `send_reminder_notifications` немає `autoretry_for` чи `self.retry()`: задача не падає через збій SMTP, а сама повертає `is_sent=False`. Повтор — це наступний прогін Beat (`CELERY_BEAT_SCHEDULE`, кожні 60 с), і ліміту спроб немає: поки SMTP недоступний, нагадування пробують щохвилини. `autoretry_for=(Exception,)`, `retry_backoff=True` і `max_retries=3` має інша задача — `send_email_message`.

Покроково — два прогони, що перекриваються. Для наочності `batch_size=2` (за замовчуванням 100). О 10:00 прострочені три нагадування: R11 (`none`, alice), R12 (`daily`, bob), R13 (`none`, carol).

```mermaid
flowchart TD
    subgraph S1["10:00:00 · worker 1: захоплення"]
        direction LR
        A1["BEGIN<br>FOR UPDATE SKIP LOCKED LIMIT 2"] --> A2["R11 (none, alice)<br>R12 (daily, bob)"] --> A3["R11, R12<br>заблоковано"]
    end
    subgraph S2["10:00:00 · worker 2: дубль задачі"]
        direction LR
        B1["та сама вибірка<br>is_sent=False"] --> B2{"R11, R12<br>заблоковані?"} --> B3["так: пропускає<br>бере лише R13"]
    end
    subgraph S3["worker 1: позначка до відправки"]
        direction LR
        C1["UPDATE is_sent=TRUE<br>R11, R12"] --> C2["_schedule_next(R12)<br>R14 на завтра 10:00"] --> C3["COMMIT<br>блокування знято"]
    end
    subgraph S4["worker 1: листи після коміту"]
        direction LR
        D1["send_mail(R11)<br>успіх"] --> D2["send_mail(R12)<br>OSError: SMTP down"] --> D3["R12: is_sent=False<br>logger.exception"]
    end
    subgraph S5["10:01:00 · наступний прогін Beat"]
        direction LR
        E1["захоплює R12<br>ще раз"] --> E2["_schedule_next(R12)<br>get_or_create: R14 вже є"] --> E3["send_mail(R12)<br>успіх, без дубля"]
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

!!! warning "Обмеження"
    * Якщо воркер упаде **після** коміту, але **до** `send_mail()`, лист не піде: обрано «щонайбільше один лист» замість «щонайменше один».
    * Кількість повторних спроб не обмежена: для назавжди непрацездатної адреси в production додають лічильник спроб або окремий статус.
    * `select_for_update(skip_locked=True)` підтримують PostgreSQL, MySQL 8+ і Oracle; на SQLite блокування рядків немає.

У книзі: [Транзакції та конкурентність](../../03_database_and_orm/transactions_concurrency_full.md), [Django Tasks](../../06_application_architecture/django_tasks_full.md).

**Документація:** [Celery: Tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html) · [Django: `select_for_update()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update) · [Django: `transaction.atomic()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#django.db.transaction.atomic) · [Django: `get_or_create()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#get-or-create) · [Django: Logging](https://docs.djangoproject.com/en/5.2/topics/logging/)

### Чому `@shared_task`, а не `@app.task`

```python
# ❌ НЕ РОБИ ТАК — жорстке зв'язування з конкретним додатком
from notes_project.celery import app

@app.task
def send_reminder_notifications():
    ...
```

```python
# ✅ ПРАВИЛЬНО — задача прив'язується до активного додатку під час виконання
from celery import shared_task

@shared_task
def send_reminder_notifications():
    ...
```

Різниця важлива:

- `@app.task` вимагає імпортувати конкретний Celery-додаток → циклічні імпорти
- `@shared_task` прив'язується до будь-якого активного Celery-додатку → переносимо між проєктами, немає циклічних імпортів

### `relativedelta` vs `timedelta` для місяців

```python
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

d = datetime(2024, 1, 31)

# timedelta рахує в днях — не знає про місяці
d + timedelta(days=30)        # → 2024-03-01 (лютий повністю пропущений!)
d + timedelta(days=28)        # → 2024-02-28 (але для жовтня це неправильно)

# relativedelta знає про місяці і їх довжину
d + relativedelta(months=1)   # → 2024-02-29 (2024 — високосний, правильно!)
datetime(2024, 3, 31) + relativedelta(months=1)  # → 2024-04-30 (правильно, у квітні 30 днів)
```

---

## Крок 3 — `settings.py`: конфігурація Celery

```python
# notes_project/settings.py (кінець файлу)

# REDIS_URL задається через env: redis://redis:6379/0
# (URL для Channels, DB 0)
# Замінюємо /0 на /1 — Celery використовує DB 1, щоб не конфліктувати з Channels
_CELERY_REDIS = _REDIS_URL.replace("/0", "/1") if _REDIS_URL else "redis://localhost:6379/1"

# Broker — куди Worker звертається за задачами
CELERY_BROKER_URL = _CELERY_REDIS

# Result Backend — де зберігаються результати виконання
CELERY_RESULT_BACKEND = _CELERY_REDIS

# Timezone — Beat використовує її для розрахунку розкладу
CELERY_TIMEZONE = TIME_ZONE   # з Django settings: 'Europe/Kyiv'

# Серіалізація — JSON безпечніший за Pickle (no arbitrary code execution)
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]

# Розклад для Beat
CELERY_BEAT_SCHEDULE = {
    # Довільна назва — відображається у логах Beat
    "send-reminders-every-minute": {
        # Повний dotted path до задачі — Beat знаходить її через autodiscover
        "task": "notes_app.tasks.send_reminder_notifications",
        # schedule=60.0 — кожні 60 секунд
        # Можна також: crontab(minute='*/5') для кожні 5 хвилин
        "schedule": 60.0,
    },
}
```

### Налаштування email backend для dev

У development немає реального SMTP-сервера. Використовуй консольний backend — він виводить email прямо у термінал:

```python
# settings.py
if DEBUG:
    # Виводить email у термінал замість реального надсилання
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    # Production: реальний SMTP (Gmail, SendGrid, тощо)
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')

DEFAULT_FROM_EMAIL = 'noreply@notes.example.com'
```

Коли email відправляється з консольним backend — у логах `celery-worker` побачиш:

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

Два способи задати розклад:

```python
# Варіант 1: кожні N секунд (float або int)
"schedule": 60.0        # кожні 60 секунд
"schedule": 3600        # кожну годину

# Варіант 2: crontab — як Linux cron
from celery.schedules import crontab

"schedule": crontab(minute='*/1')          # кожну хвилину
"schedule": crontab(hour=9, minute=0)      # щодня о 09:00
"schedule": crontab(day_of_week='monday')  # щопонеділка
```

Для нагадувань `60.0` — простіше і достатньо. Перевіряємо кожну хвилину чи є прострочені нагадування.

---

## Крок 4 — Docker Compose: два нових сервіси

```yaml
# docker-compose.yml (додати до секції services:)
  celery-worker:
    build: .
    # -A notes_project  → читати celery.py з notes_project/
    # worker            → режим воркера (не beat!)
    # -l info           → рівень логування
    # --concurrency=2   → 2 паралельних процеси виконання задач
    command: celery -A notes_project worker -l info --concurrency=2
    volumes:
      - .:/app
    environment:
      DATABASE_URL: postgres://notes_user:notes_pass@db:5432/notes_db
      REDIS_URL: redis://redis:6379/0
      DJANGO_SETTINGS_MODULE: notes_project.settings
    depends_on:
      db:
        condition: service_healthy   # чекає поки PostgreSQL готовий
      redis:
        condition: service_healthy   # чекає поки Redis готовий
    networks:
      - app-net

  celery-beat:
    build: .
    # beat — режим планувальника
    # Beat тільки ставить задачі у чергу, НЕ виконує їх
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

### Чому Worker і Beat — окремі сервіси

```
╔══════════════════╗       ╔══════════════════╗
║   celery-beat    ║       ║  celery-worker   ║
║                  ║       ║                  ║
║  Щохвилини:      ║──────►║  Виконує задачу  ║
║  "є нова задача" ║       ║  send_reminder.. ║
║                  ║       ║                  ║
║  Екземплярів: 1  ║       ║  Екземплярів: 1+ ║
╚══════════════════╝       ╚══════════════════╝
         │                          │
         └──────── Redis ───────────┘
                  (broker)
```

**Чому Beat = 1 екземпляр?**

Якщо запустити два Beat:

```
Beat 1 о 10:00:00: «ставлю задачу send_reminder_notifications»
Beat 2 о 10:00:00: «ставлю задачу send_reminder_notifications»
→ Worker виконує задачу ДВІЧІ
```

Ідемпотентна задача не надішле другого листа (`skip_locked=True`, `is_sent=True`), але подвійна робота лишається. Ідемпотентність — страховка від перекриттів, яких не уникнути (довгий прогін, повторна доставка), а не дозвіл на два Beat.

Worker можна масштабувати горизонтально (`--concurrency=4`, або кілька `celery-worker` сервісів). Beat — завжди один.

### Перевірка після старту

```bash
docker compose up -d

# Перевір логи Worker — має з'явитись:
docker compose logs celery-worker
# [2026-06-16 10:00:00,000: INFO/MainProcess] celery@abc123 ready.
# [2026-06-16 10:00:00,001: INFO/MainProcess] [tasks]
# [2026-06-16 10:00:00,001: INFO/MainProcess]   . notes_app.tasks.send_reminder_notifications

# Перевір логи Beat — має з'явитись:
docker compose logs celery-beat
# [2026-06-16 10:00:00,000: INFO/MainProcess] beat: Starting...
# [2026-06-16 10:00:00,000: INFO/MainProcess] Scheduler: Sending due task send-reminders-every-minute (notes_app.tasks.send_reminder_notifications)
```

Якщо у логах Worker **немає** `notes_app.tasks.send_reminder_notifications` в списку `[tasks]` — значить `autodiscover_tasks()` не знайшов задачу. Перевір що `notes_app` є у `INSTALLED_APPS`.

---

## Крок 5 — URL для JSON endpoint

Щоб браузер міг отримати нагадування — потрібен URL:

```python
# notes_project/urls.py або notes_app/urls.py
from notes_app import views

urlpatterns = [
    # ... інші URL ...
    path('reminders/check/', views.reminders_check, name='reminders_check'),
]
```

---

## Як вручну поставити задачу у чергу (без Beat)

У production Beat ставить задачі автоматично. Але для тестування можна поставити задачу вручну:

```python
# Django shell або інший код
from notes_app.tasks import send_reminder_notifications

# Варіант 1: delay() — синтаксичний цукор для apply_async()
send_reminder_notifications.delay()

# Варіант 2: apply_async() — більше опцій
send_reminder_notifications.apply_async()
# або з затримкою 30 секунд:
send_reminder_notifications.apply_async(countdown=30)

# Варіант 3: викликати напряму як звичайну функцію (БЕЗ черги — для тестів)
send_reminder_notifications()
```

У тестах ми використовуємо варіант 3 — викликаємо функцію напряму, без Worker і Redis. Це дозволяє тестувати логіку без запущеного Celery.

---

## Типові помилки та їх причини

| Помилка | Наслідок | Як правильно |
|---|---|---|
| `send_mail()` до позначки `is_sent=True`, без блокувань | два прогони надсилають два листи | захопити рядки `select_for_update(skip_locked=True)` і позначити в `atomic()`, листи — після коміту |
| `Reminder.objects.create()` для наступного повтору | дублі повторів при повторному прогоні | `get_or_create(note, remind_at, repeat_pattern)` |
| `remind_at + delta` без перевірки | після простою — серія «минулих» нагадувань | `while next_at <= now: next_at += delta` |
| `fail_silently=True` і `is_sent=True` за будь-якого результату | лист тихо втрачено | `fail_silently=False`, у `except` повернути `is_sent=False` і `logger.exception` |
| `send_mail()` усередині `transaction.atomic()` | блокування тримаються, поки відповідає SMTP | побічні ефекти — після коміту |
| `if not user.email: continue` без логу | нагадування мовчки стає «надісланим» | `logger.warning(...)` перед `continue` |

### `ModuleNotFoundError: No module named 'celery'`

```
Рішення: додай celery до requirements.txt і перебудуй: docker compose up --build
```

### Worker не знаходить задачу: `[tasks]` порожній

```
Причина: notes_app не у INSTALLED_APPS або tasks.py містить синтаксичну помилку

Перевір:
  docker compose logs celery-worker | grep "tasks"
  docker compose run --rm web python -c "from notes_app.tasks import send_reminder_notifications; print('OK')"
```

### Beat не ставить задачі

```
Причина: REDIS_URL вказує не туди, або Beat не підключений до Redis

Перевір:
  docker compose logs celery-beat | grep "ERROR"
  docker compose exec redis redis-cli ping  # має відповісти PONG
```

### Email не надходить у dev

```
Причина: EMAIL_BACKEND не встановлений в console.EmailBackend

Перевір settings.py і логи celery-worker:
  docker compose logs celery-worker | grep "Subject"
```

---

## У книзі

- [Частина VI. Архітектура застосунку](../../06_application_architecture/README.md) — `@shared_task` design patterns, idempotency, retry logic
- [Частина III. Models, Database та ORM](../../03_database_and_orm/README.md) — `update_fields`, `select_related`, N+1 problem

---

## Офіційна документація

- [Celery: @shared_task](https://docs.celeryq.dev/en/stable/reference/celery.app.shared_tasks.html)
- [Celery: Calling Tasks (.delay vs .apply_async)](https://docs.celeryq.dev/en/stable/userguide/calling.html)
- [Celery: Beat Schedule](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html#entries)
- [Celery: Tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html) — ідемпотентність, повторна доставка
- [Django: `select_for_update()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update)
- [Django: send_mail](https://docs.djangoproject.com/en/5.2/topics/email/#send-mail)
- [Django: EMAIL_BACKEND](https://docs.djangoproject.com/en/5.2/topics/email/#email-backends)
- [python-dateutil: relativedelta](https://dateutil.readthedocs.io/en/stable/relativedelta.html)
- [Docker Compose: depends_on](https://docs.docker.com/compose/compose-file/05-services/#depends_on)

---

**Далі →** [Browser Notifications](browser_notifications.md) — лист піде на пошту; але мама частіше дивиться на відкриту вкладку, ніж у пошту.
