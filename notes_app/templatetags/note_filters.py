"""
note_filters — посилання на список нотаток зі збереженням інших фільтрів.

Фільтри note_list (q, tag, notebook) комбінуються: посилання на тег не скидає
пошук і записник, а «×» на бейджі прибирає лише свій параметр.

    {% load note_filters %}
    <a href="{% url 'notes_app:note_list' %}{% filter_query tag=tag.pk %}">       ← додати/замінити tag
    <a href="{% url 'notes_app:note_list' %}{% filter_query tag=None %}">         ← прибрати tag
"""
from django import template
from django.http import QueryDict

register = template.Library()


@register.simple_tag(takes_context=True)
def filter_query(context, **changes):
    """
    Повертає "?..." з активних фільтрів сторінки + змін; "" якщо фільтрів немає.

    Активні фільтри беремо з контексту note_list (search, active_tag,
    active_notebook) — це вже перевірені view значення: неіснуючий ?tag=999
    у посилання не потрапить. На інших сторінках цих змінних немає,
    тож посилання не несуть зайвих параметрів.
    Значення None або "" прибирає параметр.
    """
    query = QueryDict(mutable=True)
    if context.get('search'):
        query['q'] = context['search']
    if context.get('active_tag'):
        query['tag'] = str(context['active_tag'].pk)
    if context.get('active_notebook'):
        query['notebook'] = str(context['active_notebook'].pk)
    for name, value in changes.items():
        if value is None or value == '':
            query.pop(name, None)
        else:
            query[name] = str(value)
    encoded = query.urlencode()
    return f'?{encoded}' if encoded else ''
