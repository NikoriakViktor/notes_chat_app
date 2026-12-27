---
title: "Django groups example: share notes between users with Q"
description: "To let several people see a shared list, add a ForeignKey to Group in the model and find records with Q(user=user) | Q(group__in=user.groups.all())."
---

# Django groups example: share notes between users with Q

**In short.** To let several people see a shared list, add a `ForeignKey` to `Group` in the model and find records with `Q(user=user) | Q(group__in=user.groups.all())`. Group members read the record, and only its owner can change it.

What you already have: everyone sees only their own data. What this page adds: **sharing through a group** — Django's `Group` and the Q filter "mine or my groups'".

> **Idea:** Dmytro wants to share the shopping list and reminders with his mother.
> He creates a group «Сім'я» (Family) and adds Olena.
> Both of them can see the notes and shopping lists assigned to this group.

---

## Django's built-in Group model

Django already has a ready-made `Group` model in `django.contrib.auth`:

```python
from django.contrib.auth.models import Group

# Every Group has:
#   id          — PK
#   name        — the name ('Family', 'Team', 'Class')
#   user_set    — M2N relation with User (via the auth_user_groups junction table)
#   permissions — M2N relation with Permission (for role-based access — not our case)

# In notes_app we use Group for SHARING DATA between users,
# not for the Django Permission System (is_staff, is_superuser, permissions).
```

### ER diagram: User, Group, Note, ShoppingList

```
┌──────────────┐         ┌──────────────────────┐         ┌──────────────┐
│    User      │         │  auth_user_groups     │         │    Group     │
│──────────────│         │──────────────────────│         │──────────────│
│ id (PK)      │◄───────►│ user_id  (FK → User) │◄───────►│ id (PK)      │
│ username     │   M:N   │ group_id (FK → Group)│   M:N   │ name         │
│ password     │         └──────────────────────┘         └──────┬───────┘
│ email        │                                                  │
└──────┬───────┘                                                  │ 1:N (FK SET_NULL)
       │                                                          │
       │ 1:N (FK CASCADE)                                         │
       │                                                          │
       ▼                                                          ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                                   Note                                      │
│────────────────────────────────────────────────────────────────────────────│
│ id (PK)                                                                     │
│ title                                                                       │
│ content                                                                     │
│ user_id   (FK → User,  CASCADE)  ← required: who the owner is              │
│ group_id  (FK → Group, SET_NULL) ← optional: for sharing                   │
│ notebook_id (FK → Notebook, SET_NULL)                                       │
│ priority, is_pinned, is_archived ...                                        │
└────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────────┐
│                                ShoppingList                                 │
│────────────────────────────────────────────────────────────────────────────│
│ user_id   (FK → User,  CASCADE)  ← owner                                   │
│ group_id  (FK → Group, SET_NULL) ← for sharing                             │
└────────────────────────────────────────────────────────────────────────────┘

If group_id = NULL  → personal note (only user_id sees it)
If group_id = 5     → group note (all members of group 5 see it)
```

---

## Group FK in the models: Note and ShoppingList

**Location:** `notes_app/models.py`

```python
from django.contrib.auth.models import User, Group


class Note(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='notes'
    )
    # ── Group FK: for shared access ──────────────────────────────────────────
    group = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,  # ← SET_NULL, not CASCADE!
        null=True,                   # ← NULL = personal note (default)
        blank=True,                  # ← the field is optional in the form
        related_name='notes',
    )
    # ── the remaining fields ──────────────────────────────────────────────────
    notebook = models.ForeignKey(
        'Notebook', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='notes'
    )
    title    = models.CharField(max_length=200)
    content  = models.TextField(blank=True)
    priority = models.PositiveSmallIntegerField(default=1)
    is_pinned    = models.BooleanField(default=False)
    is_archived  = models.BooleanField(default=False)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)
    tags = models.ManyToManyField('Tag', blank=True)


class ShoppingList(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    # ShoppingList also has a group FK for sharing:
    group = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='shopping_lists',
    )
    title = models.CharField(max_length=200)
    store_name = models.CharField(max_length=100, blank=True)
```

### Why `SET_NULL` and not `CASCADE`?

```
CASCADE:  deleting a group → ALL of the group's notes are deleted
          Dmytro deletes «Сім'я» → Olena loses the shared notes!
          Unexpected and irreversible.

SET_NULL: deleting a group → the notes remain but become personal (group=NULL)
          Dmytro deletes the group → the notes move to their owners' personal spaces
          Safe behavior: no data is lost, only the sharing stops.

Django performs SET_NULL automatically as part of the cascading delete:
  DELETE FROM auth_group WHERE id=5
  → UPDATE note SET group_id=NULL WHERE group_id=5     ← automatically!
  → UPDATE shoppinglist SET group_id=NULL WHERE group_id=5  ← this too!
```

---

!!! tip "Interactive diagram"
    [Group sharing: 200, 302, 404 and 403](../../interactive/group_sharing_flow.html){ target=_blank } (in Ukrainian)

## Q-filter: "mine or the group's"

```python
# notes_app/selectors.py
from django.db.models import Q

def get_user_notes(user, *, archived=False, notebook=None, tag=None, search=None):
    """Returns the user's notes + notes of groups the user is a member of."""
    user_groups = user.groups.all()   # all of the user's groups (1 SQL)
    qs = Note.objects.filter(
        Q(user=user) |               # own notes
        Q(group__in=user_groups),    # notes of groups the user is a member of
        is_archived=archived,
    ).select_related('notebook', 'group').prefetch_related('tags')
    # ...
    return qs.order_by('-is_pinned', '-priority', '-updated_at')
```

```
Dmytro is in the groups: [Family(id=1), Team(id=3)]

SQL (simplified):
  SELECT * FROM note
  WHERE (user_id = 42)              -- Dmytro's personal notes
     OR (group_id IN (1, 3))        -- notes of his groups
  AND is_archived = FALSE
  ORDER BY is_pinned DESC, priority DESC, updated_at DESC
```

---

## Comparing sharing approaches

| | M2M `shared_with` (TodoList) | Group FK (Note, ShoppingList) |
|--|------------------------------|-------------------------------|
| **Where** | `TodoList.shared_with = ManyToManyField(User)` | `Note.group = ForeignKey(Group)` |
| **Shared with** | Specific users (a list of people) | All group members |
| **Management** | Via a form with checkboxes | Via `/groups/<pk>/` |
| **When it fits** | "Share with Taras specifically" | "Share with the whole team" |
| **Deletion** | The `ManyToMany` record is deleted | `SET_NULL` → the note becomes personal |

!!! warning "M2M in `Q(...)` — together with `.distinct()`"
    `Q(group__in=...)` filters by a ForeignKey — no duplicates. `Q(shared_with=user)` makes a JOIN with the intermediate table, and a list shared with several people comes back as several rows.
    So: `TodoList.objects.filter(Q(user=user) | Q(shared_with=user)).distinct()`.
    In detail — [Q + ManyToMany: why duplicates appear](../../03_database_and_orm/django_orm_full.md#q-m2m-duplicates).

---

## Step 7 — Group owner: the `GroupOwnership` model

Membership answers "who **sees** the group", the owner answers "who **manages** it": removes members and deletes the group (with it, `CASCADE` removes the whole chat history).

The built-in `django.contrib.auth.models.Group` has only `name` and `permissions`, and the migrations of the `auth` app belong to Django. So the owner is stored in a **separate model with a 1:1 relation** — the same way `UserProfile` extends `User`.

| Field | Type | `on_delete` | What happens |
|---|---|---|---|
| `group` | `OneToOneField(Group)` | `CASCADE` | group deleted → the owner record disappears too |
| `owner` | `ForeignKey(User, null=True)` | `SET_NULL` | owner's account deleted → the group stays, but **without an owner** |

### 7.1 The model

**File:** `notes_app/models.py` — add at the end of the file:

```python
class GroupOwnership(models.Model):
    """Group owner — who may remove members and delete the group."""
    group = models.OneToOneField(
        Group,
        on_delete=models.CASCADE,
        related_name='ownership',
        verbose_name='Група',
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='owned_groups',
        verbose_name='Власник',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        owner = self.owner.username if self.owner else '—'
        return f"{self.group.name} (власник: {owner})"

    class Meta:
        verbose_name = 'Власник групи'
        verbose_name_plural = 'Власники груп'
```

`related_name='ownership'` gives `group.ownership`, and `related_name='owned_groups'` gives `user.owned_groups.all()`.

### 7.2 The migration

```bash
docker compose run --rm web python manage.py makemigrations notes_app
docker compose run --rm web python manage.py migrate
```

Django creates `notes_app/migrations/0005_groupownership.py` with a `CreateModel` operation. It depends on `auth` (the reference to `auth.group`) and on `0004_chatmessage`.
The migration file is committed together with the model — on the server only `migrate` runs.

!!! note "Old groups have no owner"
    The migration creates an **empty** table. For groups created before it, `get_group_owner()` returns `None`, and only a superuser can manage them.
    The owner is not assigned automatically ("first member"): in old data it is unknown who really created the group.

### 7.3 Admin and demo data

**File:** `notes_app/admin.py`

```python
@admin.register(GroupOwnership)
class GroupOwnershipAdmin(admin.ModelAdmin):
    list_display = ('group', 'owner', 'created_at')
    list_select_related = ('group', 'owner')
    search_fields = ('group__name', 'owner__username')
```

A superuser opens `/admin/` → "Власники груп" → "Додати" → picks a group and an owner. `list_select_related` removes the N+1 in the admin list.

In `seed_demo_data` the first member of a group becomes its owner via `GroupOwnership.objects.update_or_create(group=group, defaults={"owner": owner})` — a repeated run does not create a second record. The owner of both demo groups is `demo_dmytro`.

**Documentation:**

- [OneToOneField](https://docs.djangoproject.com/en/5.2/ref/models/fields/#onetoonefield)
- [One-to-one relationship example](https://docs.djangoproject.com/en/5.2/topics/db/examples/one_to_one/)
- [The Group model](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/#group-model)
- [Extending the existing User model (the same 1:1 technique)](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/#extending-the-existing-user-model)
- [Migrations](https://docs.djangoproject.com/en/5.2/topics/migrations/)

---

## Step 8 — Selectors update for Group

**Location:** `notes_app/selectors.py`

```python
from django.db.models import Q, Count
from django.contrib.auth.models import Group
from .models import Note, Notebook, Tag


def get_user_notes(user, *, archived=False, notebook=None, tag=None, search=None):
    """
    Returns the user's notes + notes of groups the user is a member of.

    Q(user=user) | Q(group__in=user_groups) — the key Q-filter.
    select_related/prefetch_related: minimum SQL queries (no N+1).
    """
    user_groups = user.groups.all()
    qs = Note.objects.filter(
        Q(user=user) | Q(group__in=user_groups),   # own or the group's
        is_archived=archived,
    ).select_related(
        'notebook',   # JOIN → no +1 SQL when displaying the notebook color
        'group',      # JOIN → no +1 SQL when displaying the group name
    ).prefetch_related(
        'tags',       # IN query → no +1 SQL when displaying tags
    )

    if notebook is not None:
        qs = qs.filter(notebook=notebook)
    if tag is not None:
        qs = qs.filter(tags=tag)
    if search:
        qs = qs.filter(
            Q(title__icontains=search) | Q(content__icontains=search)
        )

    return qs.order_by('-is_pinned', '-priority', '-updated_at')


def get_user_groups(user):
    """The user's groups with the member count (annotate)."""
    return user.groups.annotate(
        member_count=Count('user')
        # annotate: adds a 'member_count' field to each Group object
        # SQL: SELECT g.*, COUNT(ug.user_id) as member_count
        #        FROM auth_group g
        #        JOIN auth_user_groups ug ON ug.group_id = g.id
        #        WHERE g.id IN (Alice's group ids)
        #        GROUP BY g.id
    ).order_by('name')


def get_group_with_members(group_id, user):
    """
    Returns the group with its members ONLY if the user is a member of it.
    If not a member → None (not Http404 — the view decides).
    """
    try:
        group = Group.objects.prefetch_related('user_set').get(pk=group_id)
        if not group.user_set.filter(pk=user.pk).exists():
            return None   # not a member → the view will return 404
        return group
    except Group.DoesNotExist:
        return None
```

### 8.1 Who is the owner and who can manage

**File:** `notes_app/selectors.py` — add the `GroupOwnership` import and two functions:

```python
from .models import Note, Notebook, Tag, TodoList, TodoItem, ShoppingList, Reminder, GroupOwnership


def get_group_owner(group):
    """Returns the owner User of the group, or None (legacy group / owner deleted)."""
    try:
        return group.ownership.owner
    except GroupOwnership.DoesNotExist:
        return None


def can_manage_group(group, user):
    """Only the owner (or a superuser) may remove members or delete the group."""
    if user.is_superuser:
        return True
    owner = get_group_owner(group)
    return owner is not None and owner.pk == user.pk
```

The reverse accessor of a `OneToOneField` (`group.ownership`) **does not return `None`** when there is no record — it raises `GroupOwnership.DoesNotExist`, so a `try/except` is needed.
`None` means: the group was created before migration `0005`, or the owner's account was deleted (`SET_NULL`). Only a superuser manages such a group.

The rule "manage = owner or superuser" lives **in one place** — `can_manage_group()`. The views (`group_detail`, `group_delete`) and the template (the `can_manage` variable) use it.

**Explanation of `select_related` vs `prefetch_related`:**

```python
# select_related: JOIN → one SQL query
# Used for ForeignKey and OneToOne (N-to-1)
.select_related('notebook')
# SQL: SELECT note.*, nb.* FROM note LEFT JOIN notebook nb ON note.notebook_id = nb.id

# prefetch_related: a separate IN query → two SQL queries
# Used for ManyToMany (M-to-N)
.prefetch_related('tags')
# SQL 1: SELECT note.* FROM note WHERE ...
# SQL 2: SELECT tag.* FROM tag INNER JOIN note_tags ON ... WHERE note_id IN (1,2,3,...)

# Without select_related/prefetch_related → the N+1 problem:
# 10 notes → 10 queries for notebook + 10 for tags = 21 SQL queries!
# With optimization → 2 SQL queries (notes JOIN notebooks + tags)
```

---

## Step 9 — Services update for Group

**Location:** `notes_app/services.py`

```python
from django.contrib.auth.models import Group, User
from django.db import transaction


def create_group(*, name, creator):
    """
    Creates a group, adds creator as the first member and makes them the owner.

    Without a transaction: if add() fails → the Group exists with no members.
    With atomic(): all three operations succeed, or all three are rolled back.
    """
    with transaction.atomic():
        group = Group.objects.create(name=name)
        group.user_set.add(creator)   # M:N INSERT into auth_user_groups
        GroupOwnership.objects.create(group=group, owner=creator)   # INSERT into notes_app_groupownership
    return group


def add_user_to_group(group, username):
    """
    Adds a user to the group by username.
    Returns (True, '') or (False, 'error message').

    Why not raise Exception?
    The view expects a tuple (ok, msg) so it can show the error in the form without a 500.
    """
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return False, f'Користувача «{username}» не знайдено.'

    if group.user_set.filter(pk=user.pk).exists():
        return False, f'«{username}» вже є членом цієї групи.'

    group.user_set.add(user)
    return True, ''


def remove_user_from_group(group, user):
    """
    Removes a user from the group. M:N DELETE from auth_user_groups.

    If the owner leaves the group, ownership passes to the member
    with the lowest pk (the oldest account). If no members are left,
    the group stays without an owner.
    """
    with transaction.atomic():
        group.user_set.remove(user)
        ownership = (
            GroupOwnership.objects.select_for_update()
            .filter(group=group, owner=user)
            .first()
        )
        if ownership:
            ownership.owner = group.user_set.order_by('pk').first()
            ownership.save(update_fields=['owner'])
        group_pk, user_pk = group.pk, user.pk
        transaction.on_commit(
            lambda: _notify_group_chat(group_pk, {'type': 'member.removed', 'user_id': user_pk})
        )


def delete_group(group):
    """
    Deletes the group.
    Django automatically applies SET_NULL to Note.group and ShoppingList.group.
    No notes are lost.
    """
    group_pk = group.pk
    with transaction.atomic():
        group.delete()
        transaction.on_commit(lambda: _notify_group_chat(group_pk, {'type': 'group.deleted'}))
```

In `notes_app/services.py` add `from django.db import transaction` and `GroupOwnership` to the import from `.models`.

### 9.1 How the services handle the owner

- `create_group` — the `Group`, the first member and the `GroupOwnership` are created in one `atomic()`: a group without an owner cannot appear even if an error happens halfway.
- `remove_user_from_group` — if the owner leaves, ownership passes to the member with the smallest `pk`; if no members are left, `owner = NULL` (a superuser manages it).
- `delete_group` — after the commit a `group.deleted` event goes to the chat, so open tabs learn that the group is gone.

**`select_for_update()`** locks the `GroupOwnership` row until the end of the transaction: if the owner clicks "Leave group" in two tabs, the second request waits for the first and sees the already updated record.
**`transaction.on_commit()`** postpones the chat message (`_notify_group_chat`) until the transaction is really saved; after a rollback there is no false "you were removed".

### 9.2 Check yourself

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_services.GroupServiceTest -v 2
```

The owner is covered by `test_create_group_makes_creator_owner`, `test_owner_leaving_transfers_ownership`, `test_last_owner_leaving_leaves_group_without_owner`, `test_removing_regular_member_keeps_owner`.

**Documentation:**

- [`transaction.atomic()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#django.db.transaction.atomic)
- [Actions after commit: `on_commit()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)
- [`select_for_update()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update)

---

## Step 10 — Group Views

**Location:** `notes_app/views.py`

```python
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.http import Http404
from . import selectors, services


@login_required
def group_list(request):
    """The list of groups the current user belongs to."""
    groups = selectors.get_user_groups(request.user)
    return render(request, 'notes_app/group_list.html', {'groups': groups})


@login_required
def group_create(request):
    """
    Creating a new group. The creator automatically becomes the first member.

    Validation — via the GroupCreateForm form, not by hand via request.POST.get().
    Advantages of forms over raw POST:
      • clean_name() checks name uniqueness automatically
      • All errors are available via form.errors → we render them in the template
      • Consistent with the other views — one approach across the whole project
      • DRY: validation logic in one place (forms.py), not in every view
    """
    if request.method == 'POST':
        form = GroupCreateForm(request.POST)
        if form.is_valid():
            group = services.create_group(
                name=form.cleaned_data['name'],
                creator=request.user,
            )
            messages.success(request, f'✅ Групу «{group.name}» створено! Ви перший учасник.')
            return redirect('notes_app:group_detail', pk=group.pk)
    else:
        form = GroupCreateForm()
    return render(request, 'notes_app/group_form.html', {
        'form': form, 'title': 'Нова група', 'action': 'Створити',
    })


@login_required
def group_detail(request, pk):
    """
    Group view: members + actions (add/remove/leave).

    One view — three actions through a single POST:
      action='add'    → add a member by username
      action='remove' → remove a specific member (by user_pk)
      action='leave'  → the current user leaves the group
    """
    group = selectors.get_group_with_members(pk, request.user)
    if group is None:
        raise Http404('Групу не знайдено або у вас немає доступу.')

    error = None
    can_manage = selectors.can_manage_group(group, request.user)   # owner or superuser

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add':
            username = request.POST.get('username', '').strip()
            ok, msg = services.add_user_to_group(group, username)
            if ok:
                messages.success(request, f'«{username}» додано до групи.')
                return redirect('notes_app:group_detail', pk=pk)
            else:
                error = msg

        elif action == 'remove':
            # Only the group owner (or a superuser) may remove others.
            if not can_manage:
                raise PermissionDenied
            remove_pk = request.POST.get('user_pk', '')
            # A non-numeric pk → ignored, not a ValueError.
            target = group.user_set.filter(pk=remove_pk).first() if remove_pk.isdigit() else None
            if target is None:
                messages.error(request, 'Такого учасника в групі немає.')
            elif target == request.user:
                messages.warning(request, 'Вийти з групи можна через кнопку «Покинути групу».')
            else:
                services.remove_user_from_group(group, target)
                messages.success(request, f'Користувача «{target.username}» видалено з групи.')
            return redirect('notes_app:group_detail', pk=pk)

        elif action == 'leave':
            group_name = group.name
            services.remove_user_from_group(group, request.user)
            messages.info(request, f'Ви покинули групу «{group_name}».')
            return redirect('notes_app:group_list')

    return render(request, 'notes_app/group_detail.html', {
        'group':      group,
        'members':    group.user_set.all(),
        'error':      error,
        'can_manage': can_manage,                         # the template hides management buttons
        'owner':      selectors.get_group_owner(group),   # the "Власник" badge
    })


@login_required
def group_delete(request, pk):
    """
    Deleting a group.
    Only the owner (or a superuser) may delete it; everyone else → 403.
    """
    group = get_object_or_404(Group, pk=pk)
    # Only the owner may delete the group (and the whole chat history — CASCADE).
    if not selectors.can_manage_group(group, request.user):
        raise PermissionDenied   # 403: we know it exists, but we have no right
    if request.method == 'POST':
        name = group.name
        services.delete_group(group)
        messages.warning(
            request,
            f'Групу «{name}» видалено. Спільні нотатки і списки стали особистими.'
        )
        return redirect('notes_app:group_list')
    return render(request, 'notes_app/group_confirm_delete.html', {'group': group})
```

**Key pattern — one view, three actions:**

```
POST /groups/5/   {action: 'add',    username: 'bob'}     → add Bob
POST /groups/5/   {action: 'remove', user_pk: 99}         → remove user.pk=99
POST /groups/5/   {action: 'leave'}                       → the current user leaves

Why one view rather than three URLs?
  - All group management logic is in one place
  - A shared membership check in the view
  - Easier to test (one TestCase test class)
  - Fewer URL patterns
```

### 10.1 The `remove` branch

- `can_manage` — only the owner (or a superuser) may remove others;
- `remove_pk.isdigit()` — a non-numeric `user_pk` never reaches the database query;
- `group.user_set.filter(pk=...)` — we search only among members of **this** group, not the whole `User` table.

**Why `PermissionDenied` (403) and not `Http404`?** A member already **sees** the group, so hiding its existence makes no sense: 403 says "the group exists, but this action is not for you".
An outsider (not a member) gets a 404 — for them the group "does not exist".

### 10.2 Who can do what

| Action | Owner | Member | Not in the group | Superuser (not a member) |
|---|---|---|---|---|
| See the group, members, chat | ✅ | ✅ | ❌ 404 | ❌ 404 in `group_detail` |
| Add a member (`add`) | ✅ | ✅ | ❌ 404 | ❌ 404 |
| Remove a member (`remove`) | ✅ | ❌ 403 | ❌ 404 | ❌ 404 (not a member) |
| Leave the group (`leave`) | ✅ (ownership passes on) | ✅ | ❌ 404 | — |
| Delete the group (`group_delete`) | ✅ | ❌ 403 | ❌ 403 | ✅ |

`group_delete` uses `get_object_or_404(Group, pk=pk)` without a membership check, so an outsider gets a 403 there, and a superuser can delete any group. To assign an owner to an old group, use `/admin/` (step 7.3).

### 10.3 Check yourself

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_views.GroupOwnershipViewTest -v 2
```

By hand with demo data (the owner of both groups is `demo_dmytro`):

1. Log in as `demo_olena` → "Групи" → `demo_сім'я`: there are no ✕ buttons next to members and no "Видалити групу"; `demo_dmytro` has the "Власник" badge.
2. As `demo_olena`, open `/groups/<pk>/delete/` by hand → **403 Forbidden**.
3. Log in as `demo_dmytro` → the buttons are there, removing and deleting work.

**Documentation:**

- [`PermissionDenied`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#permissiondenied)
- [Django testing tools](https://docs.djangoproject.com/en/5.2/topics/testing/tools/)

---

## Step 11 — Group Templates

**Location:** `notes_app/templates/notes_app/`

### `group_list.html` — group cards

```html
{% extends 'layouts/dashboard.html' %}
{% block topbar_title %}Мої групи{% endblock %}
{% block content %}

<div class="d-flex justify-content-between align-items-center mb-4">
  <h5 class="fw-semibold mb-0">
    <i class="bi bi-people me-2 text-primary"></i>Мої групи
  </h5>
  <a href="{% url 'notes_app:group_create' %}" class="btn btn-primary btn-sm">
    <i class="bi bi-person-plus me-1"></i>Нова група
  </a>
</div>

{% if groups %}
<div class="row row-cols-1 row-cols-md-3 g-3">
  {% for group in groups %}
  <div class="col">
    <div class="card h-100 shadow-sm border-0">
      <div class="card-body">
        <h6 class="fw-semibold mb-1">{{ group.name }}</h6>
        <p class="text-muted small mb-0">
          <i class="bi bi-person me-1"></i>
          {{ group.member_count }} учасник{{ group.member_count|pluralize:",и,ів" }}
          {# member_count = annotate from the get_user_groups selector #}
        </p>
      </div>
      <div class="card-footer bg-transparent border-0 pt-0">
        <a href="{% url 'notes_app:group_detail' group.pk %}"
           class="btn btn-outline-primary btn-sm">
          <i class="bi bi-arrow-right me-1"></i>Відкрити
        </a>
        <a href="{% url 'notes_app:group_chat' group.pk %}"
           class="btn btn-outline-success btn-sm ms-1">
          <i class="bi bi-chat me-1"></i>Чат
        </a>
      </div>
    </div>
  </div>
  {% endfor %}
</div>

{% else %}
<div class="text-center py-5 text-muted">
  <i class="bi bi-people display-4 mb-3"></i>
  <h6>Груп ще немає</h6>
  <p class="small">Створи групу і додай учасників для спільного доступу до нотаток.</p>
  <a href="{% url 'notes_app:group_create' %}" class="btn btn-primary btn-sm">
    Створити першу групу
  </a>
</div>
{% endif %}

{% endblock %}
```

### `group_detail.html` — members and actions

```html
{% extends 'layouts/dashboard.html' %}
{% block topbar_title %}Група: {{ group.name }}{% endblock %}
{% block content %}

<div class="row g-4">

  <!-- ── Member list ── -->
  <div class="col-md-6">
    <div class="card shadow-sm">
      <div class="card-header d-flex justify-content-between align-items-center">
        <h6 class="mb-0">
          <i class="bi bi-people me-2"></i>Учасники ({{ members.count }})
        </h6>
      </div>
      <ul class="list-group list-group-flush">
        {% for member in members %}
        <li class="list-group-item d-flex justify-content-between align-items-center">
          <span>
            <i class="bi bi-person-circle me-2 text-muted"></i>
            {{ member.username }}
            {% if member == request.user %}
              <span class="badge bg-success rounded-pill ms-1">Ти</span>
            {% endif %}
            {% if owner and member == owner %}
              <span class="badge bg-warning text-dark ms-1 small">Власник</span>
            {% endif %}
          </span>
          <!-- Remove a member — action=remove: only the owner sees the button -->
          {% if can_manage and member != request.user %}
          <form method="post" class="d-inline">
            {% csrf_token %}
            <input type="hidden" name="action" value="remove">
            <input type="hidden" name="user_pk" value="{{ member.pk }}">
            <button type="submit"
                    class="btn btn-outline-danger btn-sm"
                    onclick="return confirm('Видалити {{ member.username|escapejs }} з групи?')">
              <i class="bi bi-x-lg"></i>
            </button>
          </form>
          {% endif %}
        </li>
        {% endfor %}
      </ul>
    </div>
  </div>

  <!-- ── Actions panel ── -->
  <div class="col-md-6">

    <!-- Add a member — action=add -->
    <div class="card shadow-sm mb-3">
      <div class="card-header">
        <h6 class="mb-0"><i class="bi bi-person-plus me-2"></i>Додати учасника</h6>
      </div>
      <div class="card-body">
        {% if error %}
        <div class="alert alert-danger py-2 small mb-3">
          <i class="bi bi-exclamation-circle me-1"></i>{{ error }}
        </div>
        {% endif %}
        <form method="post" class="d-flex gap-2">
          {% csrf_token %}
          <input type="hidden" name="action" value="add">
          <input type="text"
                 name="username"
                 class="form-control form-control-sm"
                 placeholder="username учасника"
                 required>
          <button type="submit" class="btn btn-primary btn-sm">
            <i class="bi bi-plus-lg"></i>
          </button>
        </form>
      </div>
    </div>

    <!-- Group chat -->
    <div class="card shadow-sm mb-3">
      <div class="card-body d-flex align-items-center gap-3">
        <i class="bi bi-chat-dots-fill text-success fs-4"></i>
        <div>
          <h6 class="mb-0">Груповий чат</h6>
          <p class="text-muted small mb-0">WebSocket чат у реальному часі</p>
        </div>
        <a href="{% url 'notes_app:group_chat' group.pk %}"
           class="btn btn-outline-success btn-sm ms-auto">
          Відкрити чат
        </a>
      </div>
    </div>

    <!-- Danger zone: leave or delete -->
    <div class="card border-danger shadow-sm">
      <div class="card-header border-danger">
        <h6 class="text-danger mb-0">
          <i class="bi bi-exclamation-triangle me-2"></i>Небезпечна зона
        </h6>
      </div>
      <div class="card-body">
        <!-- Leave the group — action=leave -->
        <form method="post" class="d-inline">
          {% csrf_token %}
          <input type="hidden" name="action" value="leave">
          <button type="submit"
                  class="btn btn-outline-danger btn-sm me-2"
                  onclick="return confirm('Покинути групу «{{ group.name|escapejs }}»?')">
            <i class="bi bi-door-open me-1"></i>Покинути групу
          </button>
        </form>
        <!-- Delete the group — a separate URL (GET → confirm page), owner only -->
        {% if can_manage %}
        <a href="{% url 'notes_app:group_delete' group.pk %}"
           class="btn btn-danger btn-sm">
          <i class="bi bi-trash me-1"></i>Видалити групу
        </a>
        {% endif %}
      </div>
    </div>

  </div>
</div>
{% endblock %}
```

!!! warning "Hiding a button ≠ protecting the action"
    `{% if can_manage %}` only removes the buttons from the interface. The **view** is what protects: `raise PermissionDenied` in the `remove` branch and in `group_delete`, so a POST from DevTools or `curl` gets a 403.

### Escaping in a JavaScript context: `|escapejs` { #escapejs }

In `onclick="return confirm('...')"` the group name ends up inside a **JS string**. HTML autoescaping does not help here: the browser first decodes the attribute (`&#x27;` → `'`) and only then runs the JavaScript, so a quote from the name `x');alert(1);('` would close the string.
`|escapejs` replaces `'`, `"`, `;`, `<`, `>` with `\uXXXX` sequences — for JS they are the same characters, but **inside the string**.

| Where the value is inserted | What to use |
|---|---|
| HTML text, `<p>{{ x }}</p>`, attribute `value="{{ x }}"` | autoescaping (nothing to add) |
| A JS string inside `onclick="..."` or `<script>` | <code>{{ x&#124;escapejs }}</code> |
| Data (dict, list) for JavaScript | <code>{{ data&#124;json_script:"id" }}</code> + `JSON.parse(...)` |

!!! tip "Even better — no inline JS"
    Put the name in a `data-` attribute (`data-name="{{ group.name }}"` is an HTML context) and read it from a script via `element.dataset.name`.

Checked by `GroupNameEscapingTest` (`notes_app/tests/test_views.py`).

**Documentation:**

- [The `escapejs` filter](https://docs.djangoproject.com/en/5.2/ref/templates/builtins/#escapejs)
- [The `json_script` filter](https://docs.djangoproject.com/en/5.2/ref/templates/builtins/#json-script)
- [Django: XSS protection](https://docs.djangoproject.com/en/5.2/topics/security/#cross-site-scripting-xss-protection)
- [OWASP: XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)

### `group_confirm_delete.html`

```html
{% extends 'layouts/dashboard.html' %}
{% block topbar_title %}Видалення групи{% endblock %}
{% block content %}

<div class="card border-danger shadow-sm" style="max-width: 500px;">
  <div class="card-header bg-danger text-white">
    <h6 class="mb-0">
      <i class="bi bi-trash me-2"></i>Видалення групи «{{ group.name }}»
    </h6>
  </div>
  <div class="card-body">
    <div class="alert alert-warning">
      <strong><i class="bi bi-exclamation-triangle me-1"></i>Після видалення:</strong>
      <ul class="mb-0 mt-2 ps-3">
        <li>Група та список учасників видаляться <strong>назавжди</strong>.</li>
        <li>Нотатки і списки покупок <strong>НЕ видаляються</strong> —
            вони стають особистими (<code>group = NULL</code>
            через <code>on_delete=SET_NULL</code>).</li>
        <li>Чат групи і всі повідомлення <strong>видаляться</strong>
            (<code>ChatMessage.group FK CASCADE</code>).</li>
      </ul>
    </div>
    <form method="post">
      {% csrf_token %}
      <button type="submit" class="btn btn-danger me-2">
        <i class="bi bi-trash me-1"></i>Так, видалити
      </button>
      <a href="{% url 'notes_app:group_detail' group.pk %}"
         class="btn btn-outline-secondary">
        Скасувати
      </a>
    </form>
  </div>
</div>

{% endblock %}
```

> **Note on `ChatMessage`:** `notes_chat_app` also has `ChatMessage.group FK(Group, CASCADE)`. So when a group is deleted, the chat and all its messages are deleted (not `SET_NULL`). Notes and shopping lists are protected via `SET_NULL`.

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| <code>Q(user=user) &#124; Q(shared_with=user)</code> without `.distinct()` | duplicates in the list, `.get()` → `MultipleObjectsReturned` → 500 | add `.distinct()` |
| Checking only membership for `remove` / `group_delete` | any member deletes the group together with the whole chat (CASCADE) | `selectors.can_manage_group()` + `raise PermissionDenied` |
| `if group.ownership:` for a group without an owner | `GroupOwnership.DoesNotExist` → 500 | `try/except` in `get_group_owner()` |
| `User.objects.get(pk=request.POST['user_pk'])` | `pk='abc'` → `ValueError` → 500; a person from outside this group can be "removed" | `remove_pk.isdigit()` + `group.user_set.filter(pk=...)` |
| `Group` and `GroupOwnership` created without a transaction | an error halfway leaves a group without an owner | both `create()` calls in one `transaction.atomic()` |
| Only hiding the button with `{% if can_manage %}` | a POST from DevTools or `curl` goes through | permission check in the view |
| `{{ group.name }}` inside `onclick="..."` | XSS: the name `x');alert(1);('` runs JS | <code>{{ group.name&#124;escapejs }}</code> or a `data-` attribute |

---

## Next

Next chapter: [Security Settings](security_settings.md) — a table of security settings, `DEBUG=True` leaks, HTTPS production settings.
