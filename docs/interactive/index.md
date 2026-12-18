# Інтерактивні схеми

Клікабельні схеми потоку даних: обираєш сценарій угорі, крокуєш кнопками ‹ › і бачиш, куди йдуть дані на кожному кроці. Натисни блок — і побачиш справжній код проєкту з підписом файлу й функції.
Кожна схема — окрема сторінка, вона відкривається в новій вкладці.

Схеми спираються на код Notes Chat App (`notes_project/`, `notes_app/`). Те, чого в проєкті немає, на схемах позначено як приклад.

## HTTP, форми, ORM, доступ

| Схема | Що показує | Розділ книги |
|---|---|---|
| [Потік даних у формі і view](django_form_data_flow.html){ target=_blank } | три сценарії: GET, POST успіх, POST помилка | [Django Forms](../04_forms_and_validation/django_forms_full.md) |
| [Шлях HTTP-запиту](request_lifecycle.html){ target=_blank } | GET `/notes/?q=…&tag=…&notebook=…`: `request.GET` → валідація `int()` і пошук своїх Tag/Notebook → `get_user_notes` → SQL `WHERE` → `render()` з фільтрами, що комбінуються (`filter_query`) → 200; POST `/todo/<id>/items/add/`: CSRF → `request.POST` → `TodoItemForm.is_valid()` → `add_todo_item` → `redirect()` 302 (PRG); невалідний POST → 302 + `messages.error()`, 403 без CSRF, 404 на чужому списку, 302 на вхід | [Request lifecycle](../02_django_core/request_lifecycle.md) |
| [Вхід, сесія і CSRF](auth_login_flow.html){ target=_blank } | LoginView, AuthenticationForm, auth_login → django_session, безпечний next, CSRF 403, вихід лише POST | [Сесії, Login/Logout](../07_auth_and_security/sessions_flow_full.md) |
| [QuerySet → SQL](orm_queryset_flow.html){ target=_blank } | get_user_notes: лінивий QuerySet, Q-фільтр, select_related/prefetch_related, 2 запити проти N+1 (11) | [Оптимізація QuerySet](../03_database_and_orm/query_optimization.md) |
| [Спільний доступ через групи](group_sharing_flow.html){ target=_blank } | Note.group + Q-фільтр: учасник читає (200), редагування → 302, чужий → 404, GroupOwnership → 403 | [Дозволи та групи](../07_auth_and_security/permissions_full.md) |
| [Редагування і видалення нотатки](crud_update_delete_flow.html){ target=_blank } | note_edit → NoteForm → update_note → UPDATE → 302; помилки → 200; note_delete GET/POST → CASCADE | [Services і Selectors](../tutorials/03_crud_and_architecture/services_and_selectors.md) |

## Реальний час, API, фонові задачі

| Схема | Що показує | Розділ книги |
|---|---|---|
| [Груповий чат через WebSocket](websocket_chat_flow.html){ target=_blank } | handshake через ProtocolTypeRouter → Origin → AuthMiddlewareStack → URLRouter → GroupChatConsumer; історія, group_send, відмова accept() + close 4001/4003/4004 без перепідключення, некоректне повідомлення, перепідключення з backoff після обриву | [Channels and WebSocket](../09_async_and_realtime/channels_websocket.md) |
| [Channel layer: InMemory чи Redis](channel_layer_flow.html){ target=_blank } | одне повідомлення, два процеси: без REDIS_URL подія не доходить до іншого процесу, з Redis — доходить | [Channels and WebSocket](../09_async_and_realtime/channels_websocket.md) |
| [Від HTTP-дії до події в чаті](group_events_flow.html){ target=_blank } | services → transaction.on_commit → _notify_group_chat → member_removed / group_deleted → close 4003/4004; збій Redis і повторна перевірка в receive(); 403 для не власника | [Channels and WebSocket](../09_async_and_realtime/channels_websocket.md) |
| [REST API нотаток (DRF)](rest_api_flow.html){ target=_blank } | DefaultRouter → SessionAuthentication/CSRF → IsAuthenticated → NoteViewSet → серіалізатор → service → JSON: 200, 201, 400, 403, 405 | [Django REST Framework](../06_application_architecture/drf_rest_api_full.md) |
| [Нагадування у фоні: Celery](celery_reminder_flow.html){ target=_blank } | reminder_create → Reminder; Beat (60 с) → Redis DB 1 → worker → select_for_update(skip_locked) → is_sent + _schedule_next → send_mail; повтор після збою SMTP | [Django Tasks — Celery](../06_application_architecture/django_tasks_full.md) |

## Дошки

| Схема | Що показує | Розділ книги |
|---|---|---|
| [Django ORM — Architecture Board](django_orm_architecture_board.html){ target=_blank } | таблиці і зв'язки, QuerySet, N+1, шари selectors/services | [Django ORM](../03_database_and_orm/django_orm_full.md) |
