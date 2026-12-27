---
title: "IDOR in Django: object permissions so users see only their own"
description: "IDOR opens someone else's record after a change of the id in the address. How to check the owner in Django, share by group and return 404."
---

# IDOR in Django: object permissions so users see only their own

**In short.** IDOR is a vulnerability in which someone else's record opens after a simple change of the id in the address. Look up the object together with its owner: `get_object_or_404(Note, pk=pk, user=request.user)`. Then the server returns `404` for someone else's note.

What you already have: everyone logs in under their own name. What this page adds: **checking the object's owner**, so Taras cannot open Dmytro's note just by changing the id in the address (IDOR).

> **The most common vulnerability in web applications (OWASP A01):**
> Broken Access Control — a user gains access to someone else's data.

---

## What IDOR (Insecure Direct Object Reference) is

```
Alice is registered. She sees the URL of her note: /notes/42/edit/
She thinks: "What happens if I change 42 to 43?"
Alice navigates to: /notes/43/edit/
If the view does not check the owner → Alice edits BOB's note!

This is an IDOR attack — Insecure Direct Object Reference.
OWASP A01 (Broken Access Control) — the most frequent cause of data leaks.
```

---

## The AuthN vs AuthZ difference (with an SQL example)

```python
# ─── PROBLEM: @login_required is only AuthN, not AuthZ! ─────────────────────
@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)   # ← IDOR vulnerability!
    # Alice is logged in → @login_required lets her through ✓
    # But note(pk=43) belongs to Bob → Alice edits someone else's data! ✗

# Generated SQL:
# SELECT * FROM note WHERE pk = 43
# → returns Bob's note! No user_id check at all!


# ─── SOLUTION: add user= to get_object_or_404 ───────────────────────────────
@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)   # ← AuthZ ✓
    # pk=43 + user=Alice
    # SQL: SELECT * FROM note WHERE pk=43 AND user_id=42
    # Bob has note(pk=43, user_id=99) → user_id=42 does not match → 404
```

**The golden rule:**
```
@login_required               = "are you logged in?"        (AuthN)
get_object_or_404(            = "is this object yours?"     (AuthZ)
    Note, pk=pk,
    user=request.user
)
```

**Why 404 and not 403?**
```
403 Forbidden → we say: "This resource exists, but you have no access"
                The attacker knows id=43 exists → may try other attacks

404 Not Found  → we say: "No such resource exists"
                The attacker doesn't know whether it exists → less information for an attack

Principle: do not reveal that other people's objects exist.
```

---

## Pattern for owned objects

```python
# Applies to: note_edit, note_delete, notebook_edit, notebook_delete,
# todolist_edit, shopping_edit, etc.

@login_required
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    #      ↑ If note.user != request.user → 404 (not 403!)
    if request.method == 'POST':
        services.delete_note(note)
        messages.warning(request, 'Нотатку видалено.')
        return redirect('notes_app:note_list')
    return render(request, 'notes_app/note_confirm_delete.html', {'note': note})


@login_required
def notebook_edit(request, pk):
    # Same thing — Notebook with user=request.user
    notebook = get_object_or_404(Notebook, pk=pk, user=request.user)
    # ...
```

---

## Pattern for shared objects (owner OR group member)

```python
# Notes can belong to a group → the check is more complex:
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
    # Alice sees the note if:
    #   note.user == Alice (personal note)
    #   OR note.group in Alice.groups.all() (group note)
    #
    # SQL:
    # SELECT * FROM note
    # WHERE pk = 43
    #   AND (user_id = 42 OR group_id IN (1, 3))
    # → If neither → 404
    return render(request, 'notes_app/note_detail.html', {'note': note})
```

---

## Full note_edit implementation with all checks

```python
# notes_app/views.py — full note_edit implementation:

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
    Editing a note — two levels of checks:
    1. @login_required          → AuthN: logged in?
    2. Q(user) | Q(group)       → read access: own note or group note?
    3. note.user == request.user → AuthZ write: only the owner can edit

    Why a Q-filter and not get_object_or_404(..., user=request.user)?
      get_object_or_404(Note, pk=pk, user=request.user) would block
      group members from viewing the note via the URL /notes/<pk>/edit/.
      The real logic: a group member can READ the note (sees it),
      but only the owner can EDIT it.
    """
    user_groups = request.user.groups.all()
    note = get_object_or_404(
        Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
        pk=pk,
    )
    # ↑ SQL: SELECT * FROM note WHERE pk=<pk> AND (user_id=<uid> OR group_id IN (...))
    # → 404 if neither the owner nor a group member

    if note.user != request.user:
        # A group member can VIEW the note but cannot edit someone else's
        messages.error(request, 'Ти не можеш редагувати нотатку іншого користувача.')
        return redirect('notes_app:note_detail', pk=pk)

    if request.method == 'POST':
        form = NoteForm(request.POST, instance=note, user=request.user)
        if form.is_valid():
            # tags — an M2M field; NoteForm.cleaned_data['tags'] → QuerySet of Tag objects
            # the service needs tag_ids separately (we don't pass the dict directly!)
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
            # You can't call it as update_note(note, form.cleaned_data) → TypeError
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
    # Similarly: Q-filter for access + owner check before deleting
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

**Before vs After:**

```python
# ✗ BEFORE (IDOR vulnerability):
note = get_object_or_404(Note, pk=pk)
# SQL: SELECT * FROM note WHERE pk=43
# Returns Bob's note if pk=43 — no owner check at all!

# ✓ AFTER for owned objects (Notebook, TodoList, etc.):
notebook = get_object_or_404(Notebook, pk=pk, user=request.user)
# SQL: SELECT * FROM notebook WHERE pk=43 AND user_id=42
# pk=43 + user_id=42 → not found → 404

# ✓ AFTER for shared objects (Note — can belong to a group):
user_groups = request.user.groups.all()
note = get_object_or_404(
    Note.objects.filter(Q(user=request.user) | Q(group__in=user_groups)),
    pk=pk,
)
# SQL: SELECT * FROM note WHERE pk=43 AND (user_id=42 OR group_id IN (1,3))
# Owner OR group member — both get read access
# For writes: we additionally check note.user == request.user
```

---

## Table of protected views in notes_app

| View | Protection | How it is implemented |
|------|--------|----------------|
| `note_list` | `@login_required` | Selector <code>Q(user=user) &#124; Q(group__in=...)</code> |
| `note_edit` | `@login_required` + owner | Q-filter for access, then `note.user != request.user` for editing |
| `note_delete` | `@login_required` + owner | Same |
| `notebook_edit` | `@login_required` + owner | `get_object_or_404(Notebook, pk=pk, user=request.user)` |
| `notebook_delete` | `@login_required` + owner | Same |
| `group_detail` | `@login_required` + membership | `get_group_with_members(pk, user)` → None if not a member |
| `group_detail` → `remove` | `@login_required` + membership + owner | `selectors.can_manage_group(group, user)` → otherwise `PermissionDenied` (403) |
| `group_delete` | `@login_required` + owner | `selectors.can_manage_group(group, user)` → otherwise `PermissionDenied` (403); see [Group Sharing, step 7](group_sharing.md) |
| `shopping_list_detail`, `shop_item_add`, `shop_item_toggle` | `@login_required` + owner / `shared_with` / group | `selectors.shopping_list_access_q(user)` + `.distinct()` |
| API `POST /api/notes/<pk>/pin/` | `IsAuthenticated` + owner | `note.user_id != request.user.id` → DRF `PermissionDenied` (403) |

---

## Reading ≠ modifying: one rule for HTML and the API { #read-vs-modify }

A group note has **two** access roles:

| Who | Read (`note_detail`, `GET /api/notes/<pk>/`) | Modify (`note_edit`, `note_delete`, `POST /api/notes/<pk>/pin/`) |
|---|---|---|
| Owner (`note.user`) | ✅ | ✅ |
| Group member (`note.group in user.groups`) | ✅ | ❌ 403 |
| Outsider | ❌ 404 | ❌ 404 |

The Q-filter `Q(user=...) | Q(group__in=...)` answers only the question **"may they see it"**. The right to **modify** is checked separately — in **every** place that modifies the note, including the API:

```python
# notes_app/api.py
from rest_framework.exceptions import NotFound, PermissionDenied

@action(detail=True, methods=["post"])
def pin(self, request, pk=None):
    note = self._get_note(request, pk)      # reading filter: owner or group member
    if note.user_id != request.user.id:     # modifying — owner only, as in views.note_edit
        raise PermissionDenied("Змінювати нотатку може лише її власник.")
    note = services.toggle_pin_note(note)
    return Response(NoteOutputSerializer(note).data)
```

A group member **sees** the note, so they get a 403 (DRF turns `PermissionDenied` into a `403` with a `detail` field), and an outsider gets a 404 already in `_get_note()`.
Checked by `test_group_member_cannot_pin_others_note` (`notes_app/tests/test_api.py`).

!!! tip "How not to forget such checks"
    Every call that **modifies** an object (`services.update_*`, `toggle_*`, `delete_*`) must be preceded by an owner check.
    In DRF it can be moved into `has_object_permission()` of a custom permission class — then it is the same for all ViewSet actions.

---

## One access rule for the list, detail and actions { #shopping-list-access }

A shopping list can be shared in **three** ways: owner, `shared_with` (specific people) and `group` (the whole group).
So that a list shown in the overview always opens and can be worked with, the rule lives in **one** function:

```python
# notes_app/selectors.py
def shopping_list_access_q(user):
    """Owner, a user in shared_with, or a member of the list's group. Always with .distinct()."""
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

- The access check is part of the **query** (`shopping_list__in=...` → a subquery in SQL), not a separate `if` after it.
- `shop_item_add` calls `get_shopping_list_detail()`, so group members can add items too.
- Only the owner can edit and delete **the list itself** (`shopping_list_edit`, `shopping_list_delete`; `sl.user != request.user`).
- `.distinct()` is required: the JOIN with the M2M `shared_with` can return several rows of one list ([walkthrough](../../03_database_and_orm/django_orm_full.md#q-m2m-duplicates)).

Checked by `GroupShoppingListAccessTest` (`notes_app/tests/test_views.py`).

**Documentation:**

- [DRF: Permissions (`has_object_permission`)](https://www.django-rest-framework.org/api-guide/permissions/)
- [DRF: `PermissionDenied`](https://www.django-rest-framework.org/api-guide/exceptions/#permissiondenied)
- [Django: `PermissionDenied`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#permissiondenied)
- [Complex lookups with `Q` objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects)
- [`distinct()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#distinct)

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| Using only the "reading" Q-filter to modify an object | a group member modifies someone else's note (e.g. via the API `pin`) | a separate `note.user_id != request.user.id` → `PermissionDenied` |
| Different access rules in the overview, detail and actions | the list is in the overview but opens with a 404 — or one place lets in too many | one function `shopping_list_access_q()` for all places |
| Q with an M2M without `.distinct()` | `MultipleObjectsReturned` → 500 | `.filter(...).distinct()` |
| A 404 for someone who sees the object but may not modify it | a confusing response | 403 (`PermissionDenied`); 404 only for outsiders |

---

## Next

Next chapter: [Group Sharing](group_sharing.md) — Django Group, FK SET_NULL, Q-filter, Services, Views, Templates.
