---
title: "Celery у Django: задачі, retry, on_commit і приклади"
description: "Celery виконує довгу роботу у фоні: view ставить задачу в чергу через .delay(), а окремий worker її виконує."
---

# Celery у Django: задачі, retry, on_commit і приклади

**Коротко.** Celery виконує довгу роботу у фоні: view ставить задачу в чергу через `.delay()`, а окремий worker її виконує. Задачу після збереження запускай через `transaction.on_commit()`, інакше worker може не знайти запис у базі. Повтори налаштовує `autoretry_for`.

**Що вже є.** Services уже викликаються з views і з API. Але деяку роботу не можна робити під час запиту: в історії це нагадування мамі про «прийом у лікаря о 10:00», яке має прийти в потрібний час, а не тоді, коли хтось відкрив сторінку. Тут — Celery: задача стає в чергу й делегує роботу service. Покроково з Redis і нагадуваннями — у [кроці 8 Zero to Hero](../tutorials/08_background_tasks/index.md).

> `tasks.py` — це транспортний шар для фонових операцій.
> Task не містить бізнес-логіки. Він лише ставить роботу у чергу
> і делегує виконання в Service.

---

## Навігація

| Розділ | Що всередині |
|--------|--------------|
| [Навіщо Celery](#навіщо-celery) | Проблема блокуючих операцій |
| [Архітектура](#архітектура-celery--django) | Broker, Worker, Backend |
| [Анатомія Task](#анатомія-task) | Базова структура, правила |
| [Task = Transport Layer](#task--transport-layer) | Чому логіка не в task |
| [on_commit](#on_commit--безпечний-запуск-task) | Гарантія цілісності з БД |
| [Retry та помилки](#retry-та-обробка-помилок) | `autoretry_for`, `max_retries`, `retry_backoff` |
| [Ідемпотентність](#ідемпотентність) | Задачі безпечні для повторного запуску |
| [Типові патерни](#типові-патерни) | Chains, Groups, Chords |
| [Конфігурація](#конфігурація) | Налаштування Celery у Django |
| [Антипатерни](#антипатерни) | Що не робити і чому |
| [Шаблон](#шаблон) | Copy-paste шаблон для нової task |

---

## Навіщо Celery

### Проблема блокуючих операцій

HTTP-запит має вкластись у ~200–500 мс. Деякі операції набагато довші:

| Операція | Час | Проблема |
|----------|-----|---------|
| Відправка email | 1–3 с | Клієнт чекає |
| Обробка DEM-файлу | 30–120 с | Timeout у Nginx/клієнта |
| ICESat-2 запит до SlideRule | 10–60 с | Воркер заблоковано |
| ML inference | 5–30 с | Клієнт чекає |
| Генерація PDF-звіту | 3–10 с | Клієнт чекає |

### Рішення: асинхронна черга

```
HTTP Request
    │
    ▼
View → ставить задачу в чергу → одразу повертає 202 Accepted
    │
    ▼ (незалежно, у фоні)
Celery Worker → виконує задачу → зберігає результат
```

Клієнт не чекає. Воркер не блокує HTTP-запити.

---

## Архітектура Celery + Django

!!! tip "Інтерактивна схема"
    [Нагадування у фоні: Celery Beat, worker, повтор після збою SMTP](../interactive/celery_reminder_flow.html){ target=_blank }

```
Django App
    │
    │  task.delay(args)   ← ставить задачу у чергу
    ▼
Redis (Broker)            ← черга повідомлень
    │
    │  отримує задачу
    ▼
Celery Worker             ← окремий процес, виконує задачу
    │
    │  результат (optional)
    ▼
Redis / PostgreSQL (Backend)   ← зберігає результат якщо потрібно
```

| Компонент | Роль |
|-----------|------|
| **Broker** | Черга повідомлень (зазвичай Redis або RabbitMQ) |
| **Worker** | Окремий Python-процес що виконує задачі |
| **Backend** | Сховище результатів (Redis, PostgreSQL) — опційно |
| **Beat** | Планувальник для periodic tasks (аналог cron) |

---

## Анатомія Task

### Базова структура

```python
# apps/flood/tasks.py

from celery import shared_task


@shared_task
def notify_emergency_services_task(event_id: int) -> None:
    from apps.flood.selectors import flood_event_get_by_id
    from apps.flood.services import flood_event_notify

    event = flood_event_get_by_id(event_id=event_id)
    flood_event_notify(event=event)
```

### Чому імпорти всередині функції

Імпорти на рівні модуля можуть спричинити циклічні залежності при старті Celery worker. Локальні імпорти всередині task функції — безпечний патерн.

```python
# НЕБЕЗПЕЧНО — циклічний імпорт при старті worker
from apps.flood.services import flood_event_notify

@shared_task
def notify_task(event_id):
    ...

# БЕЗПЕЧНО — імпорт тільки при виконанні task
@shared_task
def notify_task(event_id):
    from apps.flood.services import flood_event_notify
    ...
```

### Передача аргументів

```python
# ДОБРЕ — передавати прості типи: int, str, list, dict
@shared_task
def process_flood_task(event_id: int) -> None:
    ...

# Виклик
process_flood_task.delay(event_id=42)


# ПОГАНО — передавати Python-об'єкти (не серіалізуються надійно)
@shared_task
def process_flood_task(event: FloodEvent) -> None:   # ❌
    ...
```

Celery серіалізує аргументи через JSON. Передавай ID, рядки, числа — не ORM-об'єкти.

---

## Task = Transport Layer

Task — це черга доставки виклику, не місце для логіки.

### Антипатерн: логіка в task

```python
# ПОГАНО — вся логіка у task
@shared_task
def process_flood_task(event_id: int):
    event = FloodEvent.objects.get(id=event_id)
    event.status = 'processing'
    event.save()

    # ML pipeline
    result = run_ml_model(event.geometry)
    event.risk_level = result['risk']
    event.status = 'done'
    event.save()

    # Email
    send_mail(
        subject='Flood processed',
        message=f'Event {event_id} done',
        from_email='system@example.com',
        recipient_list=[event.created_by.email],
    )
```

**Проблеми:**

- Логіку не можна викликати з View або CLI без Celery
- Не можна протестувати без запуску worker
- При retry — весь pipeline запускається знову

### Правильно: task делегує в service

```python
# ДОБРЕ — task тільки транспортує виклик
@shared_task
def process_flood_task(event_id: int) -> None:
    from apps.flood.selectors import flood_event_get_by_id
    from apps.flood.services import flood_event_process

    event = flood_event_get_by_id(event_id=event_id)
    flood_event_process(event=event)   # вся логіка у service
```

```python
# services.py — логіка тут, незалежно від Celery
@transaction.atomic
def flood_event_process(*, event: FloodEvent) -> FloodEvent:
    event.status = 'processing'
    event.save(update_fields=['status'])

    result = run_ml_model(event.geometry)
    event.risk_level = result['risk']
    event.status = 'done'
    event.save(update_fields=['risk_level', 'status'])

    transaction.on_commit(
        lambda: send_flood_report_task.delay(event.id)
    )

    return event
```

Ту саму `flood_event_process` можна викликати з View, management command, тесту — без Celery.

---

## `on_commit` — Безпечний запуск Task

### Проблема без `on_commit`

```python
@transaction.atomic
def flood_event_create(*, region_name: str, ...) -> FloodEvent:
    event = FloodEvent(...)
    event.save()

    # ❌ НЕБЕЗПЕЧНО:
    # Celery worker може запуститись ДО того як транзакція закрилась.
    # Worker робить SELECT — запис ще не з'явився в БД.
    # Task падає з DoesNotExist.
    process_flood_task.delay(event.id)

    return event
```

### Рішення

```python
@transaction.atomic
def flood_event_create(*, region_name: str, ...) -> FloodEvent:
    event = FloodEvent(...)
    event.save()

    # ✅ БЕЗПЕЧНО:
    # Task ставиться в чергу ТІЛЬКИ після успішного commit.
    # Якщо транзакція відкотиться — task не запуститься взагалі.
    transaction.on_commit(
        lambda: process_flood_task.delay(event.id)
    )

    return event
```

> **Правило:** будь-який `task.delay()` всередині `@transaction.atomic` — завжди через `on_commit`.

---

## Retry та обробка помилок

### `autoretry_for` — автоматичний retry при винятках

```python
import httpx
from celery import shared_task


@shared_task(
    autoretry_for=(httpx.HTTPError, ConnectionError),  # при яких помилках повторювати
    max_retries=3,                                      # максимум спроб
    retry_backoff=60,                                   # експоненційна затримка: база 60 с
    retry_jitter=False,                                 # без випадкового розкиду затримки
)
def fetch_sliderule_data_task(job_id: int) -> None:
    from apps.satellite.services import icesat2_job_fetch

    icesat2_job_fetch(job_id=job_id)
```

З `retry_backoff=60` і `retry_jitter=False` затримки будуть: 60с → 120с → 240с. (`retry_backoff=True` означає базу 1 с: 1с → 2с → 4с, а `countdown` — це аргумент `apply_async()`/`self.retry()`, а не опція декоратора `@shared_task`.)

### Ручний retry

```python
@shared_task(bind=True, max_retries=5)
def process_dem_task(self, dem_id: int) -> None:
    from apps.dem.services import dem_process

    try:
        dem_process(dem_id=dem_id)
    except TemporaryProcessingError as exc:
        # Ручний retry з кастомною затримкою
        raise self.retry(exc=exc, countdown=30 * (self.request.retries + 1))
```

`bind=True` дає доступ до `self` — поточного екземпляра task з метаданими.

### Обробка після всіх спроб

```python
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)


@shared_task(
    autoretry_for=(Exception,),
    max_retries=3,
    default_retry_delay=60,
)
def critical_processing_task(job_id: int) -> None:
    from apps.flood.services import flood_job_process, flood_job_mark_failed

    try:
        flood_job_process(job_id=job_id)
    except Exception as exc:
        logger.error(f"Task failed for job_id={job_id}: {exc}")
        flood_job_mark_failed(job_id=job_id)
        raise   # дає Celery знати що task впав → retry або FAILURE
```

---

## Ідемпотентність

Task може запуститись кілька разів (мережева помилка, retry, дублікат повідомлення). Кожен task повинен бути **ідемпотентним** — повторний запуск з тими самими аргументами не повинен зламати систему.

### Неідемпотентний (небезпечний)

```python
@shared_task
def send_welcome_email_task(user_id: int) -> None:
    user = User.objects.get(id=user_id)
    send_mail(subject='Ласкаво просимо!', ...)
    # При retry — email відправиться вдруге
```

### Ідемпотентний (безпечний)

```python
@shared_task
def send_welcome_email_task(user_id: int) -> None:
    user = User.objects.get(id=user_id)

    if user.welcome_email_sent:   # перевірка перед відправкою
        return

    send_mail(subject='Ласкаво просимо!', ...)

    User.objects.filter(id=user_id).update(welcome_email_sent=True)
```

### Чому «перевір, потім дій» ще не достатньо

Приклад вище захищає від **послідовного** повтору (retry після помилки). Але дві копії задачі можуть працювати **одночасно**: обидві прочитають `welcome_email_sent=False` і обидві надішлють лист. Між перевіркою і дією немає блокування — це гонка «check-then-act». Правильно — **claim-then-act**: спершу атомарно «захопити» рядок умовним `UPDATE`, потім діяти:

```python
claimed = User.objects.filter(id=user_id, welcome_email_sent=False).update(welcome_email_sent=True)
if not claimed:          # 0 рядків — інша копія вже захопила
    return
send_mail(...)
```

`UPDATE ... WHERE welcome_email_sent = FALSE` виконується базою атомарно: лише одна копія отримає `1`, інша — `0`.

### Звідки беруться повтори

| Джерело | Коли |
|---|---|
| **At-least-once доставка** | з `CELERY_TASK_ACKS_LATE = True` (див. [`settings.py`](#settingspy) нижче) задача підтверджується після виконання: якщо воркер упав посередині, брокер віддасть її іншому воркеру — частина роботи виконається вдруге |
| **Retry** | `autoretry_for` / `self.retry()` перезапускають задачу після винятку, можливо, вже після частини побічних ефектів |
| **Перекриття періодичних запусків** | Celery Beat ставить задачу за розкладом, не чекаючи, поки попередній запуск закінчиться. Прогін довший за інтервал → дві копії одночасно |
| **Ручний запуск** | `task.delay()` з shell або адмінки під час планового прогону |

### Реальний приклад: `send_reminder_notifications` у Notes Chat App

`notes_app/tasks.py` щохвилини (Celery Beat) обробляє **пачку** прострочених `Reminder`, тож дві копії можуть прочитати ту саму вибірку. Задача побудована за схемою **«захопити → позначити → закомітити → діяти»**:

| Принцип | Як реалізовано | Навіщо |
|---|---|---|
| Claim (захопити) | `select_for_update(skip_locked=True, of=('self',))` у `transaction.atomic()` | паралельна копія пропускає зайняті рядки, а не чекає і не бере їх удруге |
| Mark before act | `update(is_sent=True)` до відправки, у тій самій транзакції | після коміту рядок уже не підходить під фільтр жодної копії |
| Ідемпотентне створення | `_schedule_next()` → `get_or_create(note, remind_at, repeat_pattern)` | повторний виклик знаходить, а не дублює наступний повтор |
| Side effects after commit | `send_mail()` поза `atomic()` | SMTP не тримає блокувань; лист не можна «відкотити» разом з транзакцією |
| Компенсація | `except` → `update(is_sent=False)` + `logger.exception` | помилка видима, наступний прогін повторить лист |
| Без catch-up burst | `while next_at <= now: next_at += delta` | після простою — один повтор у майбутньому, а не серія минулих |

Компроміс: якщо воркер упаде **між** комітом і `send_mail()`, лист не піде — «щонайбільше один лист» замість «щонайменше один». Для нагадувань дубль гірший за рідкісну втрату; для платежів потрібен ключ ідемпотентності на стороні отримувача. Повний код і покрокова діаграма — у [туторіалі, крок 8](../tutorials/08_background_tasks/implementation.md#чому-задача-має-бути-ідемпотентною), механіка `select_for_update` — у [Транзакціях і конкурентності](../03_database_and_orm/transactions_concurrency_full.md); тести — `SendReminderIdempotencyTest`.

### Як обрати механізм ідемпотентності

```mermaid
flowchart TD
    Q1{"Задача створює<br>новий запис?"} -->|так| A1["unique constraint<br>або get_or_create"]
    Q1 -->|ні| Q2{"Обробляє один<br>відомий рядок?"}
    Q2 -->|так| A2["умовний UPDATE<br>filter(..., flag=False).update()"]
    Q2 -->|ні| Q3{"Бере пачку рядків<br>за розкладом?"}
    Q3 -->|так| A3["select_for_update<br>(skip_locked=True)"]
    Q3 -->|ні| A4["ключ ідемпотентності<br>у зовнішньому сервісі"]

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
    class Q1,Q2,Q3 decision
    class A1,A2,A3 success
    class A4 warning
```

**Документація:** [Celery: Tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html) · [Django: `select_for_update()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update) · [Django: Performing actions after commit](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit) · [Django: `get_or_create()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#get-or-create)

---

## Типові патерни

### Простий delay — запустити і забути

```python
# Запуск task у фоні
process_flood_task.delay(event_id=42)

# З keyword arguments
process_flood_task.apply_async(kwargs={'event_id': 42})
```

### apply_async — розширені опції

```python
from datetime import timedelta
from django.utils import timezone

# Затримати виконання на 10 хвилин
process_flood_task.apply_async(
    kwargs={'event_id': 42},
    countdown=600,
)

# Виконати в конкретний час
process_flood_task.apply_async(
    kwargs={'event_id': 42},
    eta=timezone.now() + timedelta(hours=1),
)

# Поставити у специфічну чергу
process_flood_task.apply_async(
    kwargs={'event_id': 42},
    queue='high_priority',
)
```

### Chain — послідовне виконання

```python
from celery import chain

# Task 2 запускається тільки після успішного завершення Task 1
pipeline = chain(
    fetch_sliderule_data_task.s(job_id=42),
    process_icesat2_points_task.s(job_id=42),
    finalize_icesat2_job_task.s(job_id=42),
)
pipeline.delay()
```

### Group — паралельне виконання

```python
from celery import group

# Всі tasks запускаються паралельно
parallel_jobs = group(
    process_dem_task.s(dem_id=1),
    process_dem_task.s(dem_id=2),
    process_dem_task.s(dem_id=3),
)
parallel_jobs.delay()
```

### Periodic Tasks (Celery Beat)

```python
# config/celery.py

from celery.schedules import crontab

app.conf.beat_schedule = {
    'cleanup-old-jobs': {
        'task': 'apps.flood.tasks.cleanup_old_jobs_task',
        'schedule': crontab(hour=3, minute=0),   # щодня о 3:00
    },
    'sync-satellite-data': {
        'task': 'apps.satellite.tasks.sync_icesat2_data_task',
        'schedule': crontab(minute='*/30'),       # кожні 30 хвилин
    },
}
```

---

## Конфігурація

### `config/celery.py`

```python
# config/celery.py

import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.base')

app = Celery('project')
app.config_from_object('django.conf:settings', namespace='CELERY')

# Автоматичне виявлення tasks.py у всіх INSTALLED_APPS
app.autodiscover_tasks()
```

### `config/__init__.py`

```python
# config/__init__.py
from .celery import app as celery_app

__all__ = ('celery_app',)
```

### `settings.py`

```python
# settings.py

CELERY_BROKER_URL = 'redis://redis:6379/0'
CELERY_RESULT_BACKEND = 'redis://redis:6379/0'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'

# Важливо: завжди підтверджувати задачу ПІСЛЯ виконання
# (не після отримання — захист від втрати при падінні worker)
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
```

### Запуск worker

```bash
# Базовий запуск
celery -A config worker --loglevel=info

# З кількома чергами і concurrency
celery -A config worker \
    --loglevel=info \
    --concurrency=4 \
    --queues=default,high_priority

# Celery Beat (periodic tasks)
celery -A config beat --loglevel=info
```

---

## Антипатерни

### Бізнес-логіка в task

```python
# ПОГАНО
@shared_task
def process_task(event_id):
    event = FloodEvent.objects.get(id=event_id)
    event.status = 'done'   # логіка тут
    event.save()

# ДОБРЕ
@shared_task
def process_task(event_id):
    from apps.flood.selectors import flood_event_get_by_id
    from apps.flood.services import flood_event_complete
    event = flood_event_get_by_id(event_id=event_id)
    flood_event_complete(event=event)
```

### Передача ORM-об'єкта в task

```python
# ПОГАНО — ORM-об'єкт не серіалізується в JSON (помилка EncodeError), а з pickle передав би застарілий стан
process_task.delay(event=flood_event_object)

# ДОБРЕ — передавати тільки ID
process_task.delay(event_id=flood_event_object.id)
```

### `task.delay()` без `on_commit` всередині транзакції

```python
# ПОГАНО — race condition з БД
@transaction.atomic
def create_event():
    event = FloodEvent.objects.create(...)
    process_task.delay(event.id)   # worker може не знайти запис

# ДОБРЕ
@transaction.atomic
def create_event():
    event = FloodEvent.objects.create(...)
    transaction.on_commit(lambda: process_task.delay(event.id))
```

### Синхронний виклик task у View

```python
# ПОГАНО — блокує HTTP-відповідь
result = process_task(event_id=42)   # виконується синхронно

# ДОБРЕ — ставить у чергу і повертає одразу
process_task.delay(event_id=42)
return Response({'status': 'queued'}, status=202)
```

### Check-then-act без блокування

- Перевірка прапорця, потім дія (`if not user.welcome_email_sent: send_mail(...)`) → дві паралельні копії обидві надсилають лист. Правильно: умовний `filter(..., flag=False).update(flag=True)` або `select_for_update(skip_locked=True)`, а побічні ефекти — після коміту.

---

## Таблиця: що task повинен і не повинен

| Дія | Повинен? |
|-----|----------|
| Отримувати прості аргументи (int, str) | ✅ |
| Виконувати SELECT для отримання об'єкта | ✅ (через selector) |
| Делегувати в service | ✅ |
| Логувати помилки | ✅ |
| Бути ідемпотентним | ✅ |
| Містити бізнес-логіку | ❌ |
| Отримувати ORM-об'єкти як аргументи | ❌ |
| Відкривати `@transaction.atomic` для бізнес-операцій | ❌ (це роль service) |
| Короткий `atomic()`-блок лише для «захоплення» рядків (`select_for_update(skip_locked=True)`) | ✅ виняток заради ідемпотентності — див. `send_reminder_notifications` вище; листи й інші побічні ефекти — вже поза ним |
| Повертати `Response` | ❌ |
| Знати про HTTP | ❌ |

---

## Шаблон

```python
# apps/<app>/tasks.py

from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)


@shared_task(
    autoretry_for=(Exception,),
    max_retries=3,
    retry_backoff=60,
    retry_jitter=False,
)
def <model>_<action>_task(<model>_id: int) -> None:
    from apps.<app>.selectors import <model>_get_by_id
    from apps.<app>.services import <model>_<action>

    logger.info(f"Starting <action> for <model>_id={<model>_id}")

    obj = <model>_get_by_id(<model>_id=<model>_id)
    <model>_<action>(obj=obj)

    logger.info(f"Completed <action> for <model>_id={<model>_id}")
```

```python
# Виклик із service через on_commit
@transaction.atomic
def <model>_create(*, <field>: <type>) -> <Model>:
    obj = <Model>(<field>=<field>)
    obj.full_clean()
    obj.save()

    transaction.on_commit(
        lambda: <model>_<action>_task.delay(<model>_id=obj.id)
    )

    return obj
```

---

## Зв'язок з рештою документації

| Тема | Файл |
|------|------|
| Services (`on_commit`, бізнес-логіка якій делегує task) | [DJANGO_SERVICES.md](django_services_full.md) |
| Selectors (читання даних всередині task) | [DJANGO_SELECTORS.md](django_selectors_full.md) |
| Повна картина бізнес-шару | [DJANGO_SERVICES_SELECTORS.md](services_selectors_full.md) |
| Структура проєкту (`infrastructure/celery/`) | [DJANGO_PROJECT_STRUCTURE.md](../02_django_core/project_structure_full.md) |

---

**Далі →** [Кешування](django_cache_full.md) — services і selectors працюють з HTTP, API й фоновими задачами; тепер — як не повторювати ту саму важку роботу на кожному запиті.
