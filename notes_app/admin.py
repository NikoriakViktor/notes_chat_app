"""
Адмінка на Unfold: ті самі ModelAdmin, що й у django.contrib.admin, з іншим оформленням.

Детально: https://nikoriak.dev/notes_chat_app/05_frontend_and_templates/django_admin_unfold_full/
"""
from django.conf import settings
from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as DjangoGroupAdmin, UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import Group, User
from unfold.admin import ModelAdmin, TabularInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import (
    ChatMessage, GroupOwnership, Note, Notebook, Reminder, ShopItem, ShoppingList, Tag, TodoItem, TodoList,
)


class OwnedAdmin(ModelAdmin):
    """
    Записи, що мають власника. owner_field — шлях до нього.

    На демо-стенді адмінку показують стороннім (demo_admin, лише перегляд), а реєстрація відкрита.
    Тому всі, крім суперкористувача, бачать там тільки записи демо-персонажів.
    """
    owner_field = 'user'

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if settings.DEMO_LOGIN and not request.user.is_superuser:
            queryset = queryset.filter(**{f'{self.owner_field}__username__startswith': 'demo_'})
        return queryset


@admin.register(Note)
class NoteAdmin(OwnedAdmin):
    list_display = ('title', 'user', 'notebook', 'priority', 'is_pinned', 'updated_at')
    list_filter = ('priority', 'is_pinned', 'is_archived')
    list_select_related = ('user', 'notebook')      # без N+1 у списку
    search_fields = ('title', 'content')
    autocomplete_fields = ('user', 'notebook', 'tags', 'group')
    date_hierarchy = 'created_at'


@admin.register(Notebook)
class NotebookAdmin(OwnedAdmin):
    list_display = ('title', 'user', 'is_default', 'created_at')
    list_select_related = ('user',)
    search_fields = ('title',)
    autocomplete_fields = ('user',)


@admin.register(Tag)
class TagAdmin(OwnedAdmin):
    list_display = ('name', 'user', 'color')
    list_select_related = ('user',)
    search_fields = ('name',)
    autocomplete_fields = ('user',)


@admin.register(Reminder)
class ReminderAdmin(OwnedAdmin):
    owner_field = 'note__user'
    list_display = ('note', 'remind_at', 'repeat_pattern', 'is_sent')
    list_filter = ('is_sent', 'repeat_pattern')
    list_select_related = ('note',)
    autocomplete_fields = ('note',)


class TodoItemInline(TabularInline):
    model = TodoItem
    extra = 0


@admin.register(TodoList)
class TodoListAdmin(OwnedAdmin):
    list_display = ('title', 'user', 'is_completed', 'created_at')
    list_filter = ('is_completed',)
    list_select_related = ('user',)
    search_fields = ('title',)
    autocomplete_fields = ('user', 'shared_with')
    inlines = (TodoItemInline,)


class ShopItemInline(TabularInline):
    model = ShopItem
    extra = 0


@admin.register(ShoppingList)
class ShoppingListAdmin(OwnedAdmin):
    list_display = ('title', 'user', 'store_name', 'group', 'created_at')
    list_select_related = ('user', 'group')
    search_fields = ('title', 'store_name')
    autocomplete_fields = ('user', 'group', 'shared_with')
    inlines = (ShopItemInline,)


@admin.register(ChatMessage)
class ChatMessageAdmin(OwnedAdmin):
    owner_field = 'author'
    list_display = ('content', 'author', 'group', 'timestamp')
    list_select_related = ('author', 'group')
    search_fields = ('content',)
    autocomplete_fields = ('author', 'group')


@admin.register(GroupOwnership)
class GroupOwnershipAdmin(OwnedAdmin):
    """Суперкористувач може призначити власника групам, створеним до появи GroupOwnership."""
    owner_field = 'owner'
    list_display = ('group', 'owner', 'created_at')
    list_select_related = ('group', 'owner')
    search_fields = ('group__name', 'owner__username')
    autocomplete_fields = ('group', 'owner')


# Користувачі й групи зареєстровані в самому Django — перереєстровуємо їх з оформленням Unfold.
admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UserAdmin(DjangoUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


@admin.register(Group)
class GroupAdmin(DjangoGroupAdmin, ModelAdmin):
    pass
