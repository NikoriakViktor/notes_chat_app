# Notes Chat App

**Українська** · [English](README.en.md)

Навчальний Django-репозиторій, який веде студента від web foundations до фінального Django-застосунку з нотатками, списками, груповим доступом і WebSocket-чатом.

### Структура документації

**Онлайн:** https://nikoriak.dev/notes_chat_app/

| Розділ | Опис |
|--------|------|
| [Книга](docs/00_getting_started/README.md) | 12 модулів: Web → Django → DB → Forms → Frontend → Architecture → Auth → Testing → Async → Linux → Deploy |
| [Notes Chat App](docs/12_final_project/README.md) | Архітектура, моделі, тести, деплоймент фінального проєкту |
| [Практика](docs/tutorials/README.md) | Туторіали та labs |
| [Довідник](docs/reference/README.md) | Cheatsheets, глосарій, troubleshooting |
| [Викладачу](docs/TEACHING_GUIDE.md) | Teaching guide, learning path |

## Навчальний маршрут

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


## Про проєкт

`Notes Chat App` показує, як виростає Django-застосунок:

- від URL routing і function-based views;
- до models, migrations, ORM і оптимізації запитів;
- до forms, templates, Bootstrap і Crispy Forms;
- до services/selectors, authentication, permissions і tests;
- до ASGI, Django Channels і WebSocket-чату;
- до мислення про Docker, Redis, PostgreSQL і deployment.

UI проєкту використовує назву `CrispyNotes`. Django project package - `notes_project`, Django app - `notes_app`.

## Можливості

| Напрям | Реалізація |
| --- | --- |
| Notes | CRUD, пошук, notebooks, tags, priority, pinned |
| Todo lists | списки, items, toggle, direct sharing |
| Shopping lists | товари, кількість, estimated price, sharing |
| Groups | створення груп, учасники, group-owned notes/shopping lists |
| Chat | real-time group chat через Django Channels |
| Auth | registration, login/logout, password change/reset templates |
| Tests | models, services, forms, views, consumers, Selenium |

## Технології

- Python 3.12 у середовищі аудиту.
- Django `>=5.2,<6.0`.
- Bootstrap 5 і Bootstrap Icons.
- `django-crispy-forms` + `crispy-bootstrap5`.
- Django Channels, Daphne, Uvicorn, `channels-redis`.
- Тільки PostgreSQL: без `DATABASE_URL` `settings.py` піднімає виняток (SQLite не використовується).
- PostgreSQL і Redis через environment variables.
- Selenium, coverage, GitHub Actions.

## Спробувати у хмарі

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/NikoriakViktor/notes_chat_app)

Потрібна адреса безкоштовної бази Neon. Покроково: [Render і Neon](docs/11_deployment/deploy_15b_render_neon.md). Демо-логіни: `demo_dmytro`, `demo_olena`, `demo_taras`, пароль `demo1234`.

## Швидкий запуск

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

## Основні URL

| URL | Призначення |
| --- | --- |
| `/` | стартова сторінка |
| `/register/` | реєстрація |
| `/accounts/login/` | login |
| `/notes/` | нотатки |
| `/todo/` | списки справ |
| `/shopping/` | списки покупок |
| `/groups/` | групи |
| `/groups/<pk>/chat/` | HTML-сторінка чату |
| `/ws/groups/<pk>/chat/` | WebSocket endpoint |
| `/api/notes/` | REST API нотаток (DRF): список, `?search=`, створення; `/api/notes/<id>/`, `/api/notes/<id>/pin/` |
| `/admin/` | Django admin |

## Архітектура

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
    Consumer --> ChannelLayer["InMemory або Redis channel layer"]
```

## Документація

Книга збирається [Zensical](https://zensical.org/) (наступник Material for MkDocs) з того самого `mkdocs.yml`.
Zensical не запускає `mkdocs-static-i18n`, тому `tools/build_site.py` збирає дві мови: українську в `site/`,
англійську (`*.en.md`, меню з `nav_translations`) у `site/en/`.

**Онлайн:** https://nikoriak.dev/notes_chat_app/

### Локальний перегляд

```bash
source .venv/bin/activate
pip install -r requirements-docs.txt
python tools/build_site.py
python -m http.server -d site 8000
```

Відкрий у браузері: **http://localhost:8000** (англійська версія — **http://localhost:8000/en/**).

Запасний варіант — MkDocs з того самого `mkdocs.yml` (з автоперезавантаженням при зміні `.md`):

```bash
pip install -r requirements-mkdocs.txt
mkdocs serve
```

### Публікація на GitHub Pages

```bash
git add mkdocs.yml requirements-docs.txt requirements-mkdocs.txt tools/build_site.py docs/ .github/workflows/docs.yml
git commit -m "docs: update documentation"
git push
```

GitHub Actions автоматично збудує сайт (Zensical) і задеплоїть у гілку `gh-pages`.
Якщо Zensical зламається: **Actions → Docs — Build & Deploy → Run workflow**, `builder` = `mkdocs`.
Статус: https://github.com/NikoriakViktor/notes_chat_app/actions

> **Перший деплой:** зайди в **Settings → Pages**, вибери Source = `gh-pages` / `/ (root)`, натисни Save.


## Демо-дані (`seed_demo_data`)

Команда заповнює базу даних реалістичними прикладами для швидкого старту та демонстрації.

### Команди

```bash
# Звичайний запуск (ідемпотентний — не дублює якщо вже є)
python manage.py seed_demo_data

# Очистити всі demo-дані і створити заново
python manage.py seed_demo_data --reset

# Дозволити запуск при DEBUG=False (production-guard bypass)
python manage.py seed_demo_data --force

# Через Docker
docker compose run --rm web python manage.py seed_demo_data
docker compose run --rm web python manage.py seed_demo_data --reset
```

### Автоматичний запуск у Docker

`SEED_DEMO_DATA=1` в `docker-compose.yml` → сідер запускається автоматично при старті контейнера через `entrypoint.sh` з прапором `--force` (обходить production-guard при `DEBUG=False`).

### Демо-користувачі

Пароль для всіх: **`demo1234`**

Демо-дані розповідають історію книги: Дмитро вчить Django і пише застосунок для себе, своєї мами й друга.

| Логін | Ім'я | Email | Хто це |
|-------|------|-------|--------|
| `demo_dmytro` | Дмитро | dmytro@demo.example.com | вчить Django, пише застосунок; власник обох груп |
| `demo_olena` | Олена (мама) | olena@demo.example.com | мама Дмитра, живе в іншому місті |
| `demo_taras` | Тарас | taras@demo.example.com | друг Дмитра, мобільний розробник |

### Демо-групи

| Назва групи | Учасники |
|-------------|----------|
| `demo_сім'я` (Сім'я) | demo_dmytro, demo_olena |
| `demo_команда` (Команда) | demo_dmytro, demo_taras |

### Що створюється

| Об'єкт | Кількість | Деталі |
|--------|-----------|--------|
| Користувачі | 3 | dmytro, olena, taras |
| Групи | 2 | Сім'я, Команда |
| Теги | 14 | у кожного свої: Дмитро 6, Олена 4, Тарас 4 |
| Записники | 7 | Дмитро 3 (Вчу Django, Сім'я, Особисте), Олена 2, Тарас 2 |
| Нотатки | 22 | Дмитро 10, Олена 6, Тарас 6; з тегами, пріоритетами, закріпленими; 7 групових |
| Нагадування | 10 | минулі (вже надіслані) і майбутні, у тому числі «Прийом у лікаря о 10:00» |
| Списки справ | 5 | з items і sharing між юзерами («Справи для мами», «API для Тараса») |
| Список покупок | 4 | з цінами і кількостями; «Продукти на тиждень» і «Ліки для мами» — у групі «Сім'я» |
| Повідомлення чату | 30 | 20 у «Команді» (Тарас просить JSON) і 10 у «Сім'ї» («Я вже купила молоко!») |

### Теги

Дмитро: `django` · `сім'я` · `ідеї` · `важливо` · `перечитати` · `особисте`
Олена: `рецепти` · `здоров'я` · `сім'я` · `важливо`
Тарас: `ідеї` · `mobile` · `api` · `важливо`

### Нотатки

Дмитро:

- Чому я пишу свій застосунок нотаток *(django, важливо — pinned)*
- Django: шлях запиту *(django)*
- ORM: Note, Notebook, Tag *(django, перечитати — pinned)*
- Групи: спільне з мамою й Тарасом *(django, ідеї)*
- Channels: чат групи *(django)*
- Рецепт маминого борщу *(сім'я — pinned, у групі «Сім'я»)*
- Документи для мами *(сім'я, важливо — у групі «Сім'я»)*
- Подарунки на день народження *(сім'я, ідеї — особиста)*
- Тарас просить JSON *(ідеї, django — pinned, у групі «Команда»)*
- Плани на вихідні *(особисте)*

Олена: Прийом у лікаря *(пріоритет 4, pinned, у групі «Сім'я»)*, Ліки, Сирники для Дмитра *(у групі «Сім'я»)*, Дні народження, Комунальні платежі, Варення на зиму.

Тарас: Мобільний клієнт для нотаток Дмитра *(pinned, у групі «Команда»)*, Офлайн-режим, Чекліст перед релізом, Питання до API Дмитра *(у групі «Команда»)*, Голосові нотатки для Олени, Стендап із замовником.

### Ідемпотентність

Повторний запуск `seed_demo_data` (без `--reset`) **не дублює** дані — використовується `update_or_create` за username / title. Безпечно запускати декілька разів.

Для повного скидання демо-даних (тільки `demo_*` об'єкти, без торкання даних реальних юзерів):

```bash
python manage.py seed_demo_data --reset
```

## ngrok — публічний доступ ззовні

[ngrok](https://ngrok.com) створює захищений тунель від публічного URL до твого локального порту 80 (nginx).
Зручно щоб показати проєкт без деплою або протестувати вебхуки.

Твій статичний домен: **`https://fawn-natural-mayfly.ngrok-free.app`**

### Варіант 1: через Docker Compose (рекомендовано)

Додай у `.env`:

```env
NGROK_AUTHTOKEN=your_ngrok_authtoken_here
NGROK_DOMAIN=fawn-natural-mayfly.ngrok-free.app
```

> **Важливо:** якщо ngrok вже запущений локально (`ngrok http 80`) — зупини його перед `docker compose up`. Один статичний домен не може бути активним двічі (помилка `ERR_NGROK_334`).

Запусти:

```bash
docker compose up -d
```

ngrok-сервіс підніметься автоматично і прокине тунель до nginx:80.
Веб-інтерфейс ngrok: **http://localhost:4040**

**Архітектура мережі:** всі сервіси знаходяться в одній явній Docker-мережі `app-net`. ngrok стартує тільки після того, як nginx пройде health check (`GET /accounts/login/ → 200`), що усуває помилку `ERR_NGROK_8012` (не міг резолвити hostname `nginx`).

### Варіант 2: локально (без Docker)

Спочатку запусти стек (`docker compose up -d`), потім у окремому терміналі:

#### Linux

```bash
# Встановлення
curl -sSL https://ngrok-agent.s3.amazonaws.com/ngrok.asc \
  | sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null \
  && echo "deb https://ngrok-agent.s3.amazonaws.com bookworm main" \
  | sudo tee /etc/apt/sources.list.d/ngrok.list \
  && sudo apt update && sudo apt install ngrok

# Авторизація
ngrok config add-authtoken YOUR_AUTHTOKEN

# Запуск
ngrok http --url=fawn-natural-mayfly.ngrok-free.app 80
```

#### macOS

```bash
# Встановлення
brew install ngrok

# Авторизація
ngrok config add-authtoken YOUR_AUTHTOKEN

# Запуск
ngrok http --url=fawn-natural-mayfly.ngrok-free.app 80
```

#### Windows

```powershell
# Встановлення через winget
winget install ngrok

# Авторизація
ngrok config add-authtoken YOUR_AUTHTOKEN

# Запуск
ngrok http --url=fawn-natural-mayfly.ngrok-free.app 80
```

> Токен знаходиться в [ngrok Dashboard → Your Authtoken](https://dashboard.ngrok.com/get-started/your-authtoken). Зберігай його як пароль, не комітти в git.

## Тести

```bash
docker compose run --rm web python manage.py check
docker compose run --rm web python manage.py test
```

Async HTTP demo modules у поточному working tree відсутні і не описуються як активна feature. Реальний async-компонент проєкту - WebSocket chat через ASGI, Channels і `GroupChatConsumer`.

## Docker stack

Повний стек працює через `docker compose up --build`:

| Сервіс | Роль |
|--------|------|
| `db` (PostgreSQL 16) | база даних |
| `redis` (Redis 7) | channel layer для WebSocket і broker для Celery |
| `web` (Uvicorn/ASGI) | Django-застосунок на порту 8001 |
| `nginx` (1.27) | reverse proxy на порту 80, роздає staticfiles |
| `celery-worker` | Celery worker для фонових задач (`notes_app/tasks.py`) |
| `celery-beat` | Celery beat — планувальник періодичних задач |
| `ngrok` | публічний тунель → nginx:80 (profile `tunnel`) |
| `selenium` | Chrome для E2E-тестів (profile `test`) |
| `selenium-tests` | одноразовий запуск Selenium E2E-тестів (profile `test`) |

Всі сервіси підключені до спільної bridge-мережі `app-net`. Ланцюг залежностей зі health checks: `db` → `redis` → `web` → `nginx` → `ngrok`.

## Подальший розвиток

- Винести `SECRET_KEY` і `ALLOWED_HOSTS` у environment variables.
- Додати production-ready logging і monitoring.
- Якщо потрібно повернути async HTTP demo, відновити `async_views.py`, `async_selectors.py`, `async_services.py` разом із routes.
