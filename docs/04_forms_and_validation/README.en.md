---
title: "Django forms guide: Form, ModelForm, validation and crispy"
description: "A Django form takes strings from the browser, checks them on the server and returns safe data in cleaned_data."
---

# Django forms guide: Form, ModelForm, validation and crispy

**In short.** A Django form takes strings from the browser, checks them on the server and returns safe data in `cleaned_data`. This part covers how `Form` and `ModelForm` work, where to write your own checks and how to style a form with crispy-forms.

**Where we are in the story.** Dmytro wants to add notes from his phone, not through the admin. The form has to be convenient and still keep out garbage: empty fields, malformed dates, other people's notebooks. So in this part he builds forms with server-side validation.

A form is a trust boundary: user input becomes safe only after server-side validation. Never trust data from the browser without checking it.

**Prerequisites:** Part III (Models).
**Level:** Intermediate.

---

## Chapters

| Document | What we will learn |
|----------|-----------|
| [Django Forms](django_forms_full.md) | `Form`, `ModelForm`, `clean_<field>()`, `ValidationError`, the PRG pattern, CSRF |
| [Crispy Forms](crispy_forms_full.md) | `FormHelper`, `Layout`, Bootstrap 5 rendering, `{{ form\|crispy }}` |

---

## Key concepts

**Form validation pipeline:**

```
Browser POST
  → Django CsrfViewMiddleware (checks csrfmiddlewaretoken)
  → view: form = NoteForm(request.POST, user=request.user)
  → form.is_valid()
      → field-level validation (required, max_length, ...)
      → clean_<field>() — custom check
      → clean() — cross-field validation
  → if valid: form.cleaned_data → service → redirect
  → if invalid: form with errors → render
```

**ModelForm:**

```python
class NoteForm(forms.ModelForm):
    class Meta:
        model  = Note
        fields = ['title', 'content', 'priority', 'notebook', 'tags', 'group']

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # restrict the choices: only the user's own notebooks and tags
        if user:
            self.fields['notebook'].queryset = Notebook.objects.filter(user=user)
            self.fields['tags'].queryset     = Tag.objects.filter(user=user)

    def clean_title(self):
        title = self.cleaned_data['title']
        if len(title.strip()) < 3:
            raise forms.ValidationError("Заголовок занадто короткий (мінімум 3 символи).")
        return title.strip()
```

**PRG — Post/Redirect/Get:**

```text
POST /notes/new/  →  create note  →  302 redirect /notes/42/
                                          ↓
                                    GET /notes/42/  →  200 OK

Without PRG: F5 after POST → the form is resubmitted (duplicate record).
With PRG: F5 after GET → a safe page reload.
```

**CSRF:**

```python
# REQUIRED in the template:
<form method="post">
    {% csrf_token %}   ← generates a hidden input with the token
    {{ form|crispy }}
    <button type="submit">Зберегти</button>
</form>

# CsrfViewMiddleware rejects a POST without a valid token
```

**Crispy Forms:**

```python
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column

class NoteForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            'title',
            Row(Column('priority', css_class='col-md-4'),
                Column('notebook', css_class='col-md-8')),
            'content',
            'tags',
            Submit('submit', 'Зберегти', css_class='btn btn-primary'),
        )
```

---

## Where this is in Notes Chat App

| File | What it shows |
|------|-----------|
| `notes_app/forms.py` | `NoteForm`, `NotebookForm`, `TagForm`, `GroupCreateForm`, `TodoListForm` |
| `notes_app/views.py` | `form.is_valid()` → `services.*` → `redirect()` |
| `notes_app/tests/test_forms.py` | tests for valid data, invalid data, `clean_*` |
| `templates/notes_app/note_form.html` | `{% csrf_token %}`, `{{ form\|crispy }}` |

---

## How it connects to the rest of the book

```text
Part IV: Form.is_valid() → cleaned_data
  → Part VI: service.create_note(**cleaned_data)  (mutation)
  → Part VIII: test_forms.py (form unit tests)

CSRF (Part IV) → Part VII: security (Cross-Site Request Forgery)
```

**Zero to Hero:** Step 4 (crispy_notes) — the first `ModelForm` and `crispy`.

**Tasks with solutions:** [step 4](../tutorials/04_templates_and_forms/checkpoint.md#tasks) — someone else's notebook in a request, `clean_title()`, a duplicate tag.

---

## Review questions

- What is a trust boundary in the context of forms? Why can't you trust `request.POST` directly?
- What is the difference between `Form` and `ModelForm`?
- What is a CSRF attack? How does `{% csrf_token %}` protect against it?
- What is the PRG pattern and why is it needed?
- When should you use `clean_<field>()`, and when `clean()`?
- Why does `ModelForm.__init__` accept `user` — what does that give us?
- Why is `form.cleaned_data` available only after `is_valid()` → `True`?

---

**Next →** [Django Forms](django_forms_full.md) — the path from the raw strings of a POST request to `cleaned_data` ready to be saved. Then [Crispy Forms](crispy_forms_full.md), so the forms look tidy, and after them [Part V. Templates and Frontend](../05_frontend_and_templates/README.md): how the response is rendered into HTML.
