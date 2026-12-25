# Notes Chat App — книга Django

![Логотипи Python і Django, підпис Web development, perfected](assets/img/django-web-development.webp){ width="1536" height="1024" style="height:auto;border-radius:12px" }

**Автор:** Viktor Nikoriak · текст — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.uk), код — MIT

Навчальний проєкт: від HTTP до production-ready Django застосунку з WebSocket чатом.

---

## Історія книги

2021 рік. Дмитро знає Python, але Django ще не пробував, а його нотатки розкидані всюди: папірці на холодильнику, «Збережене» в месенджері, три різні застосунки. Список покупок для мами, Олени, живе в листуванні, яке ніхто не перечитує. Тож Дмитро вирішує зробити власне місце для нотаток і заодно вивчити Django, бо в ньому вже є все потрібне: ORM, форми, автентифікація, адмінка. Застосунок росте разом із книгою: спершу нотатки з блокнотами й тегами, потім справи й спільний список покупок з мамою, далі груповий чат, де Олена пише «я вже купила молоко», і нагадування про «прийом у лікаря о 10:00». Коли ним користуються мама й друг Тарас, з'являються тести, а потім сервер, Docker і nginx, щоб усе працювало не лише на ноутбуці Дмитра. Наприкінці Тарас, мобільний розробник, просить: «Дай мені JSON», і Дмитро робить REST API. Далі історія продовжується в [книзі FastAPI](https://nikoriak.dev/news_hub/notes_tutorial/): там Дмитро будує той самий API нотаток на FastAPI.

---

## Як побудована книга

```mermaid
graph LR
    A["01 Web Foundations"] --> B["02 Django Core"]
    B --> C["03 DB & ORM"]
    C --> D["04 Forms"]
    D --> E["05 Frontend"]
    E --> F["06 Architecture"]
    F --> G["07 Auth & Security"]
    G --> H["08 Testing"]
    H --> I["09 Async & Realtime"]
    I --> J["10 Linux & DevOps"]
    J --> K["11 Deployment"]
    K --> L["12 Final Project"]

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;

    class A,B,C,D,E,F,G,H,I,J,K step;
    class L success;
```

---

## З чого почати?

| Тип | Маршрут |
|-----|---------|
| Новачок | [00. Початок роботи](00_getting_started/README.md) → Книга (01–11) → [Проєкт](12_final_project/README.md) |
| Хочу практику | [Туторіали](tutorials/README.md) або [Labs](labs/README.md) |
| Потрібна довідка | [Довідник](reference/README.md) · [Глосарій](GLOSSARY.md) · [Troubleshooting](TROUBLESHOOTING.md) |

---

## Що ти навчишся будувати

Notes Chat App — повноцінний Django-застосунок із:

- **Нотатками** — CRUD, теги, пріоритети, нагадування
- **Груповим чатом** — WebSocket через Django Channels + Uvicorn (ASGI)
- **Автентифікацією** — реєстрація, логін, сесії, права
- **Тестами** — unit, integration, consumer (WebSocket), Selenium E2E
- **CI/CD** — GitHub Actions, Docker Compose, PostgreSQL

---

## Структура книги

| Розділ | Теми |
|--------|------|
| [Книга](00_getting_started/README.md) | 12 послідовних частин від основ Web до деплойменту |
| [Notes Chat App](12_final_project/README.md) | Архітектура, моделі, тести, деплоймент фінального проєкту |
| [Практика](tutorials/README.md) | Туторіали та labs з практичними завданнями |
| [Довідник](reference/README.md) | Cheatsheets, глосарій, troubleshooting |
| [Для викладачів](TEACHING_GUIDE.md) | Як читати книгу з групою: маршрути і порядок тем |

**Далі →** [Вступ: де починається Django](00_getting_started/README.md) — що Дмитро будуватиме і як підготувати для цього робоче місце.

## Ліцензія і цитування

Текст — за ліцензією [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.uk): можна використовувати з посиланням на автора (Viktor Nikoriak) і книгу. Код — MIT.

```text
Nikoriak, V. (2026). Notes Chat App — книга Django. https://nikoriak.dev/notes_chat_app/
```
