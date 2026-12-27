---
title: "REST API на Django: крок 10, JSON для мобільного застосунку"
description: "У кроці 10 нотатки стають доступні як JSON, щоб їх міг показати мобільний застосунок."
---

# REST API на Django: крок 10, JSON для мобільного застосунку

**Коротко.** У кроці 10 нотатки стають доступні як JSON, щоб їх міг показати мобільний застосунок. Django REST Framework додається поверх наявних selectors і services, тому правила доступу для сайту й API однакові.

**Де ми в історії.** Тарас — мобільний розробник, і сторінки в браузері йому замало: «Дай мені JSON — покажу твої нотатки у своєму застосунку». Дмитро додає API на Django REST Framework поверх тих самих selectors і services, тож правила доступу для HTML і для JSON однакові: Тарас бачить свої нотатки й нотатки групи, а мамині — ні.

> Навчальний проєкт: **notes_chat_app** — той самий, що в Кроках 5–9.
>
> **Результат:** нотатки доступні не лише браузеру, а й програмам: `GET/POST /api/notes/`, `GET /api/notes/<id>/`, `POST /api/notes/<id>/pin/` — у JSON, з тими самими правилами доступу, що й HTML-частина.

!!! warning "Передумови"
    Перед початком переконайся, що пройдені:

    - [Крок 3. CRUD і архітектура](../03_crud_and_architecture/services_and_selectors.md) — selectors і services
    - [Крок 5. Auth і безпека](../05_auth_and_security/object_permissions.md) — IDOR і доступ через групи
    - [Крок 6. Тестування](../06_testing/index.md) — `TestCase`, запуск тестів у Docker

---

## Проблема

Застосунок задеплоєно ([Крок 9](../09_deployment/index.md)), нотатки живуть у PostgreSQL. Але дістатися до них можна лише з браузера: кожен view повертає HTML.

Тепер з'являються інші клієнти: мобільний застосунок, Telegram-бот, скрипт, що щоранку збирає закріплені нотатки. Їм HTML не потрібен — потрібен **JSON** і передбачувані адреси. А правила лишаються ті самі: Боб бачить свої нотатки й нотатки своїх груп, але не особисті нотатки Аліси.

Можна написати API на `JsonResponse` вручну, але тоді кожен ендпоінт повторює розбір тіла, перевірку полів, коди помилок і перевірку входу. Цю рутину забирає **Django REST Framework (DRF)**.

---

## Що ти вивчиш

- **Серіалізатори** — окремо «що бачить клієнт» (output) і «що клієнт може надіслати» (input)
- **`ViewSet` і роутер** — CRUD-адреси з одного класу
- **API поверх selectors і services** — жодного `Note.objects` у шарі API
- **Захист від IDOR в API** — чужа нотатка → `404`
- **`APITestCase`** — тести API з `force_authenticate`
- **Що далі:** JWT для мобільних клієнтів і кеш для важких читань

---

## Навчальний проєкт

Той самий `notes_chat_app`. У цьому кроці з'являються:

- `djangorestframework` у `requirements.txt` і `"rest_framework"` в `INSTALLED_APPS`
- `REST_FRAMEWORK` у `notes_project/settings.py`
- `notes_app/api.py` — серіалізатори й `NoteViewSet`
- маршрути `/api/` у `notes_project/urls.py`
- `notes_app/tests/test_api.py` — 4 тести, вони ж у CI (`.github/workflows/django-tests.yml`)

`selectors.py` і `services.py` **не змінюються**: API використовує те, що вже є.

---

## Архітектура результату

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    B["браузер"] --> VW["views.py<br>HTML, форми"]
    MOB["мобільний застосунок,<br>бот, скрипт"] --> API["api.py<br>NoteViewSet"]
    VW --> SEL["selectors.py<br>читання + доступ"]
    API --> SEL
    VW --> SRV["services.py<br>зміни"]
    API --> SRV
    SEL --> M["models.py"]
    SRV --> M

    class B,MOB step
    class VW,API success
    class SEL,SRV warning
    class M decision
```

Два входи — одна логіка. Якщо завтра правило доступу зміниться в selector-і, воно зміниться і для HTML, і для API.

---

## Порядок читання

1. **[Серіалізатори](serializers.md)** — встановлення DRF, `NoteOutputSerializer` і `NoteInputSerializer`
2. **[ViewSet і роутер](viewset_and_router.md)** — `NoteViewSet`, `@action pin`, `DefaultRouter`, реальні запити й відповіді
3. **[Тести API](testing.md)** — `APITestCase`, IDOR-тест, запуск у Docker і CI
4. **[Що далі: JWT і кеш](jwt_and_cache.md)** — коли сесії замало і коли база рахує те саме знову
5. **[Контрольна точка](checkpoint.md)** — перевірка, чекліст, самоперевірка

**Як працює всередині:** глава [REST API: Django REST Framework](../../06_application_architecture/drf_rest_api_full.md) — lifecycle запиту в DRF, права, типові помилки, DRF vs Django Ninja vs FastAPI.

---

## Що далі в історії

API працює: Тарас бачить нотатки у своєму мобільному застосунку. Але Дмитро помічає, що тепер більша частина нового коду — серіалізатори, JSON і перевірка вхідних даних, а шаблони й форми Тарасові не потрібні. Дмитро вирішує спробувати фреймворк, створений саме для API, — FastAPI. Історія продовжується в книзі News Hub: [маршрут нотаток на FastAPI](https://nikoriak.dev/news_hub/notes_tutorial/) — ті самі нотатки, Pydantic-схеми замість серіалізаторів і SQLAlchemy замість Django ORM.

---

**Далі →** [Серіалізатори](serializers.md) — почнемо з того, як нотатка стає JSON і як перевіряються дані, що приходять від застосунку Тараса.
