---
title: "Django українською: безкоштовний підручник для початківців"
description: "Це безкоштовна книга, за якою можна вивчити Django з нуля: від першої сторінки до моделей, форм, входу, тестів, REST API і сервера."
---

# Django українською: безкоштовний підручник для початківців

**Коротко.** Це безкоштовна книга, за якою можна вивчити Django з нуля: від першої сторінки до моделей, форм, входу, тестів, REST API і сервера. Усі глави будують один застосунок: нотатки зі спільним чатом. Код відкритий, готовий застосунок можна запустити до початку читання.

![Логотипи Python і Django, підпис Web development, perfected](assets/img/django-web-development.webp){ width="1536" height="1024" style="height:auto;border-radius:12px" }

**Автор:** Viktor Nikoriak · текст — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.uk), код — MIT

Навчальний проєкт: від HTTP до production-ready Django застосунку з WebSocket чатом.

---

## Спершу спробуй { #try }

![Чат родини у браузері Дмитра і список покупок на телефоні Олени](assets/img/notes-chat-demo.webp){ width="1760" height="1160" style="height:auto;border-radius:12px" }

Це застосунок, який ти збереш. Відкрий його до того, як читати: далі кожен розділ пояснюватиме річ, яку ти вже бачив.

```bash
git clone https://github.com/NikoriakViktor/notes_chat_app.git
cd notes_chat_app
docker compose up --build web
```

Потім відкрий <http://localhost:8001>. Нотатки, списки й листування там уже є. Немає Docker – [розгорни власну копію у хмарі](11_deployment/deploy_15b_render_neon.md), це безкоштовно.

| Увійди як | Спробуй |
|---|---|
| `demo_olena` / `demo1234` | познач куплене у списку «Продукти на тиждень» |
| `demo_dmytro` / `demo1234` в іншому браузері | відкрий чат `demo_сім'я` і напиши мамі: повідомлення з'явиться в неї одразу |
| «Зареєструватись» | створи групу, додай туди `demo_olena` і напиши в її чат |

🤔 **Як думаєш:** звідки браузер Олени дізнався про нове повідомлення, якщо сторінку ніхто не оновлював? Відповідь – у [Частині IX](09_async_and_realtime/README.md).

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
| Хочу практику | [Туторіал](tutorials/README.md): задачі з розв'язками в кінці кроків [3](tutorials/03_crud_and_architecture/checkpoint.md#tasks), [4](tutorials/04_templates_and_forms/checkpoint.md#tasks), [6](tutorials/06_testing/checkpoint.md#try-yourself) і [7](tutorials/07_async_django/checkpoint.md#tasks) |
| Потрібна довідка | [Довідник](reference/README.md) · [Глосарій](GLOSSARY.md) · [Помилки Django](reference/django_errors.md) |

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
| [Єдиний вхід Django через Ricochet](12_final_project/ricochet.md) | JWT, JWKS, middleware та сесії WebSocket |
| [Практика](tutorials/README.md) | Туторіали та labs з практичними завданнями |
| [Довідник](reference/README.md) | Шпаргалки ORM і тестів, налаштування, часті помилки, глосарій |

**Далі →** [Вступ: де починається Django](00_getting_started/README.md) — що Дмитро будуватиме і як підготувати для цього робоче місце.

## Ліцензія і цитування

Текст — за ліцензією [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.uk): можна використовувати з посиланням на автора (Viktor Nikoriak) і книгу. Код — MIT.

```text
Nikoriak, V. (2026). Notes Chat App — книга Django. https://nikoriak.dev/notes_chat_app/
```
