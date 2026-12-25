"""
services.py — INSERT / UPDATE / DELETE with business logic.

Детально про services і selectors:
https://nikoriak.dev/notes_chat_app/tutorials/03_crud_and_architecture/services_and_selectors/
"""
import logging

from django.db import transaction
from django.db.models import F, Max

from .models import Note, Notebook, Tag, TodoList, TodoItem, ShoppingList, ShopItem, Reminder, GroupOwnership

logger = logging.getLogger(__name__)


def create_note(*, user, title, content='', notebook=None, priority=1, group=None, tag_ids=None):
    with transaction.atomic():
        note = Note.objects.create(
            user=user, title=title, content=content, notebook=notebook, priority=priority, group=group
        )
        if tag_ids:
            valid_tags = Tag.objects.filter(id__in=tag_ids, user=user)
            note.tags.set(valid_tags)
    return note


def update_note(note, *, title=None, content=None, priority=None,
                notebook=..., is_pinned=None, group=..., tag_ids=None):
    """
    Оновлює лише передані поля.

    notebook і group: ``...`` (за замовчуванням) — не змінювати,
    ``None`` — очистити (нотатка без записника / особиста нотатка).
    """
    changed_fields = []
    if title is not None:
        note.title = title
        changed_fields.append('title')
    if content is not None:
        note.content = content
        changed_fields.append('content')
    if priority is not None:
        note.priority = priority
        changed_fields.append('priority')
    if is_pinned is not None:
        note.is_pinned = is_pinned
        changed_fields.append('is_pinned')
    if notebook is not ...:
        note.notebook = notebook
        changed_fields.append('notebook')
    if group is not ...:
        note.group = group
        changed_fields.append('group')
    with transaction.atomic():
        if changed_fields:
            # auto_now записує updated_at лише тоді, коли поле є в update_fields
            note.save(update_fields=[*changed_fields, 'updated_at'])
        if tag_ids is not None:
            valid_tags = Tag.objects.filter(id__in=tag_ids, user=note.user)
            note.tags.set(valid_tags)
    return note


def delete_note(note):
    note.delete()


def toggle_pin_note(note):
    Note.objects.filter(pk=note.pk).update(is_pinned=~F('is_pinned'))
    note.refresh_from_db(fields=['is_pinned'])
    return note


def archive_note(note):
    Note.objects.filter(pk=note.pk).update(is_archived=True)


def create_notebook(*, user, title, color='#4A90E2', is_default=False):
    with transaction.atomic():
        if is_default:
            Notebook.objects.filter(user=user, is_default=True).update(is_default=False)
        return Notebook.objects.create(user=user, title=title, color=color, is_default=is_default)


def update_notebook(notebook, *, title, description='', color, is_default):
    with transaction.atomic():
        if is_default and not notebook.is_default:
            Notebook.objects.filter(
                user=notebook.user, is_default=True
            ).exclude(pk=notebook.pk).update(is_default=False)
        notebook.title = title
        notebook.description = description
        notebook.color = color
        notebook.is_default = is_default
        notebook.save(update_fields=['title', 'description', 'color', 'is_default'])
    return notebook


def delete_notebook(notebook):
    notebook.delete()


def create_or_get_tag(*, user, name, color='#808080'):
    tag, created = Tag.objects.get_or_create(
        user=user,
        name=name.lower().strip(),
        defaults={'color': color}
    )
    return tag, created


# ─── TodoList ────────────────────────────────────────────────────────────────

def create_todo_list(*, user, title, description=''):
    return TodoList.objects.create(user=user, title=title, description=description)


def update_todo_list(todo_list, *, title, description=''):
    todo_list.title = title
    todo_list.description = description
    todo_list.save(update_fields=['title', 'description'])
    return todo_list


def delete_todo_list(todo_list):
    todo_list.delete()


def complete_todo_list(todo_list):
    with transaction.atomic():
        todo_list.items.filter(is_done=False).update(is_done=True)
        todo_list.is_completed = True
        todo_list.save(update_fields=['is_completed'])


def share_todo_list(todo_list, username):
    from django.contrib.auth.models import User
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return False, f'Користувача «{username}» не знайдено.'
    if user == todo_list.user:
        return False, 'Не можна поділитись із собою.'
    todo_list.shared_with.add(user)
    return True, ''


def unshare_todo_list(todo_list, username):
    from django.contrib.auth.models import User
    try:
        user = User.objects.get(username=username)
        todo_list.shared_with.remove(user)
    except User.DoesNotExist:
        pass


# ─── TodoItem ────────────────────────────────────────────────────────────────

def add_todo_item(todo_list, *, text, due_date=None):
    max_pos = todo_list.items.aggregate(m=Max('order_position'))['m'] or 0
    return TodoItem.objects.create(
        todo_list=todo_list,
        text=text,
        due_date=due_date,
        order_position=max_pos + 1,
    )


def toggle_todo_item(item):
    TodoItem.objects.filter(pk=item.pk).update(is_done=~F('is_done'))
    item.refresh_from_db(fields=['is_done'])
    return item


def delete_todo_item(item):
    item.delete()


# ─── ShoppingList ─────────────────────────────────────────────────────────────

def create_shopping_list(*, user, title, store_name='', group=None):
    return ShoppingList.objects.create(user=user, title=title, store_name=store_name, group=group)


def update_shopping_list(shopping_list, *, title, store_name='', group=None):
    shopping_list.title = title
    shopping_list.store_name = store_name
    shopping_list.group = group
    shopping_list.save(update_fields=['title', 'store_name', 'group'])
    return shopping_list


def delete_shopping_list(shopping_list):
    shopping_list.delete()


def share_shopping_list(shopping_list, username):
    from django.contrib.auth.models import User
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return False, f'Користувача «{username}» не знайдено.'
    if user == shopping_list.user:
        return False, 'Не можна поділитись із собою.'
    shopping_list.shared_with.add(user)
    return True, ''


def unshare_shopping_list(shopping_list, username):
    from django.contrib.auth.models import User
    try:
        user = User.objects.get(username=username)
        shopping_list.shared_with.remove(user)
    except User.DoesNotExist:
        pass


# ─── ShopItem ────────────────────────────────────────────────────────────────

def add_shop_item(shopping_list, *, name, quantity=1, unit='шт', estimated_price=None):
    return ShopItem.objects.create(
        shopping_list=shopping_list,
        name=name,
        quantity=quantity,
        unit=unit,
        estimated_price=estimated_price,
    )


def toggle_shop_item_purchased(item):
    ShopItem.objects.filter(pk=item.pk).update(is_purchased=~F('is_purchased'))
    item.refresh_from_db(fields=['is_purchased'])
    return item


def delete_shop_item(item):
    item.delete()


# ─── Reminder ────────────────────────────────────────────────────────────────

def create_reminder(*, note, remind_at, message='', repeat_pattern='none'):
    return Reminder.objects.create(
        note=note,
        remind_at=remind_at,
        message=message,
        repeat_pattern=repeat_pattern,
    )


def delete_reminder(reminder):
    reminder.delete()


# ─── Group (built-in django.contrib.auth.models.Group) ───────────────────────

def create_group(*, name, creator):
    """Creates a Group, adds the creator as first member and makes them the owner."""
    from django.contrib.auth.models import Group
    with transaction.atomic():
        group = Group.objects.create(name=name)
        group.user_set.add(creator)
        GroupOwnership.objects.create(group=group, owner=creator)
    return group


def add_user_to_group(group, username):
    """Adds a user to a group by username. Returns (True, '') or (False, error)."""
    from django.contrib.auth.models import User
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return False, f'Користувача «{username}» не знайдено.'
    if group.user_set.filter(pk=user.pk).exists():
        return False, f'«{username}» вже є членом цієї групи.'
    group.user_set.add(user)
    return True, ''


def _notify_group_chat(group_pk, event):
    """
    Надсилає подію всім WebSocket-з'єднанням чату групи через channel layer.

    Викликається з transaction.on_commit(): подія йде лише після того,
    як зміна справді збережена в БД. Помилка Redis не повинна ламати
    HTTP-запит, тому лише логуємо її (consumer і так перевіряє членство
    перед кожним повідомленням).
    """
    from asgiref.sync import async_to_sync
    from channels.layers import get_channel_layer

    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    try:
        async_to_sync(channel_layer.group_send)(f'chat_group_{group_pk}', event)
    except Exception:
        logger.exception('Не вдалося надіслати подію %s у чат групи %s', event.get('type'), group_pk)


def remove_user_from_group(group, user):
    """
    Removes user from group.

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
    """Deletes the group. Notes/lists become personal (group=None via SET_NULL)."""
    group_pk = group.pk
    with transaction.atomic():
        group.delete()
        transaction.on_commit(lambda: _notify_group_chat(group_pk, {'type': 'group.deleted'}))


# ─────────────────────────────────────────────────────────────────────────────
# DEMO
# ─────────────────────────────────────────────────────────────────────────────

@transaction.atomic
def create_starter_content(user):
    """Перші записи для гостя демо-стенда: після реєстрації він бачить не порожній екран."""
    notebook = create_notebook(user=user, title='Мої нотатки', is_default=True)
    tag, _ = create_or_get_tag(user=user, name='перші кроки', color='#7c6efa')
    guide = create_note(
        user=user, notebook=notebook, priority=3, tag_ids=[tag.pk],
        title='Що тут спробувати',
        content='1. Створи групу: меню → «Нова група».\n'
                '2. На сторінці групи додай учасника demo_olena.\n'
                '3. Відкрий чат групи, а в іншому браузері увійди як demo_olena '
                '(пароль demo1234) і напиши звідти.',
    )
    toggle_pin_note(guide)
    create_note(
        user=user, notebook=notebook, tag_ids=[tag.pk],
        title='Рецепт сирників',
        content='Сир, яйце, дві ложки борошна. Цю нотатку можна змінити або видалити.',
    )
    todo = create_todo_list(user=user, title='На сьогодні')
    for text in ('Створити групу', 'Написати в чат', 'Додати свою нотатку'):
        add_todo_item(todo, text=text)
    shopping = create_shopping_list(user=user, title='Продукти', store_name='АТБ')
    add_shop_item(shopping, name='Молоко', quantity=2, unit='л', estimated_price=45)
    add_shop_item(shopping, name='Хліб', quantity=1, unit='шт', estimated_price=38)
