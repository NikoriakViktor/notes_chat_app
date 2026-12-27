---
title: "Архітектура Django-проєкту: крок 3, моделі й PostgreSQL"
description: "Крок 3: від схеми бази до робочої архітектури Django. Моделі, міграції, selectors, services, тонкі views, класові views і перехід на PostgreSQL."
---

# Архітектура Django-проєкту: крок 3, моделі й PostgreSQL

**Коротко.** У кроці 3 нотатки отримують блокноти, теги й нагадування. Спершу малюємо схему бази, потім пишемо моделі, виносимо читання в selectors, зміни в services, прибираємо зайві запити й переходимо на PostgreSQL.

**Де ми в історії.** Нотаток у Дмитра стає дедалі більше: їх хочеться розкласти по блокнотах і позначити тегами. Разом із новими моделями росте й код у views — запити, збереження і HTTP перемішуються в одній функції. У цьому кроці Дмитро спершу проєктує домен, а потім виносить читання в selectors, а зміни — в services.

> **Навчальний проєкт:** `notes_project` — standalone застосунок, що починає з SQLite і переходить на PostgreSQL.
> Це третій крок еволюції. Ти проходиш повний цикл: від проектування домену до готового застосунку з архітектурою Services & Selectors.

!!! warning "Передумови"
    Перед початком переконайся, що пройдені:

    - [Крок 1. Hello Django](../01_hello_django/index.md) — базовий Django-проєкт, перший `HttpResponse`
    - [Крок 2. Bootstrap Notes](../02_first_model/index.md) — ModelForm, PRG, Bootstrap CRUD

---

## Навчальний стан vs Notes Chat App

| | notes_project (цей крок) | notes_chat_app (кінцева мета) |
|-|--------------------------|-------------------------------|
| Проєкт | Standalone (SQLite → PostgreSQL) | Docker + PostgreSQL |
| Auth | Немає / базовий `@login_required` | `@login_required`, Groups, sharing |
| Моделі | 9 моделей: UserProfile, Tag, Notebook, Note, Reminder, TodoList, TodoItem, ShoppingList, ShopItem | Ті самі + Group (Django built-in) + ChatMessage |
| Views | FBV + selectors + services | FBV/CBV + selectors + services |
| Архітектура | Services & Selectors | Services & Selectors (ідентично) |
| Зв'язки | 1:1, 1:N, M:N — всі типи | Ті самі + Group M:N для sharing |

---

## Результат кроку

Після завершення цього кроку в тебе буде:

```
http://localhost:8000/             →  Index
http://localhost:8000/notes/       →  Список нотаток (пошук, фільтри, теги)
http://localhost:8000/notes/new/   →  Форма створення нотатки
http://localhost:8000/notes/1/     →  Деталь нотатки (з нагадуваннями)
http://localhost:8000/notes/1/edit/   →  Форма редагування
http://localhost:8000/notes/1/delete/ →  Підтвердження видалення (POST only)
http://localhost:8000/notebooks/      →  Список записників
http://localhost:8000/notebooks/new/  →  Новий записник
http://localhost:8000/tags/new/       →  Новий тег
http://localhost:8000/admin/          →  Django Admin (з select_related)
```

---

## Що ти вивчиш

- **7-крокова методологія** проектування БД: Домен → Сутності → Атрибути → Зв'язки → Нормалізація → on_delete → Django Модель
- **ER-діаграми** — усі типи зв'язків: 1:1, 1:N, M:N
- **Services & Selectors** — архітектурний поділ шарів відповідальності
- `selectors.py` — тільки SELECT-запити з оптимізацією
- `services.py` — CREATE / UPDATE / DELETE з `transaction.atomic()`
- **N+1 проблема** і вирішення: `select_related`, `prefetch_related`
- `transaction.atomic()`, `F()`, `select_for_update()`
- **Class-Based Views (CBV)** — `LoginRequiredMixin`, `UserQuerySetMixin`, `ListView`, `CreateView`, `UpdateView`, `DeleteView`
- Перехід з **SQLite на PostgreSQL** через Docker

---

## Порядок читання

1. **[Проектування домену](domain_design.md)** — 7-крокова методологія, де живе правда, аналіз вимог
2. **[ER-діаграми](er_diagrams.md)** — типи зв'язків, on_delete матриця, повна схема 11 таблиць
3. **[Django моделі](models.md)** — повний код усіх моделей, ORM QuerySet API
4. **[Міграції](migrations.md)** — Migration Lifecycle, DAG залежностей, перший запуск з SQLite
5. **[Services і Selectors](services_and_selectors.md)** — архітектура шарів, READ/WRITE flow, повний код
6. **[Views детально](views_fundamentals.md)** — повний HTTP-цикл, GET і POST, redirect, тонкий view
7. **[QuerySet глибоко](queryset_deep.md)** — нормалізація, N+1, select_related, prefetch_related, F(), transactions
8. **[PostgreSQL](postgresql.md)** — Docker, налаштування Django, перенесення даних
9. **[Class-Based Views](cbv.md)** — CBV vs FBV, Generic Views, Mixins, хуки
10. **[Чекпоінт](checkpoint.md)** — чеклист, типові помилки, практичне завдання

---

**Теорія до цього кроку:** [Частина III. Models, Database та ORM](../../03_database_and_orm/README.md) і [Частина VI. Архітектура застосунку](../../06_application_architecture/README.md) — зв'язки, QuerySet, транзакції, selectors і services.

**Далі →** [Проєктування домену](domain_design.md) — перш ніж додавати блокноти й теги, вирішимо на папері, які сутності потрібні і як вони пов'язані.
