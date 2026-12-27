---
title: "Демо-дані в Django: власна команда seed і перший вхід"
description: "Щоб після запуску застосунок не був порожній, напиши команду manage.py, яка створює користувачів і записи."
---

# Демо-дані в Django: власна команда seed і перший вхід

**Коротко.** Щоб після запуску застосунок не був порожній, напиши команду `manage.py`, яка створює користувачів і записи. Тут це `python manage.py seed_demo_data`: вона додає трьох користувачів, нотатки, групу й повідомлення чату.

Що вже є: стек і тести в Docker. Що додає ця сторінка: **демо-дані** — команда `seed_demo_data` з користувачами Дмитра, Олени й Тараса.

> **`seed_demo_data`** — Django management command що заповнює БД демо-даними для розробки.
> Дозволяє відразу побачити застосунок з реальними нотатками, групами і чатом.

---

## Навіщо seed data

**Проблема:** при першому `docker compose up` БД порожня. Ти бачиш порожній застосунок — нема нотаток, нема груп, чат мовчить. Важко показати, як виглядає реальний застосунок і важко перевірити групові функції.

**Рішення:** seed command створює реалістичні демо-дані:

- 3 юзери з паролями — можна одразу залогінитись
- Групи з учасниками — можна тестувати групові нотатки і чат у різних вкладках
- Різні типи нотаток (особисті, групові, закріплені, з нагадуваннями) — видна вся функціональність
- Повідомлення у групових чатах — чат не виглядає порожнім

---

## Що створює `seed_demo_data`

### Юзери

Демо-дані розповідають історію книги: Дмитро пише застосунок для себе, своєї мами Олени і друга Тараса.

| Логін | Пароль | Хто це |
|-------|--------|------|
| `demo_dmytro` | `demo1234` | Дмитро — вчить Django, пише застосунок. Учасник і власник груп «Сім'я» та «Команда» |
| `demo_olena` | `demo1234` | Олена — мама Дмитра, живе в іншому місті. Учасниця «Сім'ї» |
| `demo_taras` | `demo1234` | Тарас — друг Дмитра, мобільний розробник. Учасник «Команди» |

Кожен юзер має свій `UserProfile` (часовий пояс `Europe/Kyiv`).

### Групи та учасники

| Група | Учасники |
|-------|---------|
| `demo_сім'я` ("Сім'я") | dmytro, olena |
| `demo_команда` ("Команда") | dmytro, taras |

У БД група зберігається під назвою з префіксом `demo_` (саме цей префікс використовує `--reset`). Перший учасник — власник групи (`GroupOwnership`), тож обома групами керує Дмитро. Дмитро бачить групові нотатки і чат обох груп; Олена — лише «Сім'ї», Тарас — лише «Команди». Олена і Тарас не бачать нічого спільного одне одного.

### Нотатки кожного юзера

У кожного свій набір нотаток:

| Тип | Дмитро | Олена | Тарас |
|-----|--------|-------|-------|
| Усього | 10 (пріоритети 1–3) | 6 (пріоритети 1–4) | 6 (пріоритети 1–3) |
| Закріплені (`is_pinned=True`) | 4 | 2 | 1 |
| Нагадування (`Reminder`) | 4 | 4 | 2 |
| Групові | 3 (2 у «Сім'ї», 1 у «Команді») | 2 (у «Сім'ї») | 2 (у «Команді») |

Приклади: у Дмитра — «Чому я пишу свій застосунок нотаток», «ORM: Note, Notebook, Tag», «Рецепт маминого борщу» (у «Сім'ї»), «Тарас просить JSON» (у «Команді»); в Олени — «Прийом у лікаря» (пріоритет 4, у «Сім'ї»), «Сирники для Дмитра»; у Тараса — «Мобільний клієнт для нотаток Дмитра», «Питання до API Дмитра».

Нагадування ставляться на конкретну годину за Києвом. Два з них уже в минулому («Здати аналізи натщесерце» в Олени, «Подзвонити мамі перед поїздкою» в Дмитра) і створюються з `is_sent=True`, тож Celery їх не надсилає. Решта — в майбутньому, зокрема «Прийом у лікаря о 10:00 — взяти паспорт і направлення» і щоденне «Випити таблетку від тиску».

### Інші дані

- **Notebooks:** Дмитро — «Вчу Django» (default), «Сім'я», «Особисте»; Олена — «Домашнє» (default), «Здоров'я»; Тарас — «Ідеї застосунків» (default), «Робота»
- **Tags:** у кожного свої, з кольорами: у Дмитра `django`, `сім'я`, `ідеї`, `важливо`, `перечитати`, `особисте`; в Олени `рецепти`, `здоров'я`, `сім'я`, `важливо`; у Тараса `ідеї`, `mobile`, `api`, `важливо`
- **TodoList:** 5 списків, у кожному перші два TodoItems виконані. «Справи для мами» Дмитро поділив з Оленою (`shared_with`), «API для Тараса» — з Тарасом, а Тарас поділив з Дмитром «Мобільний клієнт нотаток»
- **ShoppingList:** 4 списки, у кожному перший товар куплений. «Продукти на тиждень» Олени (молоко вже куплене) і «Ліки для мами» Дмитра — у групі «Сім'я»; «Субота: кодимо разом» Тараса — у «Команді»; «Для дому» Дмитра — особистий
- **ChatMessages:** 20 повідомлень у «Команді» (Тарас просить JSON для свого застосунку) і 10 у «Сім'ї» («Я вже купила молоко!»)

---

## `SEED_DEMO_DATA=1` при старті

Коли `SEED_DEMO_DATA=1` встановлено у `.env`, seed виконується автоматично при кожному `docker compose up` через `entrypoint.sh`:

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
    # ↑ Якщо .env не містить SEED_DEMO_DATA — default 1 (seed увімкнений)
    SEED_DEMO_RESET: ${SEED_DEMO_RESET:-0}
```

```bash
# .env:
SEED_DEMO_DATA=1   # вмикає автосід при кожному docker compose up
```

---

## Команди

```bash
# Перший запуск (SEED_DEMO_DATA=1 у .env → автоматично при docker compose up):
docker compose up

# Вручну — перший раз (БД порожня):
docker compose exec web python manage.py seed_demo_data

# Вручну — скидання і повторне заповнення (БД вже є):
docker compose exec web python manage.py seed_demo_data --reset
# --reset: видаляє всіх demo_* юзерів і пов'язані дані → сіде заново

# Без стека (окремий контейнер — тільки якщо БД вже має дані з попереднього up):
docker compose run --rm web python manage.py seed_demo_data
```

!!! note "`--force` у entrypoint.sh"
    `entrypoint.sh` запускає `seed_demo_data --force` (або `--force --reset`, якщо `SEED_DEMO_RESET=1`).
    `--force` дозволяє виконати seed навіть при `DEBUG=False`; існуючі дані він не видаляє.
    Команда ідемпотентна (`update_or_create`), тому повторний запуск не створює дублікатів.
    `--reset` спочатку видаляє demo дані, потім сідує знову.

---

## Перевірити що seed спрацював

```bash
# Швидка перевірка через shell:
docker compose exec web python manage.py shell -c "
from django.contrib.auth.models import User
from notes_app.models import Note, ChatMessage
from django.contrib.auth.models import Group

print('Users:', User.objects.count())
print('Notes:', Note.objects.count())
print('Groups:', Group.objects.count())
print('ChatMessages:', ChatMessage.objects.count())
"

# Очікуваний вивід:
# Users: 3
# Notes: 22
# Groups: 2
# ChatMessages: 30 (або більше)
# (на чистій БД; команда також сама друкує підсумок після seed)
```

```bash
# Або напряму у PostgreSQL:
docker compose exec db psql -U notes_user -d notes_db -c "
SELECT username FROM auth_user WHERE username LIKE 'demo_%';
"
#  demo_dmytro
#  demo_olena
#  demo_taras
```

---

## Тестування групових функцій з двома акаунтами

Seed дозволяє тестувати реальні сценарії:

### Сценарій: групова нотатка

```
1. Браузер 1: залогінись як demo_dmytro
2. Браузер 2 (або Private): залогінись як demo_olena
3. Дмитро: відкрий нотатку «Рецепт маминого борщу» з групи "Сім'я"
4. Олена: відкрий ту саму нотатку (видна через group membership)
```

### Сценарій: груповий чат у реальному часі

```
1. Браузер 1: demo_olena → Groups → "demo_сім'я" → Chat
2. Браузер 2: demo_dmytro → Groups → "demo_сім'я" → Chat
3. Олена: введи «Я вже купила молоко!» → Enter
4. Дмитро: повідомлення з'являється миттєво (WebSocket!)
```

### Сценарій: ізоляція даних

```
1. demo_taras: намагається відкрити особисту нотатку demo_dmytro «Подарунки на день народження»
2. → 404 (нотатка не належить Тарасові і не прив'язана до спільної групи)
3. demo_olena: намагається відкрити нотатку demo_dmytro
4. → 404 якщо особиста нотатка чи нотатка «Команди», 200 якщо з "Сім'ї"
```

---

## `.env` конфігурація для dev

```bash
# .env (скопіюй з .env.example)

POSTGRES_DB=notes_db
POSTGRES_USER=notes_user
POSTGRES_PASSWORD=notes_password_dev

SECRET_KEY=dev-secret-key-not-for-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

REDIS_URL=redis://redis:6379/0
DATABASE_URL=postgres://notes_user:notes_password_dev@db:5432/notes_db

# Seed demo data при кожному docker compose up:
SEED_DEMO_DATA=1

# ngrok (потрібен тільки для публічного доступу)
NGROK_AUTHTOKEN=          # отримати на ngrok.com
NGROK_DOMAIN=             # твій static domain (ngrok free tier: 1 static domain)
```

Скопіювати шаблон:

```bash
cp .env.example .env
# Відредагуй: додати NGROK_AUTHTOKEN і NGROK_DOMAIN якщо потрібно
```

---

## Debugging: коли seed не спрацьовує

### `CommandError: Demo data disabled`

```
CommandError: Demo data seeding is disabled when DEBUG=False. Use --force to override.
```

**Причина:** `seed_demo_data` перевіряє `DEBUG = True`. У production він вимкнений за замовчуванням щоб не перезаписати реальні дані.

**Рішення:** `entrypoint.sh` вже передає `--force`, тому ця помилка виникає тільки при ручному запуску без прапору.

```bash
# Правильно для ручного запуску при DEBUG=False:
docker compose exec web python manage.py seed_demo_data --force
```

### `IntegrityError: duplicate key`

Поточна команда ідемпотентна: вона використовує `update_or_create`, тому повторний запуск без `--reset` **не** дає цієї помилки. Вона можлива лише у власних seed-командах, що використовують `create()`, або якщо дані змінені вручну:

```
django.db.utils.IntegrityError: duplicate key value violates unique constraint
"auth_user_username_key"
DETAIL: Key (username)=(demo_dmytro) already exists.
```

**Рішення:**
```bash
docker compose exec web python manage.py seed_demo_data --reset
# --reset видаляє існуючих demo_ юзерів перед створенням нових
```

### БД не ініціалізована

```
django.db.utils.OperationalError: could not connect to server
```

**Причина:** спробував запустити seed перед `docker compose up` або після `docker compose down -v`.

**Рішення:**
```bash
docker compose up -d
# Дочекатись поки web container стане healthy
docker compose ps    # web: healthy?
docker compose exec web python manage.py seed_demo_data
```

---

## Demо облікові записи після seed

Після успішного seed можна відкрити `http://localhost` і залогінитись:

```
http://localhost/accounts/login/
  Username: demo_dmytro
  Password: demo1234
```

Дмитро бачить:

- Особисті нотатки з різними пріоритетами і тегами
- Закріплені нотатки вгорі списку
- Групові нотатки «Сім'ї» і «Команди» (свої, мамині й Тарасові)
- Todo списки з кількома задачами
- Shopping lists з продуктами
- Групові чати обох груп з history повідомлень

---

## У книзі

- [Частина X. Linux і DevOps](../../10_linux_and_devops/README.md) — Docker, docker compose, volume management
- [Частина XI. Deployment](../../11_deployment/README.md) — production deploy, environment variables, `.env` файли

---

## Офіційна документація

- [Django: Management Commands](https://docs.djangoproject.com/en/5.2/howto/custom-management-commands/) — як писати свої management команди
- [Django: Fixtures vs management commands](https://docs.djangoproject.com/en/5.2/howto/initial-data/) — різниця між fixtures і custom seed commands

---

**Далі →** [Development Workflow](development_workflow.md) — як з усім цим працювати щодня.
