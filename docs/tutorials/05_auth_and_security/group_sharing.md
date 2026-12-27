---
title: "Спільний доступ у Django через групи: нотатки для сім'ї"
description: "Як поділитися нотаткою з групою в Django: поле group у моделі, умова Q, власник групи, запрошення учасників, сторінки груп і типові помилки."
---

# Спільний доступ у Django через групи: нотатки для сім'ї

**Коротко.** Щоб кілька людей бачили спільний список, додай у модель `ForeignKey` на `Group` і шукай записи умовою `Q(user=user) | Q(group__in=user.groups.all())`. Учасники групи читають запис, а змінювати його може лише власник.

Що вже є: кожен бачить лише своє. Що додає ця сторінка: **спільне через групу** — Django `Group` і Q-фільтр «моє або моїх груп».

> **Ідея:** Дмитро хоче ділитися списком покупок і нагадуваннями з мамою.
> Він створює групу «Сім'я» і додає Олену.
> Нотатки та списки покупок, позначені цією групою, бачать обоє.

---

## Django вбудована модель Group

Django вже має готову модель `Group` у `django.contrib.auth`:

```python
from django.contrib.auth.models import Group

# Кожна Group має:
#   id          — PK
#   name        — назва ('Сімя', 'Команда', 'Клас')
#   user_set    — M2N зв'язок з User (через auth_user_groups junction table)
#   permissions — M2N зв'язок з Permission (для role-based access — не наш випадок)

# У notes_app ми використовуємо Group для ШЕРИНГУ ДАНИХ між юзерами,
# а не для Django Permission System (is_staff, is_superuser, permissions).
```

### ER-Діаграма: User, Group, Note, ShoppingList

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
│ user_id   (FK → User,  CASCADE)  ← обов'язковий: хто власник               │
│ group_id  (FK → Group, SET_NULL) ← необов'язковий: для шерингу             │
│ notebook_id (FK → Notebook, SET_NULL)                                       │
│ priority, is_pinned, is_archived ...                                        │
└────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────────┐
│                                ShoppingList                                 │
│────────────────────────────────────────────────────────────────────────────│
│ user_id   (FK → User,  CASCADE)  ← власник                                 │
│ group_id  (FK → Group, SET_NULL) ← для шерингу                             │
└────────────────────────────────────────────────────────────────────────────┘

Якщо group_id = NULL  → особиста нотатка (тільки user_id бачить)
Якщо group_id = 5     → групова нотатка (всі члени групи 5 бачать)
```

---

## Group FK у моделях: Note і ShoppingList

**Місце:** `notes_app/models.py`

```python
from django.contrib.auth.models import User, Group


class Note(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='notes'
    )
    # ── Group FK: для спільного доступу ──────────────────────────────────────
    group = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,  # ← SET_NULL, не CASCADE!
        null=True,                   # ← NULL = особиста нотатка (за замовчуванням)
        blank=True,                  # ← у формі поле необов'язкове
        related_name='notes',
    )
    # ── решта полів ───────────────────────────────────────────────────────────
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
    # ShoppingList теж має group FK для шерингу:
    group = models.ForeignKey(
        Group,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='shopping_lists',
    )
    title = models.CharField(max_length=200)
    store_name = models.CharField(max_length=100, blank=True)
```

### Чому `SET_NULL`, а не `CASCADE`?

```
CASCADE:  видалення групи → видаляються ВСІ нотатки групи
          Дмитро видаляє «Сім'я» → Олена втрачає спільні нотатки!
          Несподівано і незворотньо.

SET_NULL: видалення групи → нотатки залишаються, але стають особистими (group=NULL)
          Дмитро видаляє групу → нотатки переходять до особистих просторів власників
          Безпечна поведінка: дані не губляться, тільки шерінг зупиняється.

Django виконує SET_NULL автоматично в CASCADE delete:
  DELETE FROM auth_group WHERE id=5
  → UPDATE note SET group_id=NULL WHERE group_id=5     ← автоматично!
  → UPDATE shoppinglist SET group_id=NULL WHERE group_id=5  ← теж!
```

---

!!! tip "Інтерактивна схема"
    [Спільний доступ через групи: 200, 302, 404 і 403](../../interactive/group_sharing_flow.html){ target=_blank }

## Q-filter: "мої або групові"

```python
# notes_app/selectors.py
from django.db.models import Q

def get_user_notes(user, *, archived=False, notebook=None, tag=None, search=None):
    """Повертає нотатки юзера + нотатки груп де він є членом."""
    user_groups = user.groups.all()   # всі групи юзера (1 SQL)
    qs = Note.objects.filter(
        Q(user=user) |               # власні нотатки
        Q(group__in=user_groups),    # нотатки груп де user є членом
        is_archived=archived,
    ).select_related('notebook', 'group').prefetch_related('tags')
    # ...
    return qs.order_by('-is_pinned', '-priority', '-updated_at')
```

```
Дмитро є в групах: [Сім'я(id=1), Команда(id=3)]

SQL (спрощено):
  SELECT * FROM note
  WHERE (user_id = 42)              -- особисті нотатки Дмитра
     OR (group_id IN (1, 3))        -- нотатки його груп
  AND is_archived = FALSE
  ORDER BY is_pinned DESC, priority DESC, updated_at DESC
```

---

## Порівняння підходів до шерингу

| | M2M `shared_with` (TodoList) | Group FK (Note, ShoppingList) |
|--|------------------------------|-------------------------------|
| **Де** | `TodoList.shared_with = ManyToManyField(User)` | `Note.group = ForeignKey(Group)` |
| **Кому шерити** | Конкретним юзерам (список осіб) | Всім членам групи |
| **Управління** | Через форму з чекбоксами | Через `/groups/<pk>/` |
| **Коли підходить** | "Поділитись з конкретним Тарасом" | "Поділитись з усією командою" |
| **Видалення** | `ManyToMany` запис видаляється | `SET_NULL` → нотатка стає особистою |

!!! warning "M2M у `Q(...)` — разом з `.distinct()`"
    `Q(group__in=...)` фільтрує по ForeignKey — дублів немає. `Q(shared_with=user)` робить JOIN з проміжною таблицею, і список, яким поділились з кількома людьми, повертається кількома рядками.
    Тому: `TodoList.objects.filter(Q(user=user) | Q(shared_with=user)).distinct()`.
    Детально — [Q + ManyToMany: чому з'являються дублікати](../../03_database_and_orm/django_orm_full.md#q-m2m-duplicates).

---

## Крок 7 — Власник групи: модель `GroupOwnership`

Членство відповідає на питання «хто **бачить** групу», а власник — «хто нею **керує**»: виключає учасників і видаляє групу (разом з нею через `CASCADE` зникає вся історія чату).

Вбудована `django.contrib.auth.models.Group` має лише `name` і `permissions`, а міграції застосунку `auth` належать Django. Тому власника зберігаємо в **окремій моделі зі зв'язком 1:1** — так само, як `UserProfile` розширює `User`.

| Поле | Тип | `on_delete` | Що відбувається |
|---|---|---|---|
| `group` | `OneToOneField(Group)` | `CASCADE` | група видалена → запис про власника теж зникає |
| `owner` | `ForeignKey(User, null=True)` | `SET_NULL` | акаунт власника видалено → група лишається, але **без власника** |

### 7.1 Модель

**Файл:** `notes_app/models.py` — додай у кінець файлу:

```python
class GroupOwnership(models.Model):
    """Власник групи — хто може виключати учасників і видаляти групу."""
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

`related_name='ownership'` дає `group.ownership`, а `related_name='owned_groups'` — `user.owned_groups.all()`.

### 7.2 Міграція

```bash
docker compose run --rm web python manage.py makemigrations notes_app
docker compose run --rm web python manage.py migrate
```

Django створить `notes_app/migrations/0005_groupownership.py` з операцією `CreateModel`. Вона залежить від `auth` (посилання на `auth.group`) і від `0004_chatmessage`.
Файл міграції комітять разом з моделлю — на сервері виконується лише `migrate`.

!!! note "Старі групи не мають власника"
    Міграція створює **порожню** таблицю. Для груп, створених до неї, `get_group_owner()` поверне `None`, і керувати ними зможе лише суперкористувач.
    Власника не призначаємо автоматично («перший учасник»): у старих даних невідомо, хто насправді створив групу.

### 7.3 Admin і демо-дані

**Файл:** `notes_app/admin.py`

```python
@admin.register(GroupOwnership)
class GroupOwnershipAdmin(admin.ModelAdmin):
    list_display = ('group', 'owner', 'created_at')
    list_select_related = ('group', 'owner')
    search_fields = ('group__name', 'owner__username')
```

Суперкористувач відкриває `/admin/` → «Власники груп» → «Додати» → обирає групу і власника. `list_select_related` прибирає N+1 у списку admin.

У `seed_demo_data` перший учасник групи стає власником через `GroupOwnership.objects.update_or_create(group=group, defaults={"owner": owner})` — повторний запуск не створює другий запис. Власник обох демо-груп — `demo_dmytro`.

**Документація:**

- [OneToOneField](https://docs.djangoproject.com/en/5.2/ref/models/fields/#onetoonefield)
- [Приклад зв'язку один-до-одного](https://docs.djangoproject.com/en/5.2/topics/db/examples/one_to_one/)
- [Модель Group](https://docs.djangoproject.com/en/5.2/ref/contrib/auth/#group-model)
- [Розширення існуючої моделі User (той самий прийом 1:1)](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/#extending-the-existing-user-model)
- [Міграції](https://docs.djangoproject.com/en/5.2/topics/migrations/)

---

## Крок 8 — Selectors update для Group

**Місце:** `notes_app/selectors.py`

```python
from django.db.models import Q, Count
from django.contrib.auth.models import Group
from .models import Note, Notebook, Tag


def get_user_notes(user, *, archived=False, notebook=None, tag=None, search=None):
    """
    Повертає нотатки юзера + нотатки груп де він є членом.

    Q(user=user) | Q(group__in=user_groups) — ключовий Q-фільтр.
    select_related/prefetch_related: мінімум SQL запитів (без N+1).
    """
    user_groups = user.groups.all()
    qs = Note.objects.filter(
        Q(user=user) | Q(group__in=user_groups),   # власні або групові
        is_archived=archived,
    ).select_related(
        'notebook',   # JOIN → без +1 SQL при відображенні кольору записника
        'group',      # JOIN → без +1 SQL при відображенні назви групи
    ).prefetch_related(
        'tags',       # IN query → без +1 SQL при відображенні тегів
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
    """Групи юзера з кількістю учасників (annotate)."""
    return user.groups.annotate(
        member_count=Count('user')
        # annotate: додає поле 'member_count' до кожного Group об'єкта
        # SQL: SELECT g.*, COUNT(ug.user_id) as member_count
        #        FROM auth_group g
        #        JOIN auth_user_groups ug ON ug.group_id = g.id
        #        WHERE g.id IN (Alice's group ids)
        #        GROUP BY g.id
    ).order_by('name')


def get_group_with_members(group_id, user):
    """
    Повертає групу з учасниками ТІЛЬКИ якщо юзер є її членом.
    Якщо не член → None (не Http404 — вирішує view).
    """
    try:
        group = Group.objects.prefetch_related('user_set').get(pk=group_id)
        if not group.user_set.filter(pk=user.pk).exists():
            return None   # не член → view поверне 404
        return group
    except Group.DoesNotExist:
        return None
```

### 8.1 Хто власник і хто може керувати

**Файл:** `notes_app/selectors.py` — додай імпорт `GroupOwnership` і дві функції:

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

Зворотний доступ до `OneToOneField` (`group.ownership`) **не повертає `None`**, коли запису немає, — він кидає `GroupOwnership.DoesNotExist`, тому потрібен `try/except`.
`None` означає: група створена до міграції `0005` або акаунт власника видалено (`SET_NULL`). Такою групою керує лише суперкористувач.

Правило «керувати = власник або суперкористувач» живе **в одному місці** — `can_manage_group()`. Його використовують view (`group_detail`, `group_delete`) і шаблон (змінна `can_manage`).

**Пояснення `select_related` vs `prefetch_related`:**

```python
# select_related: JOIN → один SQL запит
# Використовується для ForeignKey і OneToOne (N-to-1)
.select_related('notebook')
# SQL: SELECT note.*, nb.* FROM note LEFT JOIN notebook nb ON note.notebook_id = nb.id

# prefetch_related: окремий IN запит → два SQL запити
# Використовується для ManyToMany (M-to-N)
.prefetch_related('tags')
# SQL 1: SELECT note.* FROM note WHERE ...
# SQL 2: SELECT tag.* FROM tag INNER JOIN note_tags ON ... WHERE note_id IN (1,2,3,...)

# Без select_related/prefetch_related → N+1 проблема:
# 10 нотаток → 10 запитів для notebook + 10 для tags = 21 SQL запит!
# З оптимізацією → 2 SQL запити (notes JOIN notebooks + tags)
```

---

## Крок 9 — Services update для Group

**Місце:** `notes_app/services.py`

```python
from django.contrib.auth.models import Group, User
from django.db import transaction


def create_group(*, name, creator):
    """
    Створює групу, додає creator як першого учасника і робить його власником.

    Без транзакції: якщо add() провалиться → Group існує без учасників.
    З atomic(): усі три операції або всі три rollback.
    """
    with transaction.atomic():
        group = Group.objects.create(name=name)
        group.user_set.add(creator)   # M:N INSERT у auth_user_groups
        GroupOwnership.objects.create(group=group, owner=creator)   # INSERT у notes_app_groupownership
    return group


def add_user_to_group(group, username):
    """
    Додає юзера до групи за username.
    Повертає (True, '') або (False, 'повідомлення про помилку').

    Чому не raise Exception?
    View очікує tuple (ok, msg) щоб відобразити помилку у формі без 500.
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
    Видаляє юзера з групи. M:N DELETE з auth_user_groups.

    Якщо групу покидає власник — власність переходить до учасника
    з найменшим pk (найстаріший акаунт). Якщо учасників не лишилось —
    група залишається без власника.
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
    Видаляє групу.
    Django автоматично SET_NULL для Note.group і ShoppingList.group.
    Жодних нотаток не втрачається.
    """
    group_pk = group.pk
    with transaction.atomic():
        group.delete()
        transaction.on_commit(lambda: _notify_group_chat(group_pk, {'type': 'group.deleted'}))
```

У `notes_app/services.py` додай `from django.db import transaction` і `GroupOwnership` в імпорт з `.models`.

### 9.1 Як сервіси працюють з власником

- `create_group` — `Group`, перший учасник і `GroupOwnership` створюються в одному `atomic()`: група без власника не з'явиться навіть при помилці посередині.
- `remove_user_from_group` — якщо йде власник, власність переходить до учасника з найменшим `pk`; якщо учасників не лишилось, `owner = NULL` (керує суперкористувач).
- `delete_group` — після коміту в чат іде подія `group.deleted`, щоб відкриті вкладки дізналися, що групи більше немає.

**`select_for_update()`** блокує рядок `GroupOwnership` до кінця транзакції: якщо власник натиснув «Покинути групу» у двох вкладках, другий запит чекає на перший і бачить уже оновлений запис.
**`transaction.on_commit()`** відкладає повідомлення в чат (`_notify_group_chat`) до моменту, коли транзакцію справді збережено; після відкату хибного «тебе виключили» не буде.

### 9.2 Перевір себе

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_services.GroupServiceTest -v 2
```

Власника перевіряють `test_create_group_makes_creator_owner`, `test_owner_leaving_transfers_ownership`, `test_last_owner_leaving_leaves_group_without_owner`, `test_removing_regular_member_keeps_owner`.

**Документація:**

- [`transaction.atomic()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#django.db.transaction.atomic)
- [Дії після коміту: `on_commit()`](https://docs.djangoproject.com/en/5.2/topics/db/transactions/#performing-actions-after-commit)
- [`select_for_update()`](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update)

---

## Крок 10 — Group Views

**Місце:** `notes_app/views.py`

```python
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.http import Http404
from . import selectors, services


@login_required
def group_list(request):
    """Список груп до яких належить поточний юзер."""
    groups = selectors.get_user_groups(request.user)
    return render(request, 'notes_app/group_list.html', {'groups': groups})


@login_required
def group_create(request):
    """
    Створення нової групи. Creator автоматично стає першим учасником.

    Валідація — через форму GroupCreateForm, а не вручну через request.POST.get().
    Переваги форм над raw POST:
      • clean_name() перевіряє унікальність назви автоматично
      • Всі помилки доступні через form.errors → рендеримо в шаблоні
      • Узгоджено з іншими view — один підхід у всьому проєкті
      • DRY: логіка валідації в одному місці (forms.py), не в кожному view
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
    Перегляд групи: учасники + дії (додати/видалити/покинути).

    Один view — три дії через один POST:
      action='add'    → додати учасника за username
      action='remove' → видалити конкретного учасника (по user_pk)
      action='leave'  → поточний юзер покидає групу
    """
    group = selectors.get_group_with_members(pk, request.user)
    if group is None:
        raise Http404('Групу не знайдено або у вас немає доступу.')

    error = None
    can_manage = selectors.can_manage_group(group, request.user)   # власник або суперкористувач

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
            # Виключати інших може лише власник групи (або суперкористувач).
            if not can_manage:
                raise PermissionDenied
            remove_pk = request.POST.get('user_pk', '')
            # Нечисловий pk → ігноруємо, а не ValueError.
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
        'can_manage': can_manage,                         # шаблон ховає кнопки керування
        'owner':      selectors.get_group_owner(group),   # бейдж «Власник»
    })


@login_required
def group_delete(request, pk):
    """
    Видалення групи.
    Видалити може тільки власник (або суперкористувач); інші → 403.
    """
    group = get_object_or_404(Group, pk=pk)
    # Видалити групу (і всю історію чату — CASCADE) може лише власник.
    if not selectors.can_manage_group(group, request.user):
        raise PermissionDenied   # 403: знаємо що існує, але не маємо права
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

**Ключовий патерн — один view, три дії:**

```
POST /groups/5/   {action: 'add',    username: 'bob'}     → додати Боба
POST /groups/5/   {action: 'remove', user_pk: 99}         → видалити user.pk=99
POST /groups/5/   {action: 'leave'}                       → поточний юзер іде

Навіщо один view а не три URL?
  - Вся логіка управління групою в одному місці
  - Спільна перевірка членства (membership) у view
  - Простіше для тестування (один тест класу TestCase)
  - Менше URL patterns
```

### 10.1 Гілка `remove`

- `can_manage` — виключати інших може лише власник (або суперкористувач);
- `remove_pk.isdigit()` — нечисловий `user_pk` не доходить до запиту до БД;
- `group.user_set.filter(pk=...)` — шукаємо лише серед учасників **цієї** групи, а не по всій таблиці `User`.

**Чому `PermissionDenied` (403), а не `Http404`?** Учасник уже **бачить** групу, тож ховати її існування немає сенсу: 403 каже «група є, але ця дія не для тебе».
Сторонній користувач (не учасник) отримує 404 — для нього група «не існує».

### 10.2 Хто що може

| Дія | Власник | Учасник | Не в групі | Суперкористувач (не учасник) |
|---|---|---|---|---|
| Бачити групу, учасників, чат | ✅ | ✅ | ❌ 404 | ❌ 404 у `group_detail` |
| Додати учасника (`add`) | ✅ | ✅ | ❌ 404 | ❌ 404 |
| Виключити учасника (`remove`) | ✅ | ❌ 403 | ❌ 404 | ❌ 404 (не учасник) |
| Покинути групу (`leave`) | ✅ (власність переходить далі) | ✅ | ❌ 404 | — |
| Видалити групу (`group_delete`) | ✅ | ❌ 403 | ❌ 403 | ✅ |

`group_delete` використовує `get_object_or_404(Group, pk=pk)` без перевірки членства, тому там сторонній отримує 403, а суперкористувач може видалити будь-яку групу. Призначити власника старій групі — через `/admin/` (крок 7.3).

### 10.3 Перевір себе

```bash
docker compose run --rm web python manage.py test \
  notes_app.tests.test_views.GroupOwnershipViewTest -v 2
```

Вручну з демо-даними (власник обох груп — `demo_dmytro`):

1. Увійди як `demo_olena` → «Групи» → `demo_сім'я`: немає кнопок ✕ біля учасників і немає «Видалити групу»; біля `demo_dmytro` бейдж «Власник».
2. Як `demo_olena` відкрий вручну `/groups/<pk>/delete/` → **403 Forbidden**.
3. Увійди як `demo_dmytro` → кнопки є, виключення і видалення працюють.

**Документація:**

- [`PermissionDenied`](https://docs.djangoproject.com/en/5.2/ref/exceptions/#permissiondenied)
- [Інструменти тестування Django](https://docs.djangoproject.com/en/5.2/topics/testing/tools/)

---

## Крок 11 — Group Templates

**Місце:** `notes_app/templates/notes_app/`

### `group_list.html` — картки груп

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
          {# member_count = annotate з get_user_groups selector #}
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

### `group_detail.html` — учасники і дії

```html
{% extends 'layouts/dashboard.html' %}
{% block topbar_title %}Група: {{ group.name }}{% endblock %}
{% block content %}

<div class="row g-4">

  <!-- ── Список учасників ── -->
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
          <!-- Видалити учасника — action=remove: кнопку бачить лише власник -->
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

  <!-- ── Панель дій ── -->
  <div class="col-md-6">

    <!-- Додати учасника — action=add -->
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

    <!-- Чат групи -->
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

    <!-- Небезпечна зона: покинути або видалити -->
    <div class="card border-danger shadow-sm">
      <div class="card-header border-danger">
        <h6 class="text-danger mb-0">
          <i class="bi bi-exclamation-triangle me-2"></i>Небезпечна зона
        </h6>
      </div>
      <div class="card-body">
        <!-- Покинути групу — action=leave -->
        <form method="post" class="d-inline">
          {% csrf_token %}
          <input type="hidden" name="action" value="leave">
          <button type="submit"
                  class="btn btn-outline-danger btn-sm me-2"
                  onclick="return confirm('Покинути групу «{{ group.name|escapejs }}»?')">
            <i class="bi bi-door-open me-1"></i>Покинути групу
          </button>
        </form>
        <!-- Видалити групу — окремий URL (GET → confirm page), лише для власника -->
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

!!! warning "Сховати кнопку ≠ захистити дію"
    `{% if can_manage %}` лише прибирає кнопки з інтерфейсу. Захищає **view**: `raise PermissionDenied` у гілці `remove` і в `group_delete`, тому POST з DevTools або `curl` отримає 403.

### Екранування в JavaScript-контексті: `|escapejs` { #escapejs }

У `onclick="return confirm('...')"` назва групи потрапляє в **JS-рядок**. HTML-автоекранування тут не допомагає: браузер спочатку декодує атрибут (`&#x27;` → `'`), і лише потім виконує JavaScript, тож лапка з назви `x');alert(1);('` закрила б рядок.
`|escapejs` замінює `'`, `"`, `;`, `<`, `>` на послідовності `\uXXXX` — для JS це ті самі символи, але **всередині рядка**.

| Де вставляється значення | Що використати |
|---|---|
| HTML-текст, `<p>{{ x }}</p>`, атрибут `value="{{ x }}"` | автоекранування (нічого додавати не треба) |
| JS-рядок усередині `onclick="..."` або `<script>` | <code>{{ x&#124;escapejs }}</code> |
| Дані (словник, список) для JavaScript | <code>{{ data&#124;json_script:"id" }}</code> + `JSON.parse(...)` |

!!! tip "Ще краще — без inline JS"
    Поклади назву в `data-`-атрибут (`data-name="{{ group.name }}"` — HTML-контекст) і читай її зі скрипта через `element.dataset.name`.

Перевіряє `GroupNameEscapingTest` (`notes_app/tests/test_views.py`).

**Документація:**

- [Фільтр `escapejs`](https://docs.djangoproject.com/en/5.2/ref/templates/builtins/#escapejs)
- [Фільтр `json_script`](https://docs.djangoproject.com/en/5.2/ref/templates/builtins/#json-script)
- [Django: захист від XSS](https://docs.djangoproject.com/en/5.2/topics/security/#cross-site-scripting-xss-protection)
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

> **Примітка щодо `ChatMessage`:** у `notes_chat_app` є ще `ChatMessage.group FK(Group, CASCADE)`. Тому при видаленні групи — чат і всі повідомлення видаляються (не `SET_NULL`). Нотатки і списки покупок захищені через `SET_NULL`.

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| <code>Q(user=user) &#124; Q(shared_with=user)</code> без `.distinct()` | дублікати в списку, `.get()` → `MultipleObjectsReturned` → 500 | додати `.distinct()` |
| Для `remove` / `group_delete` перевіряти лише членство | будь-який учасник видаляє групу разом з усім чатом (CASCADE) | `selectors.can_manage_group()` + `raise PermissionDenied` |
| `if group.ownership:` для групи без власника | `GroupOwnership.DoesNotExist` → 500 | `try/except` у `get_group_owner()` |
| `User.objects.get(pk=request.POST['user_pk'])` | `pk='abc'` → `ValueError` → 500; можна «виключити» людину не з цієї групи | `remove_pk.isdigit()` + `group.user_set.filter(pk=...)` |
| `Group` і `GroupOwnership` створюються без транзакції | при помилці посередині — група без власника | обидва `create()` в одному `transaction.atomic()` |
| Лише сховати кнопку `{% if can_manage %}` | POST з DevTools або `curl` проходить | перевірка права у view |
| `{{ group.name }}` всередині `onclick="..."` | XSS: назва `x');alert(1);('` виконує JS | <code>{{ group.name&#124;escapejs }}</code> або `data-`-атрибут |

---

## Далі

Наступна глава: [Security Settings](security_settings.md) — таблиця security налаштувань, `DEBUG=True` витоки, HTTPS production settings.
