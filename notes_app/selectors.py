"""
selectors.py — SELECT queries only (no mutations).

Детально про оптимізацію запитів ORM:
https://nikoriakviktor.github.io/notes_chat_app/tutorials/03_crud_and_architecture/queryset_deep/

Доповнення кроку 5 (автентифікація):
  - get_user_notes: includes group notes (Q filter)
  - get_user_shopping_lists: includes group lists
  - get_user_groups, get_group_members: group management selectors
"""
from django.contrib.auth.models import Group
from django.db.models import Count, Q, Prefetch
from django.utils import timezone

from .models import Note, Notebook, Tag, TodoList, TodoItem, ShoppingList, Reminder, GroupOwnership


def get_user_notes(user, *, archived=False, notebook=None, tag=None, search=None):
    user_groups = user.groups.all()
    qs = Note.objects.filter(
        Q(user=user) | Q(group__in=user_groups), is_archived=archived
    ).select_related('notebook', 'group').prefetch_related('tags')

    if notebook is not None:
        qs = qs.filter(notebook=notebook)
    if tag is not None:
        qs = qs.filter(tags=tag)
    if search:
        qs = qs.filter(Q(title__icontains=search) | Q(content__icontains=search))

    return qs.order_by('-is_pinned', '-priority', '-updated_at')


def get_note_detail(user, note_id):
    user_groups = user.groups.all()
    return Note.objects.filter(
        Q(user=user) | Q(group__in=user_groups)
    ).select_related(
        'notebook', 'user'
    ).prefetch_related(
        'tags',
        Prefetch(
            'reminders',
            queryset=Reminder.objects.filter(
                remind_at__gte=timezone.now()
            ).order_by('remind_at'),
            to_attr='upcoming_reminders'
        )
    ).get(id=note_id)


def get_pinned_notes(user, limit=5):
    return Note.objects.filter(
        user=user, is_pinned=True, is_archived=False
    ).select_related('notebook').prefetch_related('tags')[:limit]


def get_user_notebooks(user):
    return Notebook.objects.filter(user=user).annotate(
        note_count=Count('notes', filter=Q(notes__is_archived=False))
    ).order_by('-is_default', 'title')


def get_user_tags(user):
    return Tag.objects.filter(user=user).annotate(
        note_count=Count('notes', filter=Q(notes__is_archived=False))
    ).order_by('name')


def get_user_todo_lists(user):
    return TodoList.objects.filter(user=user).annotate(
        total_items=Count('items'),
        done_items=Count('items', filter=Q(items__is_done=True))
    ).order_by('is_completed', '-created_at')


def get_shared_todo_lists(user):
    return TodoList.objects.filter(shared_with=user).annotate(
        total_items=Count('items'),
        done_items=Count('items', filter=Q(items__is_done=True))
    ).select_related('user').order_by('is_completed', '-created_at')


def get_todo_list_detail(user, pk):
    try:
        return TodoList.objects.prefetch_related(
            'items', 'shared_with'
        ).filter(Q(user=user) | Q(shared_with=user), pk=pk).distinct().get()
    except TodoList.DoesNotExist:
        return None


def shopping_list_access_q(user):
    """
    Одне правило доступу до списку покупок для ВСІХ місць, що його читають:
    власник, користувач у shared_with або учасник групи списку.

    Якщо список показується в переліку, він має відкриватися й на detail-сторінці —
    тому і перелік, і detail, і дії з товарами використовують цю функцію.
    JOIN з M2M може дублювати рядки → завжди разом з .distinct().
    """
    return Q(user=user) | Q(shared_with=user) | Q(group__in=user.groups.all())


def get_user_shopping_lists(user):
    user_groups = user.groups.all()
    return ShoppingList.objects.filter(
        Q(user=user) | Q(group__in=user_groups)
    ).distinct().annotate(
        total_items=Count('items'),
        pending_items=Count('items', filter=Q(items__is_purchased=False))
    ).select_related('group').order_by('-created_at')


def get_shared_shopping_lists(user):
    return ShoppingList.objects.filter(shared_with=user).annotate(
        total_items=Count('items'),
        pending_items=Count('items', filter=Q(items__is_purchased=False))
    ).select_related('user').order_by('-created_at')


def get_shopping_list_detail(user, pk):
    try:
        return ShoppingList.objects.prefetch_related(
            'items', 'shared_with'
        ).filter(shopping_list_access_q(user), pk=pk).distinct().get()
    except ShoppingList.DoesNotExist:
        return None


def get_pending_reminders():
    return Reminder.objects.filter(
        is_sent=False, remind_at__lte=timezone.now()
    ).select_related('note__user')


# ── Group selectors ───────────────────────────────────────────────────────────

def get_user_groups(user):
    """Groups the user belongs to, annotated with member count."""
    return user.groups.annotate(
        member_count=Count('user')
    ).order_by('name')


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


def get_group_with_members(group_id, user):
    """Returns group if user is a member, else None."""
    try:
        group = Group.objects.prefetch_related('user_set').get(pk=group_id)
        if not group.user_set.filter(pk=user.pk).exists():
            return None
        return group
    except Group.DoesNotExist:
        return None


# ── Reminder selectors ────────────────────────────────────────────────────────

def get_due_reminders_for_browser(user):
    """
    Нагадування, що настали за останню годину — для browser toast-нотифікацій.

    Вікно 1 год: якщо користувач відкрив браузер після того як нагадування
    спрацювало, він все одно побачить toast.
    Повертає матеріалізований список словників (безпечно для JSON-серіалізації).
    """
    from datetime import timedelta
    now = timezone.now()
    return list(
        Reminder.objects
        .filter(
            note__user=user,
            remind_at__lte=now,
            remind_at__gte=now - timedelta(hours=1),
        )
        .select_related('note')
        .order_by('remind_at')
        .values('id', 'message', 'remind_at', 'note__title')
    )
