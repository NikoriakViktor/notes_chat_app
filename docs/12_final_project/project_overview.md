---
title: "Django-застосунок для нотаток: функції, ролі, технології"
description: "Застосунок дає змогу вести нотатки, справи й списки покупок, ділитися ними в групі та писати в спільний чат."
---

# Django-застосунок для нотаток: функції, ролі, технології

**Коротко.** Застосунок дає змогу вести нотатки, справи й списки покупок, ділитися ними в групі та писати в спільний чат. Працює на Django 5.2, PostgreSQL, Redis, Channels і Celery, запускається через Docker Compose.

Що вже є: усі кроки маршруту пройдено, і `notes_chat_app` працює. Що додає ця сторінка: **погляд згори** — ролі, стек і патерни застосунку на одній сторінці.

`notes_chat_app` — навчальний Django-застосунок, який поєднує в одному codebase всі ключові теми книги: CRUD, автентифікація, ділення через групи, тестування і real-time чат.

---

## Проблема, яку вирішує

Початківцям часто важко побачити, як окремі теми Django складаються в один цілісний застосунок. Цей проєкт демонструє всі шари — від моделей до WebSocket — на єдиному codebase.

---

## Ролі користувачів

| Роль | Можливості |
|------|-----------|
| Anonymous | `index`, `register`, `login` |
| Authenticated | керує своїми нотатками, todo, shopping lists, записниками, тегами |
| Group member | бачить group-notes і group-shopping-lists, пише у group chat |

---

## Що реалізовано

| Домен | Можливості |
|-------|-----------|
| Нотатки | CRUD, пін, архів, пріоритет (1–4), теги, записники, нагадування |
| Todo lists | CRUD, позначення виконання, порядок (`order_position`), sharing з користувачами |
| Shopping lists | CRUD, одиниці виміру, ціна, `is_purchased`, group sharing і `shared_with` |
| Групи | create, members management, group chat |
| Real-time чат | WebSocket (Channels), Redis channel layer, збереження в БД, 50 останніх повідомлень при підключенні |
| Автентифікація | registration, login/logout, password change (Django built-in) |

---

## Технологічний стек

| Технологія | Роль |
|-----------|------|
| Django 5.2 | Web framework |
| Django Channels 4 | WebSocket / ASGI |
| Uvicorn | ASGI server |
| PostgreSQL 16 | БД |
| Redis 7 | Channel layer (DB 0), Celery broker (DB 1) |
| Celery 5 (worker + beat) | Фонові задачі: email-нагадування |
| Nginx 1.27 | Reverse proxy |
| Docker Compose | Оркестрація |
| Crispy Forms + Bootstrap 5 | UI |
| Selenium | E2E тести |
| GitHub Actions | CI |

---

## Архітектурні патерни

| Патерн | Де |
|--------|----|
| Services / Selectors | `services.py`, `selectors.py` |
| Thin views | `views.py` викликає forms → selectors → services |
| ASGI ProtocolTypeRouter | `asgi.py` |
| `database_sync_to_async` | `consumers.py` |
| `TransactionTestCase` для async tests | `test_consumers.py` |
| Q-filter scoped queryset | `selectors.py` |

---

## Що не реалізовано

| Компонент | Причина |
|-----------|---------|
| DRF / REST API | фокус книги на templates |
| Async HTTP views | `async_views.py` відсутній у поточному working tree |
| Production hardening | потребує доопрацювань (SECRET_KEY, DEBUG, HTTPS) |

---

## Репозиторій

```text
notes_chat_app/
├── notes_project/          ← Django project (settings, urls, asgi, routing)
├── notes_app/              ← Django app
│   ├── models.py           ← 10 моделей
│   ├── views.py
│   ├── forms.py
│   ├── selectors.py
│   ├── services.py
│   ├── consumers.py        ← GroupChatConsumer
│   ├── tasks.py            ← Celery: send_reminder_notifications
│   ├── tests/              ← 7 test files
│   ├── templates/
│   └── static/
├── templates/              ← base templates
├── docker-compose.yml
├── Dockerfile
├── entrypoint.sh
├── requirements.txt
└── .env.example
```

---

**Далі →** [Архітектура](architecture.md) — з чого складається застосунок і хто за що відповідає.
