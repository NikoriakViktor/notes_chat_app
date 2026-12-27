---
title: "Тести реального Django-проєкту: структура, класи, CI"
description: "Тести застосунку лежать у notes_app/tests/ і поділені за шарами: моделі, сервіси, форми, сторінки, чат і браузер."
---

# Тести реального Django-проєкту: структура, класи, CI

**Коротко.** Тести застосунку лежать у `notes_app/tests/` і поділені за шарами: моделі, сервіси, форми, сторінки, чат і браузер. Для чату потрібен `TransactionTestCase`, для решти вистачає `TestCase`.

Що вже є: запущений застосунок. Що додає ця сторінка: **стратегія тестування** — модулі тестів, базові класи і CI.

Тести знаходяться у `notes_app/tests/`.

---

## Тестові модулі

| Файл | Базовий клас | Що тестує |
|------|-------------|-----------|
| `test_models.py` | `TestCase` | constraints, `__str__`, deletion behavior (CASCADE/SET_NULL) |
| `test_services.py` | `TestCase` | create/update/delete операції, security (масове призначення тегів), бізнес-правила |
| `test_forms.py` | `TestCase` | валідація, scoped queryset у form fields (Tag, Notebook для поточного user) |
| `test_views.py` | `TestCase` | HTTP статуси, redirect, IDOR захист, `force_login` |
| `test_consumers.py` | `TransactionTestCase` | WebSocket connect, receive, disconnect, auth |
| `test_tasks.py` | `TestCase` | Celery-задача нагадувань, email, повторення, JSON endpoint |
| `test_selenium.py` | `StaticLiveServerTestCase` / `ChannelsLiveServerTestCase` | E2E browser flows через Chrome |

---

## Чому `TransactionTestCase` для consumers

`TestCase` тримає кожен тест в одній незавершеній транзакції, автокоміт у ній вимкнено.
`database_sync_to_async` до й після кожного запиту закриває «старі» з'єднання, а таке з'єднання Django вважає непридатним. Разом із ним зникає транзакція тесту: `InterfaceError: connection already closed`.

`TransactionTestCase` не загортає тест у транзакцію: дані справді збережено, і `transaction.on_commit()` спрацьовує.

`setUp` у `TransactionTestCase` — **sync**, не async: Django test cases не викликають `asyncSetUp` (це API `unittest.IsolatedAsyncioTestCase`), тому підготовку даних робимо у звичайному `setUp`, навіть коли самі тести `async def`.

---

## Запуск тестів

### Unit, integration і consumer тести

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_models \
  notes_app.tests.test_services \
  notes_app.tests.test_forms \
  notes_app.tests.test_views \
  notes_app.tests.test_consumers \
  -v 2
```

### Selenium E2E

```bash
docker compose up -d
docker compose exec web python manage.py test \
  notes_app.tests.test_selenium \
  -v 2
```

!!! warning "exec, не run"
    Selenium контейнер звертається до `web` контейнера за мережевим аліасом `web`.  
    `docker compose run --rm web` створює **окремий** контейнер без цього аліасу.

### Усі тести (крім Selenium)

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_models notes_app.tests.test_services \
  notes_app.tests.test_forms notes_app.tests.test_views \
  notes_app.tests.test_consumers notes_app.tests.test_tasks -v 2
```

---

## Що покривається

| Тема | Де |
|------|----|
| Deletion behavior (CASCADE/SET_NULL) | `test_models.py` |
| IDOR: неможливість доступу до чужої нотатки | `test_views.py`, `test_services.py` |
| Mass assignment: tag filtering по user | `test_services.py` |
| Form queryset scoping (Tag, Notebook) | `test_forms.py` |
| WebSocket auth (анонімний → close 4001, не учасник → 4003, групи немає → 4004) | `test_consumers.py` |
| WebSocket group membership check | `test_consumers.py` |
| E2E: login, create note, chat | `test_selenium.py` |

---

## CI

GitHub Actions: `.github/workflows/django-tests.yml`.

Watches: `notes_app/**`, `notes_project/**`.

Job 1 (unit+integration) → Job 2 (Selenium, тільки якщо Job 1 ✅).

---

**Далі →** [Деплоймент](deployment.md) — стан деплою і що ще треба для production.
