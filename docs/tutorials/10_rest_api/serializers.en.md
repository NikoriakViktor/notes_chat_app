---
title: "Django REST Framework serializer example: input and output"
description: "A DRF serializer example with two classes: one for output, one for input. Validation, field choice and why the client cannot set the owner."
---

# Django REST Framework serializer example: input and output

**In short.** A serializer turns a note into JSON and checks data from the client. It is convenient to have two: one shows the fields, the other accepts only what the client may change. Then nobody can replace the owner of a note through the request body.

What you already have: `notes_chat_app` in Docker with selectors and services. What this page adds: **DRF and a serializer** — turning a note into JSON and validating incoming data.

## Installing DRF { #install }

```bash
pip install djangorestframework
```

In `requirements.txt`:

```text
# ── REST API ──────────────────────────────────────────────────────────────────
# djangorestframework: серіалізатори, ViewSet, роутер для /api/notes/ (notes_app/api.py).
djangorestframework>=3.16
```

Add `"rest_framework"` to `INSTALLED_APPS` (`notes_project/settings.py`), plus the general API rules:

```python
# notes_project/settings.py
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
```

| Setting | What it means for Notes Chat App |
|---|---|
| `SessionAuthentication` | the API recognizes whoever logged in through `/accounts/login/`: the same session as in the HTML part. A `POST` from browser JavaScript needs the `X-CSRFToken` header. |
| `IsAuthenticated` | an anonymous user gets nothing. Access to **specific** notes is limited by the selectors. |

---

## Why a serializer { #why }

A serializer does two jobs at the application boundary:

- **outward**: the `Note` model → a dict → JSON;
- **inward**: JSON from the client → validated Python values (`validated_data`) or a `400` error.

In the HTML part the second job is done by `ModelForm`. A serializer is its counterpart for the API.

---

## What the client sees: `NoteOutputSerializer` { #output }

```python
# notes_app/api.py
class NoteOutputSerializer(serializers.ModelSerializer):
    """Що бачить клієнт: явний список полів, без user і group."""
    priority_label = serializers.CharField(source="get_priority_display", read_only=True)
    notebook = serializers.CharField(source="notebook.title", default=None, read_only=True)

    class Meta:
        model = Note
        fields = ["id", "title", "content", "priority", "priority_label", "is_pinned", "notebook"]
```

- **An explicit `fields`**, not `"__all__"`. A new model field does not get into the API until you add it yourself. `user` and `group` are not given to the client.
- `priority_label`: `source="get_priority_display"`, so DRF calls the model method that returns the label from `PRIORITY_CHOICES` (`"🔴 Терміново"` for `4`).
- `notebook`: the notebook title instead of its id; `default=None` for notes without a notebook.

What you get in practice (a real API response, see [ViewSet and router](viewset_and_router.md#session)):

```json
{"id": 3, "title": "Нотатка Боба", "content": "", "priority": 4, "priority_label": "🔴 Терміново", "is_pinned": false, "notebook": null}
```

---

## What the client may send: `NoteInputSerializer` { #input }

```python
# notes_app/api.py
class NoteInputSerializer(serializers.Serializer):
    """Що клієнт може надіслати. Власника задає сервер, а не клієнт."""
    title = serializers.CharField(max_length=200)
    content = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=Note.PRIORITY_CHOICES, default=Note.PRIORITY_LOW)
```

Why a **separate** serializer for input:

- **There is no `user` field.** The server takes the owner from `request.user`. If `user` were part of the input, Bob could send `{"user": 1, ...}` and create a note on Alice's behalf: classic mass assignment.
- **No `is_pinned`, no `id`.** Pinning is a separate `pin` action, and the database assigns the id.
- `ChoiceField(choices=Note.PRIORITY_CHOICES)` accepts only `1`–`4`; `9` returns `400`.
- It is a `Serializer`, not a `ModelSerializer`: it **only validates** the data, and a service creates the note. This way `transaction.atomic()` and the tag check in `services.create_note` work for the API too.

A validation error, the real response to `{"priority": 9}`:

```text
bob   POST /api/notes/            400 {"title": ["Це поле обов'язкове."], "priority": ["\"9\" не є коректним вибором."]}
```

The messages are in Ukrainian because the project has `LANGUAGE_CODE = "uk"`, and DRF translates its errors.

---

**In depth:** [Serializers — Transport Layer](../../06_application_architecture/django_serializers_full.md): the validation order, `validate_<field>`, turning domain errors into HTTP.

**Next:** [ViewSet and router](viewset_and_router.md).
