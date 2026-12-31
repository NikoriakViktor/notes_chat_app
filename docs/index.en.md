---
title: "Django tutorial for beginners: build a notes app"
description: "This free book teaches Django from scratch: from the first page to models, forms, login, tests, a REST API and a server."
---

# Django tutorial for beginners: build a notes app

**In short.** This free book teaches Django from scratch: from the first page to models, forms, login, tests, a REST API and a server. Every chapter builds one application: notes with a group chat. The code is open, and you can run the finished app before you start reading.

![The Python and Django logos with the line Web development, perfected](assets/img/django-web-development.webp){ width="1536" height="1024" style="height:auto;border-radius:12px" }

**Author:** Viktor Nikoriak · text — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), code — MIT

An educational project: from HTTP to a production-ready Django application with a WebSocket chat.

---

## Try it first { #try }

![The family chat in Dmytro's browser and the shopping list on Olena's phone](assets/img/notes-chat-demo.webp){ width="1760" height="1160" style="height:auto;border-radius:12px" }

This is the application you will build. Open it before you read: every chapter will then explain something you have already seen. The interface is in Ukrainian.

```bash
git clone https://github.com/NikoriakViktor/notes_chat_app.git
cd notes_chat_app
docker compose up --build web
```

Then open <http://localhost:8001>. Notes, lists and messages are already there. No Docker? [Put your own copy in the cloud](11_deployment/deploy_15b_render_neon.md), it is free.

| Log in as | Try |
|---|---|
| `demo_olena` / `demo1234` | tick off an item in the shopping list for the week ("Покупки") |
| `demo_dmytro` / `demo1234` in another browser | open the family chat (`demo_сім'я`) and write to mum: she sees the message at once |
| "Зареєструватись" (register) | create a group, add `demo_olena` to it and write in its chat |

🤔 **Predict first:** how did Olena's browser learn about the new message if nobody reloaded the page? The answer is in [Part IX](09_async_and_realtime/README.md).

---

## The story of the book

It is 2021. Dmytro knows Python but has never tried Django, and his notes are scattered everywhere: scraps of paper on the fridge, "Saved Messages" in a messenger, three different apps. The shopping list for his mum, Olena, lives in a chat thread nobody rereads. So Dmytro decides to build his own place for notes and learn Django along the way, because it already has everything he needs: the ORM, forms, authentication, the admin. The application grows with the book: first notes with notebooks and tags, then todos and a shared shopping list with his mum, then a group chat where Olena writes "I already bought the milk", and reminders about the "doctor's appointment at 10:00". Once his mum and his friend Taras use it, tests appear, and then a server, Docker and nginx, so that everything runs not only on Dmytro's laptop. At the end Taras, a mobile developer, asks: "Give me JSON", and Dmytro builds a REST API. The story continues in the [FastAPI book](https://nikoriak.dev/news_hub/notes_tutorial/): there Dmytro builds the same notes API with FastAPI.

---

## How the book is built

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

## Where to start?

| Type | Path |
|-----|---------|
| Beginner | [00. Getting started](00_getting_started/README.md) → Book (01–11) → [Project](12_final_project/README.md) |
| I want practice | [Tutorial](tutorials/README.md): tasks with solutions at the end of steps [3](tutorials/03_crud_and_architecture/checkpoint.md#tasks), [4](tutorials/04_templates_and_forms/checkpoint.md#tasks), [6](tutorials/06_testing/checkpoint.md#try-yourself) and [7](tutorials/07_async_django/checkpoint.md#tasks) |
| I need a reference | [Reference](reference/README.md) · [Glossary](GLOSSARY.md) · [Django errors](reference/django_errors.md) |

---

## What you will learn to build

Notes Chat App is a full-featured Django application with:

- **Notes** — CRUD, tags, priorities, reminders
- **Group chat** — WebSocket via Django Channels + Uvicorn (ASGI)
- **Authentication** — registration, login, sessions, permissions
- **Tests** — unit, integration, consumer (WebSocket), Selenium E2E
- **CI/CD** — GitHub Actions, Docker Compose, PostgreSQL

---

## Book structure

| Section | Topics |
|--------|------|
| [Book](00_getting_started/README.md) | 12 sequential parts, from Web basics to deployment |
| [Notes Chat App](12_final_project/README.md) | Architecture, models, tests, and deployment of the final project |
| [Django SSO with Ricochet](12_final_project/ricochet.md) | JWT, JWKS, middleware and WebSocket sessions |
| [Practice](tutorials/README.md) | Tutorials and labs with hands-on exercises |
| [Reference](reference/README.md) | ORM and testing cheat sheets, settings, common errors, glossary |

**Next →** [Introduction: where Django begins](00_getting_started/README.md) — what Dmytro is going to build and how to set up a workspace for it.

## Licence and citation

The text is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): you may reuse it with attribution to Viktor Nikoriak and a link to the book. The code is MIT.

```text
Nikoriak, V. (2026). Notes Chat App — книга Django. https://nikoriak.dev/notes_chat_app/
```
