---
title: "Django project architecture tutorial: models to PostgreSQL"
description: "Step 3: from a database schema to a working Django architecture. Models, migrations, selectors, services, thin views and a move to PostgreSQL."
---

# Django project architecture tutorial: models to PostgreSQL

**In short.** In step 3 notes get notebooks, tags and reminders. First we draw the database schema, then write the models, move reading into selectors and changes into services, remove extra queries and switch to PostgreSQL.

**Where we are in the story.** Dmytro has more and more notes: he wants to sort them into notebooks and label them with tags. Together with the new models, the code in the views grows too: queries, saving and HTTP get mixed up in one function. In this step Dmytro first designs the domain, then moves reads into selectors and changes into services.

> **Training project:** `notes_project` — a standalone application that starts with SQLite and moves to PostgreSQL.
> This is the third step of the evolution. You go through the full cycle: from domain design to a finished application with the Services & Selectors architecture.

!!! warning "Prerequisites"
    Before you start, make sure you have completed:

    - [Step 1. Hello Django](../01_hello_django/index.md) — a basic Django project, the first `HttpResponse`
    - [Step 2. Bootstrap Notes](../02_first_model/index.md) — ModelForm, PRG, Bootstrap CRUD

---

## Training state vs Notes Chat App

| | notes_project (this step) | notes_chat_app (the final goal) |
|-|--------------------------|-------------------------------|
| Project | Standalone (SQLite → PostgreSQL) | Docker + PostgreSQL |
| Auth | None / basic `@login_required` | `@login_required`, Groups, sharing |
| Models | 9 models: UserProfile, Tag, Notebook, Note, Reminder, TodoList, TodoItem, ShoppingList, ShopItem | The same + Group (Django built-in) + ChatMessage |
| Views | FBV + selectors + services | FBV/CBV + selectors + services |
| Architecture | Services & Selectors | Services & Selectors (identical) |
| Relationships | 1:1, 1:N, M:N — all types | The same + Group M:N for sharing |

---

## Result of the step

After you finish this step you will have:

```
http://localhost:8000/             →  Index
http://localhost:8000/notes/       →  List of notes (search, filters, tags)
http://localhost:8000/notes/new/   →  Note creation form
http://localhost:8000/notes/1/     →  Note detail (with reminders)
http://localhost:8000/notes/1/edit/   →  Edit form
http://localhost:8000/notes/1/delete/ →  Delete confirmation (POST only)
http://localhost:8000/notebooks/      →  List of notebooks
http://localhost:8000/notebooks/new/  →  New notebook
http://localhost:8000/tags/new/       →  New tag
http://localhost:8000/admin/          →  Django Admin (with select_related)
```

---

## What you will learn

- **The 7-step methodology** of database design: Domain → Entities → Attributes → Relationships → Normalization → on_delete → Django Model
- **ER diagrams** — all relationship types: 1:1, 1:N, M:N
- **Services & Selectors** — an architectural separation of responsibility layers
- `selectors.py` — only SELECT queries, with optimization
- `services.py` — CREATE / UPDATE / DELETE with `transaction.atomic()`
- **The N+1 problem** and its solution: `select_related`, `prefetch_related`
- `transaction.atomic()`, `F()`, `select_for_update()`
- **Class-Based Views (CBV)** — `LoginRequiredMixin`, `UserQuerySetMixin`, `ListView`, `CreateView`, `UpdateView`, `DeleteView`
- Moving from **SQLite to PostgreSQL** via Docker

---

## Reading order

1. **[Domain design](domain_design.md)** — the 7-step methodology, where the truth lives, requirements analysis
2. **[ER diagrams](er_diagrams.md)** — relationship types, the on_delete matrix, the full schema of 11 tables
3. **[Django models](models.md)** — the full code of all models, the ORM QuerySet API
4. **[Migrations](migrations.md)** — Migration Lifecycle, the dependency DAG, the first run with SQLite
5. **[Services and Selectors](services_and_selectors.md)** — layer architecture, READ/WRITE flow, full code
6. **[Views in detail](views_fundamentals.md)** — the full HTTP cycle, GET and POST, redirect, a thin view
7. **[QuerySet in depth](queryset_deep.md)** — normalization, N+1, select_related, prefetch_related, F(), transactions
8. **[PostgreSQL](postgresql.md)** — Docker, configuring Django, moving data
9. **[Class-Based Views](cbv.md)** — CBV vs FBV, Generic Views, Mixins, hooks
10. **[Checkpoint](checkpoint.md)** — checklist, common mistakes, practical exercise

---

**Theory for this step:** [Part III. Models, Database and ORM](../../03_database_and_orm/README.md) and [Part VI. Application Architecture](../../06_application_architecture/README.md): relationships, QuerySet, transactions, selectors and services.

**Next →** [Domain Design](domain_design.md) — before adding notebooks and tags, let's decide on paper which entities we need and how they relate.
