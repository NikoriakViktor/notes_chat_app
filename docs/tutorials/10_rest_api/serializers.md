---
title: "DRF serializer приклад: окремо для читання і для запису"
description: "Серіалізатор перетворює нотатку на JSON і перевіряє дані від клієнта. Зручно мати два: один показує поля, другий приймає лише те, що клієнт може змінювати."
---

# DRF serializer приклад: окремо для читання і для запису

**Коротко.** Серіалізатор перетворює нотатку на JSON і перевіряє дані від клієнта. Зручно мати два: один показує поля, другий приймає лише те, що клієнт може змінювати. Тоді ніхто не підмінить власника нотатки через тіло запиту.

Що вже є: `notes_chat_app` у Docker із selectors і services. Що додає ця сторінка: **DRF і серіалізатор** — перетворення нотатки на JSON і перевірка вхідних даних.

## Встановлення DRF { #install }

```bash
pip install djangorestframework
```

У `requirements.txt`:

```text
# ── REST API ──────────────────────────────────────────────────────────────────
# djangorestframework: серіалізатори, ViewSet, роутер для /api/notes/ (notes_app/api.py).
djangorestframework>=3.16
```

В `INSTALLED_APPS` (`notes_project/settings.py`) — `"rest_framework"`. І загальні правила API:

```python
# notes_project/settings.py
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
```

| Налаштування | Що означає для Notes Chat App |
|---|---|
| `SessionAuthentication` | API впізнає того, хто увійшов через `/accounts/login/`, — та сама сесія, що й у HTML-частині. Для `POST` з браузерного JavaScript потрібен заголовок `X-CSRFToken`. |
| `IsAuthenticated` | анонім не отримує нічого. Доступ до **конкретних** нотаток обмежують selectors. |

---

## Навіщо серіалізатор { #why }

Серіалізатор робить дві роботи на межі застосунку:

- **назовні**: модель `Note` → словник → JSON;
- **всередину**: JSON від клієнта → перевірені Python-значення (`validated_data`) або помилка `400`.

У HTML-частині другу роботу виконує `ModelForm`. Серіалізатор — її аналог для API.

---

## Що бачить клієнт: `NoteOutputSerializer` { #output }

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

- **Явний `fields`**, а не `"__all__"`. Нове поле моделі не потрапить в API, доки ти сам його не додаси. `user` і `group` клієнтові не віддаються.
- `priority_label` — `source="get_priority_display"`: DRF викликає метод моделі, що повертає підпис із `PRIORITY_CHOICES` (`"🔴 Терміново"` для `4`).
- `notebook` — назва блокнота замість id; `default=None` для нотаток без блокнота.

Що виходить на практиці (реальна відповідь API, див. [ViewSet і роутер](viewset_and_router.md#session)):

```json
{"id": 3, "title": "Нотатка Боба", "content": "", "priority": 4, "priority_label": "🔴 Терміново", "is_pinned": false, "notebook": null}
```

---

## Що клієнт може надіслати: `NoteInputSerializer` { #input }

```python
# notes_app/api.py
class NoteInputSerializer(serializers.Serializer):
    """Що клієнт може надіслати. Власника задає сервер, а не клієнт."""
    title = serializers.CharField(max_length=200)
    content = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=Note.PRIORITY_CHOICES, default=Note.PRIORITY_LOW)
```

Чому **окремий** серіалізатор для входу:

- **Немає поля `user`.** Власника бере сервер з `request.user`. Якби `user` був у вході, Боб міг би надіслати `{"user": 1, ...}` і створити нотатку від імені Аліси — класичне масове призначення (mass assignment).
- **Немає `is_pinned`, `id`.** Закріплення — окрема дія `pin`, id видає база.
- `ChoiceField(choices=Note.PRIORITY_CHOICES)` — лише `1`–`4`; `9` поверне `400`.
- Це `Serializer`, а не `ModelSerializer`: він **лише перевіряє** дані, а створює нотатку service. Так `transaction.atomic()` і перевірка тегів у `services.create_note` працюють і для API.

Помилка валідації — реальна відповідь на `{"priority": 9}`:

```text
bob   POST /api/notes/            400 {"title": ["Це поле обов'язкове."], "priority": ["\"9\" не є коректним вибором."]}
```

Повідомлення українською, бо в проєкті `LANGUAGE_CODE = "uk"` — DRF перекладає свої помилки.

---

**Поглиблено:** [Serializers — Transport Layer](../../06_application_architecture/django_serializers_full.md) — порядок валідації, `validate_<field>`, перетворення помилок домену на HTTP.

**Далі:** [ViewSet і роутер](viewset_and_router.md).
