---
title: "Celery не виконує задачі? Перевірка Django, worker і beat"
description: "Якщо завдання не виконується, перевір по черзі: чи працює worker, чи запущено beat, чи обидва під'єднані до того самого Redis."
---

# Celery не виконує задачі? Перевірка Django, worker і beat

**Коротко.** Якщо завдання не виконується, перевір по черзі: чи працює worker, чи запущено beat, чи обидва під'єднані до того самого Redis. Нижче – чек-лист кроку 8, реальний вивід, типові помилки, практика й питання.

## Перевір, що крок робочий { #check }

Тести задач (з кореня репозиторію, `DATABASE_URL` задано; у Docker — `docker compose run --rm web python manage.py test notes_app.tests.test_tasks`):

```text
$ python manage.py test notes_app.tests.test_tasks -v 2
Found 18 test(s).
...
Ran 18 tests in 4.767s

OK
```

Зараз у `test_tasks` 21 тест: до наведених 18 додано `SendReminderIdempotencyTest` (3). Запуск у Docker разом із consumer-тестами кроку 7:

```bash
docker compose run --rm web python manage.py test notes_app.tests.test_consumers notes_app.tests.test_tasks -v 2
```

Worker і Beat разом — `celery -A notes_project worker -B -l info` з `REDIS_URL=redis://localhost:6379/0` (у `docker-compose.yml` це два окремі сервіси, `celery-worker` і `celery-beat`). Рядки з логу через хвилину після старту (у перевірці Redis слухав інший порт; тут показано стандартний 6379, `:**@` — так Celery маскує пароль у URL):

```text
[... INFO/MainProcess] Connected to redis://:**@localhost:6379/1
[... INFO/MainProcess] celery@<host> ready.
[... INFO/Beat] Scheduler: Sending due task send-reminders-every-minute (notes_app.tasks.send_reminder_notifications)
[... INFO/MainProcess] Task notes_app.tasks.send_reminder_notifications[32c009c5-...] received
[... INFO/ForkPoolWorker-15] Task notes_app.tasks.send_reminder_notifications[32c009c5-...] succeeded in 0.02193124301265925s: None
```

`send_reminder_notifications` повертає кількість надісланих листів, тож рядок `succeeded in ...s:` закінчується числом (`0`, якщо прострочених нагадувань немає), а не `None`, як у лозі вище.

Celery підключився до Redis **DB 1** (`/1`), хоча `REDIS_URL` закінчується на `/0`: `settings.py` робить `_REDIS_URL.replace("/0", "/1")`, щоб черга Celery не змішувалась із channel layer Channels (DB 0).

Ручний прогін задачі без Celery — створити прострочене нагадування і викликати функцію напряму:

```text
$ python manage.py shell -c "...Reminder.objects.create(note=n, remind_at=timezone.now() - timedelta(minutes=2), message='Ручний тест!')..."
Created reminder id: 11
$ python manage.py shell -c "from notes_app.tasks import send_reminder_notifications; send_reminder_notifications()"
Content-Type: text/plain; charset="utf-8"
...
Subject: =?utf-8?b?0J3QsNCz0LDQtNGD0LLQsNC90L3Rjzog...?=
From: noreply@notes.local
To: dmytro@demo.example.com
...
Ручний тест!
-------------------------------------------------------------------------------
$ python manage.py shell -c "from notes_app.models import Reminder; print('Sent:', Reminder.objects.filter(is_sent=True).count())"
Sent: 3
```

`EMAIL_BACKEND` за замовчуванням — `console`, тож лист друкується в термінал (у Docker — `docker compose logs web` / `celery-worker`). `Subject` закодовано MIME: це `Нагадування: <назва нотатки>`. Перевірено на PostgreSQL 16 + Redis 7 з демо-даними `seed_demo_data --force`; `id` і кількість у твоїй базі будуть іншими. `Sent: 3`, а не `1`: два минулі нагадування сидер створює вже надісланими (`is_sent=True`).

HTTP-ендпоінт для toast'ів (Django test client):

```text
anon  GET /reminders/check/   302 /accounts/login/?next=/reminders/check/
dmytro GET /reminders/check/  200 application/json  ключі: ['reminders']
```

Browser toast у справжньому браузері тут перевірено Selenium-тестами `SeleniumReminderToastTest` (4 тести — `ok` у локальному прогоні з Remote Chrome, див. [крок 6](../06_testing/checkpoint.md#check)).

## Чекліст { #checklist }

- [ ] `notes_project/celery.py` містить `app = Celery('notes_project')`, `config_from_object('django.conf:settings', namespace='CELERY')`, `autodiscover_tasks()`; `notes_project/__init__.py` імпортує `celery_app`.
- [ ] `CELERY_BROKER_URL` і `CELERY_RESULT_BACKEND` — Redis DB 1; channel layer — DB 0 (лог worker'а: `Connected to redis://:**@.../1`).
- [ ] `CELERY_BEAT_SCHEDULE` = `{'send-reminders-every-minute': {'task': 'notes_app.tasks.send_reminder_notifications', 'schedule': 60.0}}`; у лозі Beat — `Sending due task send-reminders-every-minute`.
- [ ] `celery-worker` і `celery-beat` — окремі сервіси в `docker-compose.yml`; `celery-beat` — рівно один екземпляр.
- [ ] Задачі — `@shared_task` (не `@app.task`) у `notes_app/tasks.py`.
- [ ] `send_reminder_notifications` захоплює прострочені нагадування в `transaction.atomic()` через `select_for_update(skip_locked=True, of=('self',))` + `select_related('note__user')` і позначає пачку `update(is_sent=True)` **до** відправки; ручний прогін робить `is_sent=True`.
- [ ] Листи надсилаються **після** коміту, з `fail_silently=False`; при помилці — `logger.exception(...)` і `is_sent=False`; задача повертає кількість листів.
- [ ] Повторення — `relativedelta(days=1 / weeks=1 / months=1)` у `_schedule_next`; `next_at` підганяється в майбутнє (`while next_at <= now`), запис створюється через `get_or_create`.
- [ ] `GET /reminders/check/` для залогіненого → `200`, `application/json`, `{"reminders": [...]}`; для аноніма → `302` на логін (`@login_required`).
- [ ] `reminders.js` опитує ендпоінт одразу і далі кожні `POLL_INTERVAL = 60_000` мс; текст іде через `escapeHtml()`; `sessionStorage` не показує той самий toast двічі за сесію; контейнер `#reminder-toast-container` у `base.html` має `aria-live="polite"`.
- [ ] `python manage.py test notes_app.tests.test_tasks` → `Ran 21 tests`, `OK` (з `SendReminderIdempotencyTest`); тести використовують `@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')` і перевіряють `mail.outbox`.
- [ ] Можеш пояснити, чому довга задача не може виконуватись усередині view.
- [ ] Можеш пояснити, що станеться, якщо запустити два `celery-beat`.
- [ ] Можеш пояснити, чому другий воркер з `skip_locked=True` не надсилає ті самі листи і чому листи йдуть після коміту.

## Типові помилки { #mistakes }

| Симптом | Причина | Що зробити |
|---|---|---|
| `consumer: Cannot connect to redis://:**@localhost:6379/1: Error 111 connecting to localhost:6379. Connection refused..` | Redis не запущено або `REDIS_URL` вказує не туди (без `REDIS_URL` брокер — `redis://localhost:6379/1`) | `docker compose up -d redis`; у Docker `REDIS_URL=redis://redis:6379/0` |
| Задача «зникає»: `Received unregistered task of type 'notes_app.tasks...'` | worker не знає задачу: немає `autodiscover_tasks()` або імпорту `celery_app` у `notes_project/__init__.py` | перевір `celery.py` і `__init__.py`, перезапусти worker |
| Beat пише `Sending due task`, але листів немає | працює лише Beat, worker не запущено | `docker compose up -d celery-worker` |
| Кожне нагадування приходить двічі | лист надсилається до позначки `is_sent`, без `select_for_update`, а прогони перекриваються (два `celery-beat`, довгий прогін, повторна доставка) | «захопити, потім діяти»: `select_for_update(skip_locked=True)` + `is_sent=True` до листа (див. [Реалізація](implementation.md#чому-задача-має-бути-ідемпотентною)); Beat — один екземпляр |
| Після простою воркера приходить серія «щоденних» листів, по одному щохвилини | наступне нагадування створюється в минулому (`remind_at + delta`) | `while next_at <= now: next_at += delta` |
| Лист не прийшов, у лозі `Не вдалося надіслати нагадування <id>` | SMTP недоступний; `is_sent` повернуто у `False` | виправ `EMAIL_*`; наступний прогін Beat надішле лист сам |
| Лист не прийшов, у лозі worker'а `Нагадування <id> не надіслано: у користувача <id> немає email` | у власника нотатки порожній `email`; нагадування позначено `is_sent=True` | додай email у профіль; це нагадування повторно не надсилається |
| Лист не приходить на пошту | `EMAIL_BACKEND` = `console` | дивись `docker compose logs celery-worker`; для реальної пошти — SMTP-змінні `EMAIL_*` |
| Toast не з'являється | користувач не залогінений (`302`), нагадування старше години або вже показане в цій сесії | DevTools → Network → `/reminders/check/` → JSON; очисти `sessionStorage` |
| Місячне повторення 31 січня → 1 березня | `timedelta(days=30)` замість `relativedelta(months=1)` | `relativedelta` |

## Практика { #practice }

### Розібраний приклад: що робить `send_reminder_notifications` за один прохід { #worked-example }

Ручний прогін з розділу «Перевір» — це рівно те, що робить Beat кожні 60 секунд:

```python title="notes_app/tasks.py (фрагмент)"
now = timezone.now()

with transaction.atomic():
    batch = list(
        Reminder.objects
        .select_for_update(skip_locked=True, of=('self',))
        .select_related('note__user')
        .filter(remind_at__lte=now, is_sent=False)
        .order_by('remind_at')[:batch_size]
    )
    if not batch:
        return 0
    Reminder.objects.filter(pk__in=[r.pk for r in batch]).update(is_sent=True)
    for reminder in batch:
        _schedule_next(reminder, now)

sent = 0
for reminder in batch:
    user = reminder.note.user
    if not user.email:
        logger.warning('Нагадування %s не надіслано: у користувача %s немає email', reminder.pk, user.pk)
        continue
    try:
        send_mail(
            subject=f'Нагадування: {reminder.note.title}',
            ...
            fail_silently=False,
        )
        sent += 1
    except Exception:
        logger.exception('Не вдалося надіслати нагадування %s', reminder.pk)
        Reminder.objects.filter(pk=reminder.pk).update(is_sent=False)
return sent
```

1. `select_related('note__user')` — нотатка й власник приходять одним JOIN: без нього кожна ітерація робила б ще 2 запити.
2. `select_for_update(skip_locked=True, of=('self',))` у `transaction.atomic()` — рядки `Reminder` заблоковано до коміту; паралельний прогін їх пропускає. `of=('self',)` не блокує рядки нотаток і користувачів із JOIN.
3. `is_sent=False` у фільтрі + `update(is_sent=True)` **до** відправки — наступний прохід Beat цього нагадування вже не візьме. Один `UPDATE` для всієї пачки, і змінюється лише стовпець `is_sent`.
4. `_schedule_next` для `daily` / `weekly` / `monthly` створює наступне нагадування через `get_or_create` і ніколи в минулому.
5. Листи — після коміту; помилка SMTP → лог + `is_sent=False` → повтор наступним прогоном Beat через хвилину, без ліміту спроб (Celery retry ця задача не використовує).
6. Користувач без email → `logger.warning`, нагадування лишається `is_sent=True`, щоб не братися щохвилини.

Діаграма двох прогонів, що перекриваються, — у [Реалізації](implementation.md#чому-задача-має-бути-ідемпотентною).

Чому `relativedelta`, а не `timedelta`:

```text
>>> datetime(2024, 1, 31) + relativedelta(months=1)
2024-02-29 00:00:00
>>> datetime(2024, 1, 31) + timedelta(days=30)
2024-03-01 00:00:00
```

### Зміни приклад { #modify }

1. Додай `repeat_pattern = 'yearly'` з `relativedelta(years=1)` — і в `REPEAT_CHOICES` моделі (потрібна міграція), і в `delta_map`.
2. Задача вже повертає число листів. Поверни замість нього `{"claimed": len(batch), "sent": sent}` і подивись, як змінився рядок `succeeded in ...s: ...` у лозі worker'а. Не забудь про ранній `return 0` і про тести `SendReminderIdempotencyTest`, які порівнюють результат із числом.

### Спробуй самостійно { #try-yourself }

1. **Перевірка воркера:** `docker compose up -d`, потім `docker compose logs -f celery-beat` — чекай `Sending due task send-reminders-every-minute`.
2. **Browser toast:** увійди у браузері, створи нагадування в минулому (як у розділі «Перевір»), відкрий `/notes/` — toast з'являється внизу праворуч після першого запиту до `/reminders/check/`. DevTools → Network → перевір JSON.
3. **Масштабування (дослідницьке):** що станеться з двома `celery-beat`? Чому листи не задублюються, але робота все одно подвоїться? Як запустити Beat у кількох екземплярах безпечно? Підказка: `django-celery-beat`.
4. **Перекриття вручну:** у двох `docker compose exec web python manage.py shell` відкрий `transaction.atomic()`, у першому виконай вибірку `select_for_update(skip_locked=True, of=('self',))` і не виходь з блоку; у другому повтори ту саму вибірку. Які нагадування побачить друга сесія?

**Критерії перевірки:** нове нагадування в минулому отримує `is_sent=True` протягом хвилини після старту стеку; лист видно в логах; toast показується один раз за сесію; 21 тест `test_tasks` проходить.

## Підсумок { #summary }

| Поняття | Що запам'ятати |
|---|---|
| Request → Response | view має відповісти швидко; довга робота — у фон |
| Celery | Broker (Redis DB 1) → Worker виконує задачі; Result Backend зберігає результат |
| Beat | розклад `CELERY_BEAT_SCHEDULE`; один екземпляр |
| `@shared_task` | задача не прив'язана до конкретного `app` |
| Redis DB 0 / DB 1 | Channels і Celery не змішують ключі |
| `select_related('note__user')` | один JOIN замість запитів у циклі |
| `update_fields` / `QuerySet.update()` | оновлення одного стовпця; `update()` — для всієї пачки одним запитом |
| Ідемпотентність | задача може виконатися двічі (довгий прогін, повторна доставка) — результат має бути той самий |
| `select_for_update(skip_locked=True)` | «захопити, потім діяти»: паралельний прогін пропускає заблоковані рядки |
| Побічні ефекти після коміту | `send_mail()` поза `transaction.atomic()`; помилка → `is_sent=False` + лог |
| `relativedelta` | календарні місяці, а не «30 днів» |
| Polling | `reminders.js` → `GET /reminders/check/` кожну хвилину; WebSocket тут зайвий |
| Toast UI | Bootstrap Toast, `aria-live`, `escapeHtml()`, `sessionStorage` |
| Тести | `@override_settings(EMAIL_BACKEND=locmem)` + `mail.outbox` |

## Самоперевірка { #self-check }

1. Чому не можна надсилати нагадування прямо з view?
2. Навіщо Celery окрема Redis DB?
3. Що станеться, якщо прибрати `is_sent=False` з фільтра?
4. Чому для toast'ів — polling, а не WebSocket?
5. Як тест перевіряє лист, не надсилаючи його?
6. Два воркери одночасно виконують `send_reminder_notifications`. Чому кожне нагадування отримує рівно один лист?
7. Чому `send_mail()` викликається після виходу з `transaction.atomic()`, а не всередині?

??? success "Відповіді"

    1. View живе, поки триває запит: нагадування має спрацювати в певний час, навіть коли користувача немає на сайті. До того ж SMTP може відповідати секундами — запит висів би.
    2. Channels і Celery пишуть у Redis власні ключі й списки. Окрема DB (`/1`) не дає їм перетинатися, і `FLUSHDB` однієї не зачепить іншу.
    3. Кожен прохід Beat (щохвилини) знову брав би вже надіслані нагадування — лист приходив би щохвилини.
    4. Нагадування приходять рідко, точність «до хвилини» достатня, а HTTP-запит раз на хвилину простіший за постійне з'єднання, consumer і channel layer.
    5. `locmem.EmailBackend` складає листи в `django.core.mail.outbox`; тест перевіряє `len(mail.outbox)`, `to`, `subject`.
    6. Перший воркер блокує свої рядки (`SELECT ... FOR UPDATE SKIP LOCKED`) і в тій самій транзакції ставить `is_sent=True`. Другий пропускає заблоковані рядки, а після коміту першого вже не бачить їх через фільтр `is_sent=False`.
    7. Транзакція тримає блокування рядків до коміту: повільний SMTP тримав би їх секундами. До того ж лист не можна «відкотити» — якщо надіслати його всередині транзакції, а вона потім відкотиться, лист піде, а позначки не буде.

## Що далі { #next }

**Точка росту.** Нагадування спрацьовує саме, але ціною нових процесів: вебсервер, Redis, база, Celery worker і Beat. Усі вони на ноутбуці Дмитра. Закрий кришку, і о 10:00 мамі ніхто не напише.

[Крок 9. Deployment](../09_deployment/index.md) — Docker Compose стек, nginx, ngrok, production checklist.
