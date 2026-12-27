---
title: "IDOR у Django: як закрити чужі записи від підміни id"
description: "IDOR – це вразливість, коли чужий запис відкривається простою зміною id в адресі. Шукай об'єкт одразу з власником: get_object_or_404(Note, pk=pk, user=request.user)."
---

# IDOR у Django: як закрити чужі записи від підміни id

**Коротко.** IDOR – це вразливість, коли чужий запис відкривається простою зміною id в адресі. Шукай об'єкт одразу з власником: `get_object_or_404(Note, pk=pk, user=request.user)`. Тоді для чужої нотатки сервер поверне `404`.

Що вже є: кожен входить під своїм іменем. Що додає ця сторінка: **перевірка власника об'єкта** — щоб Тарас не відкрив нотатку Дмитра, просто змінивши id в адресі (IDOR).

> **Найпоширеніша вразливість у вебзастосунках (OWASP A01):**
> Broken Access Control — юзер отримує доступ до чужих даних.

---

## Що таке IDOR (Insecure Direct Object Reference)

```
Аліса зареєстрована. Вона бачить URL своєї нотатки: /notes/42/edit/
Вона думає: "А що буде якщо змінити 42 на 43?"
Аліса переходить на: /notes/43/edit/
Якщо view не перевіряє власника → Аліса редагує нотатку БОБА!

Це атака IDOR — Insecure Direct Object Reference.
OWASP A01 (Broken Access Control) — найчастіша причина витоків даних.
```

---

## AuthN vs AuthZ різниця (з прикладом SQL)

```python
# ─── ПРОБЛЕМА: @login_required — тільки AuthN, не AuthZ! ────────────────────
@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)   # ← IDOR вразливість!
    # Аліса залогінена → @login_required пропускає ✓
    # Але note(pk=43) належить Бобу → Аліса редагує чужі дані! ✗

# SQL генерований:
# SELECT * FROM note WHERE pk = 43
# → повертає нотатку Боба! Жодної перевірки user_id!


# ─── РІШЕННЯ: додай user= до get_object_or_404 ──────────────────────────────
@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)   # ← AuthZ ✓
    # pk=43 + user=Alice
    # SQL: SELECT * FROM note WHERE pk=43 AND user_id=42
    # Боб має note(pk=43, user_id=99) → user_id=42 не збігається → 404
```

**Золоте правило:**
```
@login_required               = "ти залогінений?"        (AuthN)
get_object_or_404(            = "цей об'єкт — твій?"     (AuthZ)
    Note, pk=pk,
    user=request.user
)
```

**Чому 404, а не 403?**
```
403 Forbidden → повідомляємо: "Цей ресурс існує, але ти не маєш доступу"
                Хакер знає що id=43 існує → може спробувати інші атаки

404 Not Found  → повідомляємо: "Такого ресурсу не існує"
                Хакер не знає існує чи ні → менше інформації для атаки

Принцип: не розкривати факт існування чужих об'єктів.
```

---

## Патерн для власних об'єктів

```python
# Застосовується до: note_edit, note_delete, notebook_edit, notebook_delete,
# todolist_edit, shopping_edit, тощо

@login_required
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    #      ↑ Якщо note.user != request.user → 404 (не 403!)
    if request.method == 'POST':
        services.delete_note(note)
        messages.warning(request, 'Нотатку видалено.')
        return redirect('notes_app:note_list')
    return render(request, 'notes_app/note_confirm_delete.html', {'note': note})


@login_required
def notebook_edit(request, pk):
    # Те саме — Notebook з user=request.user
    notebook = get_object_or_404(Notebook, pk=pk, user=request.user)
    # ...
```

---

## Патерн для спільних об'єктів (власник АБО член групи)

```python
# Нотатки можуть бути груповими → перевірка складніша:
from django.db.models import Q

@login_required
def note_detail(request, pk):
    user_groups = request.user.groups.all()
    note = get_object_or_404(
        Note.objects.filter(
            Q(user=request.user) | Q(group__in=user_groups)
        ),
        pk=pk
    )
    # Аліса бачить нотатку якщо:
    #   note.user == Alice (особиста нотатка)
    #   АБО note.group in Alice.groups.all() (групова нотатка)
    #
    # SQL:
    # SELECT * FROM note
    # WHERE pk = 43
    #   AND (user_id = 42 OR group_id IN (1, 3))
    # → Якщо ні те, ні інше → 404
    return render(request, 'notes_app/note_detail.html', {'note': note})
```

---

## Повна реалізація note_edit з усіма перевірками

```python
# notes_app/views.py — повна реалізація note_edit:

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.db.models import Q
from .models import Note
from .forms import NoteForm
from . import services, selectors


@login_required
def note_edit(request, pk):
    """
    Редагування нотатки — два рівні перевірки:
    1. @login_required          → AuthN: залогінений?
    2. Q(user) | Q(group)       → read access: власна або групова нотатка?
    3. note.user == request.user → AuthZ write: редагувати може лише власник

    Чому Q-filter, а не get_object_or_404(..., user=request.user)?
      get_object_or_404(Note, pk=pk, user=request.user) блокував би
      членів групи від перегляду нотатки через URL /notes/<pk>/edit/.
      Реальна логіка: член групи може ЧИТАТИ нотатку (бачить її),
      але РЕДАГУВАТИ — лише власник.
    """
    user_groups = request.user.groups.all()
    note = get_object_or_404(
        Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
        pk=pk,
    )
    # ↑ SQL: SELECT * FROM note WHERE pk=<pk> AND (user_id=<uid> OR group_id IN (...))
    # → 404 якщо ані власник, ані член групи

    if note.user != request.user:
        # Член групи може ПЕРЕГЛЯДАТИ нотатку, але не редагувати чужу
        messages.error(request, 'Ти не можеш редагувати нотатку іншого користувача.')
        return redirect('notes_app:note_detail', pk=pk)

    if request.method == 'POST':
        form = NoteForm(request.POST, instance=note, user=request.user)
        if form.is_valid():
            # tags — M2M поле; NoteForm.cleaned_data['tags'] → QuerySet об'єктів Tag
            # tag_ids потрібні сервісу окремо (не передаємо dict напряму!)
            tags = form.cleaned_data.get('tags')
            tag_ids = [t.id for t in tags] if tags else []
            services.update_note(
                note,
                title=form.cleaned_data['title'],
                content=form.cleaned_data.get('content', ''),
                priority=form.cleaned_data.get('priority', note.priority),
                notebook=form.cleaned_data.get('notebook'),
                is_pinned=form.cleaned_data.get('is_pinned', note.is_pinned),
                group=form.cleaned_data.get('group'),
                tag_ids=tag_ids,
            )
            # update_note(note, *, title, content, ...) — keyword-only args
            # Не можна викликати як update_note(note, form.cleaned_data) → TypeError
            messages.success(request, f'✅ Нотатку "{note.title}" оновлено!')
            return redirect('notes_app:note_detail', pk=note.pk)
    else:
        form = NoteForm(instance=note, user=request.user)

    return render(request, 'notes_app/note_form.html', {
        'form': form,
        'title': f'Редагувати: {note.title}',
        'note': note,
        'action': 'Зберегти зміни',
    })


@login_required
def note_delete(request, pk):
    # Аналогічно: Q-filter для доступу + owner check перед видаленням
    user_groups = request.user.groups.all()
    note = get_object_or_404(
        Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
        pk=pk,
    )
    if note.user != request.user:
        messages.error(request, 'Ти не можеш видалити нотатку іншого користувача.')
        return redirect('notes_app:note_list')
    if request.method == 'POST':
        title = note.title
        services.delete_note(note)
        messages.warning(request, f'🗑️ Нотатку "{title}" видалено.')
        return redirect('notes_app:note_list')
    return render(request, 'notes_app/note_confirm_delete.html', {'note': note})
```

**До vs Після:**

```python
# ✗ ДО (IDOR вразливість):
note = get_object_or_404(Note, pk=pk)
# SQL: SELECT * FROM note WHERE pk=43
# Повертає нотатку Боба якщо pk=43 — жодної перевірки власника!

# ✓ ПІСЛЯ для особистих об'єктів (Notebook, TodoList, тощо):
notebook = get_object_or_404(Notebook, pk=pk, user=request.user)
# SQL: SELECT * FROM notebook WHERE pk=43 AND user_id=42
# pk=43 + user_id=42 → не знайдено → 404

# ✓ ПІСЛЯ для спільних об'єктів (Note — може бути груповою):
user_groups = request.user.groups.all()
note = get_object_or_404(
    Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
    pk=pk,
)
# SQL: SELECT * FROM note WHERE pk=43 AND (user_id=42 OR group_id IN (1,3))
# Власник АБО член групи — обидва отримують доступ для читання
# Для запису: ще перевіряємо note.user == request.user окремо
```

---

## Таблиця захищених views у notes_app

| View | Захист | Як реалізовано |
|------|--------|----------------|
| `note_list` | `@login_required` | Selector <code>Q(user=user) &#124; Q(group__in=...)</code> |
| `note_edit` | `@login_required` + owner | Q-filter для доступу, потім `note.user != request.user` для редагування |
| `note_delete` | `@login_required` + owner | Те саме |
| `notebook_edit` | `@login_required` + owner | `get_object_or_404(Notebook, pk=pk, user=request.user)` |
| `notebook_delete` | `@login_required` + owner | Те саме |
| `group_detail` | `@login_required` + membership | `get_group_with_members(pk, user)` → None якщо не член |
| `group_detail` → `remove` | `@login_required` + membership + owner | `selectors.can_manage_group(group, user)` → інакше `PermissionDenied` (403) |
| `group_delete` | `@login_required` + owner | `selectors.can_manage_group(group, user)` → інакше `PermissionDenied` (403); див. [Group Sharing, крок 7](group_sharing.md) |
| `shopping_list_detail`, `shop_item_add`, `shop_item_toggle` | `@login_required` + власник / `shared_with` / група | `selectors.shopping_list_access_q(user)` + `.distinct()` |
| API `POST /api/notes/<pk>/pin/` | `IsAuthenticated` + owner | `note.user_id != request.user.id` → DRF `PermissionDenied` (403) |

---

## Читати ≠ змінювати: одне правило для HTML і API { #read-vs-modify }

Групова нотатка має **дві** ролі доступу:

| Хто | Читати (`note_detail`, `GET /api/notes/<pk>/`) | Змінювати (`note_edit`, `note_delete`, `POST /api/notes/<pk>/pin/`) |
|---|---|---|
| Власник (`note.user`) | ✅ | ✅ |
| Учасник групи (`note.group in user.groups`) | ✅ | ❌ 403 |
| Сторонній | ❌ 404 | ❌ 404 |

Q-фільтр `Q(user=...) | Q(group__in=...)` відповідає лише на питання **«чи можна бачити»**. Право **змінювати** перевіряється окремо — у **кожному** місці, що змінює нотатку, зокрема в API:

```python
# notes_app/api.py
from rest_framework.exceptions import NotFound, PermissionDenied

@action(detail=True, methods=["post"])
def pin(self, request, pk=None):
    note = self._get_note(request, pk)      # читацький фільтр: власник або учасник групи
    if note.user_id != request.user.id:     # змінювати — лише власник, як у views.note_edit
        raise PermissionDenied("Змінювати нотатку може лише її власник.")
    note = services.toggle_pin_note(note)
    return Response(NoteOutputSerializer(note).data)
```

Учасник групи **бачить** нотатку, тому отримує 403 (DRF перетворює `PermissionDenied` на `403` з полем `detail`), а сторонній — 404 уже на `_get_note()`.
Перевіряє `test_group_member_cannot_pin_others_note` (`notes_app/tests/test_api.py`).

!!! tip "Як не забувати такі перевірки"
    Перед кожним викликом, що **змінює** об'єкт (`services.update_*`, `toggle_*`, `delete_*`), має стояти перевірка власника.
    У DRF її можна винести в `has_object_permission()` власного permission-класу — тоді вона однакова для всіх дій ViewSet.

---

## Одне правило доступу для переліку, detail і дій { #shopping-list-access }

Список покупок може бути спільним **трьома** способами: власник, `shared_with` (конкретні люди) і `group` (уся група).
Щоб список, який є в переліку, завжди відкривався і з ним можна було працювати, правило живе в **одній** функції:

```python
# notes_app/selectors.py
def shopping_list_access_q(user):
    """Власник, користувач у shared_with або учасник групи списку. Завжди разом з .distinct()."""
    return Q(user=user) | Q(shared_with=user) | Q(group__in=user.groups.all())
```

```python
# notes_app/views.py
@login_required
def shop_item_toggle(request, pk):
    item = get_object_or_404(
        ShopItem,
        pk=pk,
        shopping_list__in=ShoppingList.objects.filter(selectors.shopping_list_access_q(request.user)),
    )
    sl = item.shopping_list
    if request.method == 'POST':
        services.toggle_shop_item_purchased(item)
    return redirect('notes_app:shopping_detail', pk=sl.pk)
```

- Перевірка доступу — частина **запиту** (`shopping_list__in=...` → підзапит у SQL), а не окремий `if` після нього.
- `shop_item_add` викликає `get_shopping_list_detail()`, тож учасники групи можуть і додавати товари.
- Редагувати й видаляти **сам список** (`shopping_list_edit`, `shopping_list_delete`) може лише власник (`sl.user != request.user`).
- `.distinct()` обов'язковий: JOIN з M2M `shared_with` може дати кілька рядків одного списку ([розбір](../../03_database_and_orm/django_orm_full.md#q-m2m-duplicates)).

Перевіряє `GroupShoppingListAccessTest` (`notes_app/tests/test_views.py`).

**Документація:**

- [DRF: Permissions (`has_object_permission`)](https://www.django-rest-framework.org/api-guide/permissions/)
- [DRF: `PermissionDenied`](https://www.django-rest-framework.org/api-guide/exceptions/#permissiondenied)
- [Django: `PermissionDenied`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#permissiondenied)
- [Складні запити з `Q`-об'єктами](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects)
- [`distinct()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#distinct)

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| Для зміни об'єкта використати лише «читацький» Q-фільтр | учасник групи змінює чужу нотатку (наприклад, через API `pin`) | окремо `note.user_id != request.user.id` → `PermissionDenied` |
| Різні правила доступу в переліку, detail і діях | список є в переліку, але відкривається з 404 — або одне місце пускає зайвих | одна функція `shopping_list_access_q()` для всіх місць |
| Q з M2M без `.distinct()` | `MultipleObjectsReturned` → 500 | `.filter(...).distinct()` |
| 404 для того, хто об'єкт бачить, але не може змінити | незрозуміла відповідь | 403 (`PermissionDenied`); 404 — лише стороннім |

---

## Далі

Наступна глава: [Group Sharing](group_sharing.md) — Django Group, FK SET_NULL, Q-filter, Services, Views, Templates.
