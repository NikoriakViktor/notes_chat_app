---
title: "Django tutorial українською: 10 кроків від нуля до деплою"
description: "Це покроковий туторіал із Django: від встановлення й першої сторінки до застосунку з входом, тестами, чатом, Docker і REST API."
---

# Django tutorial українською: 10 кроків від нуля до деплою

**Коротко.** Це покроковий туторіал із Django: від встановлення й першої сторінки до застосунку з входом, тестами, чатом, Docker і REST API. Кожен крок додає одну можливість і лишає робочий застосунок. Потрібне лише знання Python.

Цей маршрут проведе тебе від порожньої директорії до production-ready Django-застосунку з WebSocket-чатом, Docker Compose, автентифікацією та CI.

Кожен крок вирішує **одну конкретну проблему** і залишає після себе робочий застосунок.

---

## Історія маршруту

Цей маршрут іде за Дмитром. На дворі 2021 рік; Дмитро знає Python, але Django ще не знає. Його нотатки розкидані: папірці на холодильнику, «Збережене» в месенджері, три різні застосунки, а список покупок для мами Олени губиться в листуванні, яке ніхто не перечитує. Дмитро вирішує зробити своє місце для нотаток — і заодно вивчити Django. Кроки 1–4 він проходить на маленьких навчальних проєктах, а з кроку 5 будує справжній застосунок, яким користуються мама й друг Тарас. Кожен крок починається з того, що в Дмитра щось болить, — колонка «Що болить Дмитрові» в [зведеній таблиці](#зведена-таблиця-кроків).

---

## Карта маршруту

```mermaid
flowchart LR
    subgraph PREP["Підготовка"]
        direction TB
        S0["0 · Середовище<br>Python, pyenv, Docker"]
    end
    subgraph SOLO["Кроки 1–4: окремі навчальні проєкти"]
        direction TB
        S1["1 · Hello Django<br>hello_project"] --> S2["2 · Перша модель<br>bootstrap_notes"] --> S3["3 · CRUD + arch<br>notes_project"] --> S4["4 · Forms + UI<br>crispy_notes"]
    end
    subgraph APP["Кроки 5–10: notes_chat_app"]
        direction TB
        S5["5 · Auth"] --> S6["6 · Тести"] --> S7["7 · WebSocket"] --> S8["8 · Celery"] --> S9["9 · Deployment"] --> S10["10 · REST API"]
    end
    PREP --> SOLO --> APP

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    class S0 step;
    class S1,S2,S3,S4 decision;
    class S5,S6,S7,S8,S9,S10 success;
```

Кроки 1–4 — standalone навчальні проєкти.
Кроки 5–10 — розвиток **notes_chat_app** (фінальний production-застосунок).

---

## Проєкти маршруту

```text
hello_project        ← Крок 1  — views, перша модель, Django Admin, SQLite
bootstrap_notes      ← Крок 2  — ModelForm, CRUD, Bootstrap 5
notes_project        ← Крок 3  — CRUD, selectors/services, PostgreSQL
crispy_notes         ← Крок 4  — ModelForm, Bootstrap 5, template inheritance
notes_chat_app       ← Кроки 5–10 — auth, testing, WebSocket, Celery, Docker, CI, REST API
```

Кожен standalone-проєкт — **окремий репозиторій**, не гілка notes_chat_app.
Він показує лише ту концепцію, яка потрібна на цьому кроці.

---

## Зведена таблиця кроків

| # | Назва | Що болить Дмитрові | Проєкт | Нова концепція | Knowledge | Критерій завершення |
|--:|-------|--------------------|--------|---------------|-----------|---------------------|
| 0 | [Середовище](#крок-0-середовище) | хоче вивчити Django — з чого почати? | — | Python, pyenv, Docker | — | `python -c "import django; print(django.__version__)"` |
| 1 | [Hello Django](#крок-1-hello-django) | не розуміє, як браузер говорить із сервером | hello_project | MTV, URLconf, HttpResponse | I, II | `curl http://127.0.0.1:8000/` → 200 |
| 2 | [Перша модель](#крок-2-перша-модель) | додати нотатку можна лише в адмінці | bootstrap_notes | модель і міграції докладно, ModelForm, CRUD, PRG | III, IV | нотатка, створена через `/notes/new/` |
| 3 | [CRUD + arch](#крок-3-crud-і-архітектура) | блокноти й теги, а views розпухли від логіки | notes_project | selectors/services, PostgreSQL | VI | unit TestCase проходить |
| 4 | [Forms + UI](#крок-4-форми-та-bootstrap) | з телефона форму заповнювати незручно, а дані для меню передає кожен view | crispy_notes | ModelForm, Bootstrap 5 | IV, V | crispy форма у браузері |
| 5 | [Auth + безпека](#крок-5-автентифікація-та-безпека) | мама й Тарас теж хочуть користуватися — кожен має бачити своє | notes_chat_app | IDOR, Q-filter, Groups | VII | IDOR-тест падає без fix, проходить після |
| 6 | [Тестування](#крок-6-тестування) | його зміна може зламати мамин список покупок | notes_chat_app | TransactionTestCase, Selenium | VIII | 200+ тестів зелені |
| 7 | [WebSocket](#крок-7-async-та-websocket) | «Я вже купила молоко!» — дзвінки замість повідомлень у чаті | notes_chat_app | Channels, Redis, ASGI | IX | consumer-тест проходить |
| 8 | [Celery](#крок-8-celery-та-фонові-задачі) | мама забула про «прийом у лікаря о 10:00» | notes_chat_app | Celery Worker, Beat, Redis broker, HTTP polling | VI | нагадування надходять по email + toast у браузері |
| 9 | [Deployment](#крок-9-deployment-та-ci) | застосунок живе лише на ноутбуці | notes_chat_app | Docker Compose, Nginx, CI | X | GitHub Actions: green |
| 10 | [REST API](#крок-10-rest-api) | Тарас: «Дай мені JSON» для мобільного застосунку | notes_chat_app | DRF: серіалізатори, ViewSet, роутер; далі JWT і кеш | VI, VII | `test_api` — 4 тести зелені |

---

## Сходи складності { #growth }

Кожен крок додає одне вміння й лишає одну нестачу. Саме з неї починається наступний крок.

| Крок | Що застосунок уже вміє | Точка росту: чого бракує |
|--:|---|---|
| 1 | сторінка, таблиця з нотатками, адмінка | нотатку додає лише адміністратор |
| 2 | форма, створення, зміна, видалення | одна таблиця: блокнотів і тегів немає |
| 3 | блокноти, теги, зв'язки; читання й запис окремо від views | кожен view сам збирає дані для меню, форма незручна з телефона |
| 4 | спільний каркас, меню, зручні форми | нотатку відкриє будь-хто, хто знає адресу |
| 5 | вхід, власник, групи | правила доступу перевірено руками, один раз |
| 6 | тести бережуть кожне правило | нове видно лише після оновлення сторінки |
| 7 | чат групи наживо | код працює, лише коли хтось відкрив сайт |
| 8 | нагадування спрацьовують самі | усе живе на ноутбуці |
| 9 | сервер працює без ноутбука | сервер віддає лише HTML, застосунку потрібен JSON |
| 10 | JSON за тими самими правилами доступу | токени й кеш для API: дві вправи наприкінці |

---

## Крок 0. Середовище

**Проблема:** нічого не запускається.

**Що встановлюємо:** Python (через pyenv), Git, Docker Desktop, VS Code + Python extension.

**Перевірка:**

```bash
python --version        # 3.12.x
docker version          # Engine: 24+
git --version           # 2.x
python -c "import django; print(django.__version__)"  # 5.2.x
```

**Нові концепти:** virtual environment, PATH, Docker daemon.

---

## Крок 1. Hello Django

> **Крок 1:** [Перший Django-проєкт: сторінка, модель і адмінка за крок 1](01_hello_django/index.md) · **Давня версія:** [01 — Перша Django-сторінка](01_first_django_page.md) · [README_1](README_1.md)

**Проблема:** як змусити браузер отримати відповідь від Python?

**Що будуємо:** `hello_project` — порожній Django-проєкт з одним view.

```bash
django-admin startproject hello_project .
python manage.py runserver
```

**Архітектура на цьому кроці:**

```
Browser → urls.py → view function → HttpResponse
```

**Нові концепти:** MTV, URLconf, `HttpResponse`, `DEBUG`, `INSTALLED_APPS`.

**Типові помилки:**

- `ModuleNotFoundError: No module named 'django'` — не активований virtual environment
- `Error: That port is already in use` — запущено інший `runserver`

**Notes Chat App:** аналогічна структура `notes_project/urls.py` → `notes_app/views.py`, але 15+ views замість одного.

---

## Крок 2. Перша модель

> **Крок 2:** [Django CRUD з Bootstrap 5: крок 2, застосунок нотаток](02_first_model/index.md) · **Давня версія:** [02 — Перша модель](02_first_model_tutorial.md) · [README_2](README_2.md)

**Проблема:** нотатки є в базі, але додати чи змінити їх можна лише в адмінці.

**Що будуємо:** `bootstrap_notes` — модель `Note` з міграціями, форма `NoteForm`, сторінки створення, зміни й видалення.

```python
class Note(models.Model):
    title   = models.CharField(max_length=200)
    content = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
```

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

**Архітектурна зміна:** HTTP stateless → дані зберігаються у SQLite між запитами.

**Нові концепти:** `models.Model`, migration graph, `__str__`, `ForeignKey`, `on_delete`, Django Admin, QuerySet.

**Типові помилки:**

- Забути `makemigrations` після зміни моделі
- `IntegrityError: NOT NULL constraint` — обов'язкове поле без default

**Notes Chat App:** `notes_app/models.py` має 10 моделей з ForeignKey, M2M та `on_delete=CASCADE` / `SET_NULL`. SQLite замінено PostgreSQL починаючи з Кроку 3.

---

## Крок 3. CRUD і архітектура

> **Крок 3:** [Архітектура Django-проєкту: крок 3, моделі й PostgreSQL](03_crud_and_architecture/index.md) · **Давня версія:** [03 — CRUD](03_crud.md) · [README_3](README_3.md) · **CBV:** [README_4](README_4.md)

**Проблема:** view стає жирним — ORM-запити, validation і HTTP-логіка змішані в одній функції.

**Що будуємо:** `notes_project` — CRUD з `selectors.py` та `services.py`, PostgreSQL.

**Як до цього доходить код:**

```text
def note_list(request):
    notes = Note.objects.filter(user=request.user)  # ORM у view
    ...

# Дублюється у 5 views → витягуємо:

# selectors.py
def get_notes_for_user(user):
    return Note.objects.filter(user=user)  # тільки читання

# services.py
def create_note(user, title, content):
    return Note.objects.create(user=user, title=title, content=content)  # тільки мутація
```

**Перехід SQLite → PostgreSQL:**

```text
SQLite: немає повноцінних FOREIGN KEY constraints, обмежений конкурентний запис
PostgreSQL: transactions, indexes, ON DELETE CASCADE/SET NULL, UNIQUE constraints
```

**Нові концепти:** PRG (Post/Redirect/Get), тонкий view, selector (read-only), service (mutation), `get_object_or_404`.

**Типові помилки:**

- Повернути lazy QuerySet з selector → `SynchronousOnlyOperation` у async-контексті
- Мутація у selector (порушення шару)
- `TypeError` якщо параметри view і service не узгоджені

---

## Крок 4. Форми та Bootstrap

> **Крок 4:** [Django дашборд: крок 4, шаблони, форми, меню збоку](04_templates_and_forms/index.md) · **Давня версія:** [04 — Шаблони + Bootstrap](04_templates_bootstrap.md) · [README_5](README_5.md)

**Проблема:** форму незручно заповнювати з телефона, а дані для меню передає кожен view.

**Що будуємо:** `crispy_notes` — `ModelForm`, crispy-forms, Bootstrap 5, SaaS dashboard.

```python
class NoteForm(forms.ModelForm):
    class Meta:
        model  = Note
        fields = ['title', 'content', 'priority']

    def clean_title(self):
        title = self.cleaned_data['title']
        if len(title) < 3:
            raise ValidationError("Заголовок занадто короткий.")
        return title
```

**Template inheritance:**

```
templates/base.html           ← DOCTYPE, head, navbar
└── templates/layouts/dashboard.html  ← sidebar, content block
    └── notes_app/note_list.html       ← конкретна сторінка
```

**FBV vs CBV:**

```text
FBV: явні if request.method == 'POST' — більше коду, але прозоріший
CBV: CreateView, UpdateView — менше boilerplate, але складніший debug
→ notes_chat_app обирає FBV для явності та гнучкості з permissions
```

**Нові концепти:** `ModelForm`, `clean_<field>`, CSRF, `{{ form|crispy }}`, `{% extends %}`, `{% block %}`, `{% include %}`.

---

## Крок 5. Автентифікація та безпека

> **Крок 5:** [Вхід користувачів у Django: крок 5, права, групи, паролі](05_auth_and_security/index.md) · **Давня версія:** [05 — Auth та безпека](05_authentication.md) · [README_6](README_6.md)

**Проблема:** будь-хто може читати і редагувати чужі нотатки (IDOR).

**Що додаємо до notes_chat_app:**

- `@login_required` — тільки автентифіковані бачать notes
- Object-level permissions — `Note.user == request.user OR group`
- `UserProfile` (1:1 до `User`)
- `Group` sharing — кілька користувачів мають спільний доступ
- Password reset flow

**IDOR-атака і захист:**

```python
# ВРАЗЛИВО: перевірено тільки login, не ownership
@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)  # будь-яка нотатка!
    ...

# БЕЗПЕЧНО: Q-filter за власником і групою
def get_note_for_user(pk, user):
    user_groups = user.groups.all()
    return get_object_or_404(
        Note,
        Q(pk=pk) & (Q(user=user) | Q(group__in=user_groups))
    )
```

**Нові концепти:** `request.user`, `login_required`, sessions, `UserProfile`, `Q` objects, IDOR, `AbstractBaseUser`, password hashing, `authenticate()`.

**Типові помилки:**

- `@login_required` ≠ object-level permission → IDOR
- Перевірка `note.user == request.user` без урахування group-sharing

---

## Крок 6. Тестування

> **Крок 6:** [Тестування Django-застосунку: крок 6, від моделей до Selenium](06_testing/index.md) · **Давня версія:** [06 — Тестування](06_testing_tutorial.md) · [README_7](README_7.md)

**Проблема:** рефакторинг ламає речі, які ніхто не помітив.

**Архітектура тест-suite:**

```text
test_models.py    — перевіряємо constraints, __str__, on_delete behaviour
test_services.py  — перевіряємо return value + persistence
test_forms.py     — valid data, invalid data, custom clean_
test_views.py     — Client + force_login, status codes, redirect targets
test_consumers.py — WebsocketCommunicator + TransactionTestCase (не TestCase!)
test_selenium.py  — E2E у реальному браузері (StaticLiveServerTestCase)
```

**Критично — TransactionTestCase для consumer-тестів:**

```text
TestCase огортає кожен тест у транзакцію → rollback після тесту.
Async consumer читає БД з окремого worker-потоку —
  ця транзакція невидима йому → setUp-об'єкти «зникають».
ЗАВЖДИ використовуй TransactionTestCase для consumer-тестів.
```

**Запуск:**

```bash
# Unit + integration + consumer
docker compose run --rm web python manage.py test \
  notes_app.tests.test_models notes_app.tests.test_services \
  notes_app.tests.test_forms notes_app.tests.test_views \
  notes_app.tests.test_consumers -v 2

# Selenium E2E (потребує запущеного стеку)
docker compose up -d
docker compose exec web python manage.py test notes_app.tests.test_selenium -v 2
```

**Нові концепти:** AAA (Arrange/Act/Assert), `setUp`, `force_login`, `WebsocketCommunicator`, `StaticLiveServerTestCase`, CI YAML.

---

## Крок 7. Async та WebSocket

> **Крок 7:** [Чат на Django: крок 7, async views і WebSocket](07_async_django/index.md) · **Давня версія:** [07 — Async та WebSocket](07_async.md) · [README_8](README_8.md) · [README_9](README_9.md)

**Проблема:** HTTP request/response не підходить для real-time — 100 клієнтів = 100 requests/sec при polling.

**Як до цього доходить код:**

```text
HTTP polling
  setInterval(() => fetch('/new-messages/'), 1000)
  → 100 клієнтів = 100 запитів/сек — неефективно

WebSocket
  → одне довготривале з'єднання
  → сервер може пушити події без запиту від клієнта
  → Django Channels — ASGI-обробник для WS
  → Redis channel layer — broadcast до групи
```

**ASGI-стек:**

```
Browser WS connect
  → Nginx (proxy_pass ws://)
  → Daphne ASGI server
  → ProtocolTypeRouter (asgi.py)
  → AuthMiddlewareStack  (читає session cookie → scope["user"])
  → URLRouter (routing.py: /ws/groups/<pk>/chat/)
  → GroupChatConsumer
```

**Критичні деталі реалізації:**

```python
# asgi.py: get_asgi_application() ПЕРЕД імпортом notes_app
django.setup() → get_asgi_application() → from notes_app.consumers import ...

# consumers.py: ніколи не викликати sync ORM напряму
history = await database_sync_to_async(
    lambda: list(ChatMessage.objects.filter(group=group_pk).values(...))
)()  # list() — щоб матеріалізувати QuerySet ДО виходу з worker

# RedisChannelLayer (settings.py):
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [REDIS_URL], "socket_timeout": None},
        #                                 ^^^^^^^^^^^^^^^^^^^
        #                     None = без таймауту для idle WS
    }
}
```

**Нові концепти:** `asyncio`, coroutine, `await`, ASGI vs WSGI, `AsyncWebsocketConsumer`, channel layer, `group_send`, `database_sync_to_async`.

---

## Крок 8. Celery та фонові задачі

> **Крок 8:** [Нагадування на Django: крок 8, Celery, Redis та email](08_background_tasks/index.md) · **Давня версія:** [08 — Celery та фонові задачі](08_celery.md)

**Проблема:** Django не може надіслати email рівно о запланованому часі — view виконується лише у відповідь на запит.

**Два рівні нагадувань:**

```text
Email (Celery Worker)
  Celery Beat → кожні 60 сек → @shared_task send_reminder_notifications()
  → Reminder.filter(remind_at__lte=now, is_sent=False)
  → send_mail() → reminder.is_sent = True
  → _schedule_next() → новий Reminder якщо repeat_pattern ≠ none

Browser Toast (HTTP polling)
  reminders.js → кожні 60 сек → GET /reminders/check/
  → JsonResponse({reminders: [...]})
  → Bootstrap Toast для нових (sessionStorage — дедуплікація)
```

**Redis DB розподіл:**

```text
Redis DB 0 — Django Channels channel layer (WebSocket)
Redis DB 1 — Celery broker і result backend
```

**Docker Compose сервіси:**

```yaml
celery-worker:
  command: celery -A notes_project worker -l info --concurrency=2
celery-beat:
  command: celery -A notes_project beat -l info   # рівно 1 екземпляр!
```

**Нові концепти:** `@shared_task`, Celery Beat, broker, `CELERY_BEAT_SCHEDULE`, `relativedelta`, HTTP polling, Bootstrap Toast API, `sessionStorage`, `@override_settings(EMAIL_BACKEND=...)`, `mail.outbox`.

---

## Крок 9. Deployment та CI

> **Крок 9:** [Деплой Django через Docker: крок 9, весь стек разом](09_deployment/index.md) · **Давня версія:** [09 — Deployment](09_deployment_tutorial.md) · [README_9](README_9.md)

**Проблема:** застосунок працює тільки локально.

**Docker Compose стек:**

```yaml
services:
  db:       # PostgreSQL + PostGIS
  redis:    # канальний рівень для Channels
  web:      # Django (Daphne ASGI)
  nginx:    # reverse proxy, SSL-термінація, статика
  ngrok:    # публічний HTTPS-тунель для розробки
  selenium: # Selenium Grid для E2E тестів
```

**Production checklist:**

```text
✓ DEBUG=False
✓ SECRET_KEY — з env, не у коді
✓ DATABASE_URL — відсутність → Exception (не SQLite fallback!)
✓ ALLOWED_HOSTS — конкретні домени
✓ Static files — через Nginx, не Django
✓ DebugExceptionMiddleware — тільки якщо DEBUG=True
✓ HTTPS — CSRF_TRUSTED_ORIGINS, SESSION_COOKIE_SECURE
```

**GitHub Actions CI:**

```yaml
jobs:
  test:       # unit + integration + consumer tests
  selenium:   # E2E у Selenium Grid
```

**Нові концепти:** `Dockerfile`, multi-service `docker-compose.yml`, `ENTRYPOINT`, Nginx `proxy_pass`, `collectstatic`, `.env` файл, GitHub Actions workflow.

---

## Крок 10. REST API

> **Туторіал:** [10 — REST API](10_rest_api/index.md)

**Проблема:** нотатки доступні лише браузеру; мобільному застосунку, боту чи скрипту потрібен JSON.

**Що будуємо:** `notes_app/api.py` — DRF API нотаток **поверх наявних** selectors і services:

```text
GET  /api/notes/            список (нотатки користувача і його груп, ?search=)
POST /api/notes/            створити; власник — request.user
GET  /api/notes/<id>/       одна нотатка; чужа → 404
POST /api/notes/<id>/pin/   закріпити / відкріпити
```

**Архітектура на цьому кроці:**

```
браузер  → views.py ─┐
                     ├─► selectors.py / services.py → models.py
програма → api.py  ──┘
```

**Нові концепти:** Input/Output-серіалізатори, `viewsets.ViewSet`, `@action`, `DefaultRouter`, `APITestCase`, `force_authenticate`.

**Що далі в цьому кроці:** [JWT](../07_auth_and_security/jwt_tokens_full.md) для клієнтів без браузера і [кеш](../06_application_architecture/django_cache_full.md) для повторюваних читань — вправи з повними главами в книзі.

---

## Архітектурна еволюція за весь маршрут

| Крок | DB | Auth | Форми | Тести | Deploy | Фоновий процес |
|-----:|----|----|-------|-------|--------|----------------|
| 1 | SQLite | — | — | — | runserver | — |
| 2 | SQLite | — | Admin + ModelForm | — | runserver | — |
| 3 | PostgreSQL | — | raw HTML | TestCase | runserver | — |
| 4 | SQLite | — | ModelForm + crispy | Form tests | runserver | — |
| 5 | PostgreSQL | login_required + Q-filter | ModelForm | IDOR test | runserver | — |
| 6 | PostgreSQL | ✓ | ✓ | 200+ tests | runserver | — |
| 7 | PostgreSQL | ✓ | ✓ | + consumer | Daphne ASGI | — |
| 8 | PostgreSQL | ✓ | ✓ | + test_tasks | Daphne ASGI | Celery Worker + Beat |
| 9 | PostgreSQL | ✓ | ✓ | + Selenium | Docker + Nginx + CI | Celery Worker + Beat |
| 10 | PostgreSQL | + API (session) | + серіалізатори | + test_api | Docker + Nginx + CI | Celery Worker + Beat |

---

## Що далі

Після завершення Zero to Hero маршруту:

- **[Notes Chat App Deep Dive](../12_final_project/README.md)** — повний архітектурний розбір фінального застосунку
- **[Книга Django](../index.md)** — теоретична база для поглиблення знань
- **[Лабораторні роботи](../labs/README.md)** — практика без покрокових підказок
- **[Маршрут нотаток на FastAPI](https://nikoriak.dev/news_hub/notes_tutorial/)** — продовження історії: Дмитро пробує фреймворк, створений саме для API (книга News Hub)

---

**Далі →** [Крок 0 — Середовище](../00_getting_started/local_setup.md) — маршрут починається з робочого місця: Python, віртуальне середовище і Docker, без яких не запуститься жоден крок.
