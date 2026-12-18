from django.contrib import admin
from .models import Note, Notebook, Tag, Reminder, TodoList, TodoItem, ShoppingList, ShopItem, GroupOwnership

admin.site.register(Note)
admin.site.register(Notebook)
admin.site.register(Tag)
admin.site.register(Reminder)
admin.site.register(TodoList)
admin.site.register(TodoItem)
admin.site.register(ShoppingList)
admin.site.register(ShopItem)


@admin.register(GroupOwnership)
class GroupOwnershipAdmin(admin.ModelAdmin):
    """Суперкористувач може призначити власника групам, створеним до появи GroupOwnership."""
    list_display = ('group', 'owner', 'created_at')
    list_select_related = ('group', 'owner')
    search_fields = ('group__name', 'owner__username')
