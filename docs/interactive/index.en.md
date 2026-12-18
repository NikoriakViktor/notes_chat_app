# Interactive diagrams

Clickable data-flow diagrams: pick a scenario at the top, step with ‹ › and see where the data goes at each step. Click a block to see the project's real code with its file and function.
Each diagram is a standalone page in Ukrainian; it opens in a new tab.

The diagrams are based on the Notes Chat App code (`notes_project/`, `notes_app/`). Anything the project does not have is marked as an example.

## HTTP, forms, ORM, access

| Diagram (in Ukrainian) | What it shows | Book chapter |
|---|---|---|
| [Form and view data flow](django_form_data_flow.html){ target=_blank } | three scenarios: GET, POST success, POST error | [Django Forms](../04_forms_and_validation/django_forms_full.md) |
| [HTTP request path](request_lifecycle.html){ target=_blank } | GET `/notes/?q=…&tag=…&notebook=…`: `request.GET` → `int()` validation and lookup of own Tag/Notebook → `get_user_notes` → SQL `WHERE` → `render()` with combinable filters (`filter_query`) → 200; POST `/todo/<id>/items/add/`: CSRF → `request.POST` → `TodoItemForm.is_valid()` → `add_todo_item` → `redirect()` 302 (PRG); invalid POST → 302 + `messages.error()`, 403 without CSRF, 404 on another user's list, 302 to login | [Request lifecycle](../02_django_core/request_lifecycle.md) |
| [Login, session and CSRF](auth_login_flow.html){ target=_blank } | LoginView, AuthenticationForm, auth_login → django_session, safe next, CSRF 403, logout by POST only | [Sessions, Login/Logout](../07_auth_and_security/sessions_flow_full.md) |
| [QuerySet → SQL](orm_queryset_flow.html){ target=_blank } | get_user_notes: lazy QuerySet, the Q filter, select_related/prefetch_related, 2 queries vs N+1 (11) | [QuerySet optimization](../03_database_and_orm/query_optimization.md) |
| [Sharing through groups](group_sharing_flow.html){ target=_blank } | Note.group + the Q filter: a member reads (200), editing → 302, a stranger → 404, GroupOwnership → 403 | [Permissions and groups](../07_auth_and_security/permissions_full.md) |
| [Editing and deleting a note](crud_update_delete_flow.html){ target=_blank } | note_edit → NoteForm → update_note → UPDATE → 302; errors → 200; note_delete GET/POST → CASCADE | [Services and Selectors](../tutorials/03_crud_and_architecture/services_and_selectors.md) |

## Real time, API, background jobs

| Diagram (in Ukrainian) | What it shows | Book chapter |
|---|---|---|
| [Group chat over WebSocket](websocket_chat_flow.html){ target=_blank } | handshake through ProtocolTypeRouter → Origin → AuthMiddlewareStack → URLRouter → GroupChatConsumer; history, group_send, refusal as accept() + close 4001/4003/4004 with no reconnect, malformed message, reconnect with backoff after a drop | [Channels and WebSocket](../09_async_and_realtime/channels_websocket.md) |
| [Channel layer: InMemory or Redis](channel_layer_flow.html){ target=_blank } | one message, two processes: without REDIS_URL the event never reaches the other process, with Redis it does | [Channels and WebSocket](../09_async_and_realtime/channels_websocket.md) |
| [From an HTTP action to a chat event](group_events_flow.html){ target=_blank } | services → transaction.on_commit → _notify_group_chat → member_removed / group_deleted → close 4003/4004; Redis failure and the re-check in receive(); 403 for a non-owner | [Channels and WebSocket](../09_async_and_realtime/channels_websocket.md) |
| [Notes REST API (DRF)](rest_api_flow.html){ target=_blank } | DefaultRouter → SessionAuthentication/CSRF → IsAuthenticated → NoteViewSet → serializer → service → JSON: 200, 201, 400, 403, 405 | [Django REST Framework](../06_application_architecture/drf_rest_api_full.md) |
| [Background reminders: Celery](celery_reminder_flow.html){ target=_blank } | reminder_create → Reminder; Beat (60 s) → Redis DB 1 → worker → select_for_update(skip_locked) → is_sent + _schedule_next → send_mail; retry after an SMTP failure | [Django Tasks — Celery](../06_application_architecture/django_tasks_full.md) |

## Boards

| Diagram (in Ukrainian) | What it shows | Book chapter |
|---|---|---|
| [Django ORM — Architecture Board](django_orm_architecture_board.html){ target=_blank } | tables and relations, QuerySet, N+1, the selectors/services layers | [Django ORM](../03_database_and_orm/django_orm_full.md) |
