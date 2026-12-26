---
title: "Claude Design for Django: prompts for pages, forms, templates"
description: "Claude Design draws an interface from a description in words. Ready prompts for pages and forms, moving the design into Django templates and a checklist."
---

# Claude Design for Django: prompts for pages, forms, templates

**In short.** Claude Design draws an interface from a description in words. To turn the result into a Django template easily, add requirements to the prompt: Bootstrap 5, form field names, error states and a shared `base.html`. Ready prompts and a checklist are here.

> The previous chapter, ["From mockup to template"](ui_design_tools_full.md), showed the map of tools. Here we look at one tool in detail: **Claude Design**, where you describe an interface in words and Claude draws it on a canvas next to the conversation.
> The point of this chapter is not "how to get a pretty picture" but **how to get a design that easily becomes a Django template**: with the right form fields, error states, `{% for %}` instead of three copies of a card, and `{% url %}` instead of `href="page.html"`.
> To that end the chapter contains a **prompt library**: prompts for page design, for forms, for moving the design into Django Templates and for checking the result.

**Practice project:** Notes Chat App — `NoteForm` in `notes_app/forms.py`, templates `templates/base.html`, `templates/layouts/dashboard.html`, `notes_app/templates/notes_app/note_form.html`, routes in `notes_app/urls.py` (namespace `notes_app`).

**Chapter route:**

| § | Question | What you will understand |
|---|---------|--------------|
| [0](#what) | What is Claude Design and where is it? | where to open it, which plans, which limitations |
| [1](#workflow) | How does the work go? | start → design system → description → edits → export |
| [2](#contract) | How to make a design "Django-friendly"? | the "Django contract" — text that goes into every prompt |
| [3](#prompts-design) | Prompts for pages | list, detail, layout, empty state |
| [4](#prompts-forms) | Prompts for forms | fields from the model, errors, help text, CSRF |
| [5](#export) | How to take the design out? | HTML, .zip, Handoff to Claude Code |
| [6](#prompts-django) | Prompts for moving into Django | cut into templates, form, static, url, messages |
| [7](#forms-code) | What does the result look like for a form? | three ways to render a form after the design |
| [8](#review) | How to check the result? | a checklist for security, data and accessibility |
| [9](#mistakes) | Common mistakes | what not to do |
| [10](#practice) | Practice | the full cycle on one page |

---

## 0. What Claude Design is { #what }

**Claude Design** is Claude's mode for designs, interactive prototypes, one-page documents and other visual work. You write in the conversation what you need, and Claude builds the design on a **canvas** next to the chat. Technically it is one of the templates from which a Claude **artifact** is created.

### Where to open it

| Where | How |
|---|---|
| A conversation on claude.ai or in the desktop app | ask for a design in a message or choose **Output → Design** in the message box |
| The **Artifacts** tab | choose the **Design** template (in the new interface the tab may be called **Library** → the **New** button) |
| Claude Code | ask for a design in a session or run the `/design` command |
| iOS / Android mobile apps | you can view and edit, but access (Share) is changed on the web or in the desktop app |

!!! warning "The standalone claude.ai/design site is closing"
    The old standalone Claude Design site works until **December 14, 2026**. Projects from there can be moved into Claude (the "…" menu → **Move to Claude**); chats and comments from the standalone site are not moved. Make new designs in Claude itself — through a conversation or the Artifacts tab.

### Who has access

| Plan | Claude Design | Design systems (beta) |
|---|---|---|
| Free | yes | no (you can only upload your existing ones) |
| Pro, Max, Ultra, Team | yes, on by default | yes, on by default |
| Enterprise | yes (the organization owner turns it on) | off until the owner turns on **Design systems** |

Claude Design uses **the same usage limits** as regular conversations and Claude Code: there is no separate quota. Long iterations on a design use up the limit faster, so write a complete prompt right away (see [§ 2](#contract)).

### Known limitations (as of December 2026)

- **no version history** — before a big change, ask: "Save what we have and try a completely different approach";
- **inline comments** sometimes disappear before Claude reads them — then paste the same text into the chat;
- simultaneous editing by several people is still unstable;
- adding text, shapes and notes on the canvas requires a mouse or touchpad;
- **Figma is not among the export formats**: Figma files can only be given as a source for a design system.

---

## 1. How the work goes { #workflow }

```mermaid
flowchart TD
    S["Start<br>conversation · Artifacts → Design · /design"]:::step --> DS["Design system<br>optional"]:::step
    DS --> C["Context<br>screenshots, base.html, forms.py"]:::step
    C --> P["Prompt<br>+ Django contract"]:::warning
    P --> R{"Like it?"}:::decision
    R -- no --> E["Edits<br>chat · comment · canvas"]:::step
    E --> R
    R -- yes --> X["Export<br>HTML · .zip · Handoff"]:::success
    X --> D["Django Templates<br>in your repository"]:::success

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

### 1.1 Design system (if you have a paid plan)

A design system is a saved set of colors, fonts, components and layout rules that Claude applies to every new design. You can ask Claude to build it from **connected apps, uploaded files, Figma files, presentations, logos and fonts**, or from a GitHub repository or local code.

For a Django project the most useful source is **your own templates**: upload `templates/base.html`, `templates/layouts/dashboard.html`, one or two page templates and your CSS file. Then new screens will come out in the same style as the existing application. Test the system on a trial project and turn on the **Published** toggle so it becomes the team default. Management: **Settings → Capabilities → Design systems → Manage**.

!!! note "`/design-sync` — for React projects"
    In Claude Code the `/design-sync` command reads tokens and components directly when the design system is built on React components. For Django templates it is simpler to upload `base.html` and CSS as files.

The Free plan has no design systems — then the style is set by the **Django contract** from [§ 2](#contract): "Bootstrap 5.3, default theme, Bootstrap Icons".

### 1.2 Three ways to edit a design

| Way | When | Example |
|---|---|---|
| **Chat** | structural changes, variants | "Give me 3 layout variants for the list page: card grid, table, list with previews" |
| **Inline comment** (click an element on the canvas) | changing one component | on a card: "add a priority badge to the top right corner" |
| **Direct editing on the canvas** | quick visual tweaks | drag, resize, align |

The rule: **chat for structure, comment for a component, canvas for pixels**.

---

## 2. The "Django contract": text for every prompt { #contract }

### The problem

If you write "make a nice notes page", Claude chooses the look and the technologies itself: you may get 300 lines of custom CSS, Tailwind, React components, invented fields ("Author", "Likes"), a form without `method`. Such a result looks good on the canvas but is hard to move into Django.

### The solution

Before every design prompt, paste a **contract** — a short description of the constraints that make the result Django-friendly. Copy it into your notes once:

```text
DJANGO CONTRACT (follow it on every screen):
- Technologies: plain HTML5 + Bootstrap 5.3.3 from the jsDelivr CDN + Bootstrap Icons 1.11.
  No React, Vue, Tailwind, jQuery and no build step. Custom CSS — a minimum, in one <style>.
- Classes: Bootstrap classes only (container/row/col, card, btn, form-control, form-select,
  is-invalid, invalid-feedback, form-text, alert, table, badge, nav). Do not invent classes.
- Data: use only the fields from the model below. Do not add fields the model does not have.
- Repeats: mark a block that repeats for every object with the comments
  <!-- django:for note in notes --> ... <!-- django:endfor -->.
  Mark the empty state with <!-- django:empty -->.
- Links: instead of addresses write href="#" and a comment with the route name,
  for example <!-- url: notes_app:note_detail pk=note.pk -->.
- Forms: method="post", a <!-- csrf_token --> comment near the start of the form,
  every field has <label for="id_<field_name>"> and id="id_<field_name>" (as Django generates them).
- Form states: show two variants side by side — an empty form and a form with errors
  (is-invalid + invalid-feedback under the field + alert for general errors).
- Messages: an area for flash messages above the page content (alert-success / alert-danger, with a close button).
- Responsiveness: must work at 390px and 1400px; one column on a phone.
- Accessibility: every field has a label, icon buttons have aria-label, text contrast is sufficient.
- Interface language: Ukrainian.
```

And the **data model** — the real fields from your `models.py` / `forms.py`. For Notes Chat App:

```text
MODEL Note (fields of the NoteForm form, in this order):
- title: string up to 200 characters, required — label «Заголовок»
- content: long text, optional — «Зміст»
- priority: a choice of 4 values: «🟢 Низький», «🟡 Середній», «🟠 Високий», «🔴 Терміново» — «Пріоритет»
- notebook: notebook choice, optional — «Записник», help: «Залиш порожнім — нотатка буде без записника.»
- tags: several tags — «Теги», help: «Можна обрати кілька тегів.»
- group: group choice, optional — «Група (спільний доступ)»
- is_pinned: checkbox — «Закріпити нотатку», help: «Закріплені нотатки відображаються першими.»
Display-only fields (not in the form): created_at, updated_at, is_archived, author (user).
Routes: notes_app:note_list, notes_app:note_create, notes_app:note_detail pk,
notes_app:note_edit pk, notes_app:note_delete pk.
```

!!! tip "Why id=\"id_title\""
    For the `title` field Django generates the attribute `id="id_title"`, and `{{ field.id_for_label }}` returns exactly this string. If the design uses such `id`s from the start, `<label for>` and field-specific styles will keep working after you replace the markup with `{{ form.title }}`.

---

## 3. Prompts for pages { #prompts-design }

Every prompt below starts with the line "[DJANGO CONTRACT + MODEL]" — put the text from [§ 2](#contract) in its place.

### 3.1 Application skeleton: base + dashboard

```text
[DJANGO CONTRACT + MODEL]

Create the skeleton of a "Notes" web application for two levels of Django templates:
1) base.html: <head> with Bootstrap, navbar (logo, search, user menu: «Профіль», «Вийти»),
   flash message area, main content, footer.
2) a dashboard layout inside base: a sidebar on the left (Нотатки, Записники, Теги, Групи,
   Чат), a topbar with the page title on top, content on the right.
Mark the places for template blocks with comments:
<!-- block title -->, <!-- block topbar_title -->, <!-- block content -->, <!-- block extra_js -->.
The active sidebar item is highlighted; on a phone the sidebar hides in an offcanvas.
Show the page with empty content so that only the skeleton is visible.
```

### 3.2 Object list

```text
[DJANGO CONTRACT + MODEL]

The «Мої нотатки» screen inside the dashboard layout.
- A heading and a «Нова нотатка» button (<!-- url: notes_app:note_create -->).
- Filters on top: search by title, notebook choice, priority choice — a regular GET form.
- A card grid: 1 column on a phone, 2 on a tablet, 3 on a monitor.
  Card: title, the first 80 characters of content, priority badge, notebook name, tag badges,
  updated_at date, a 📌 icon if is_pinned; buttons «Відкрити», «Редагувати», «Видалити».
- Wrap the card in the markers <!-- django:for note in notes --> … <!-- django:endfor -->.
- Show 6 cards with realistic Ukrainian data, and separately below — the empty state
  under the <!-- django:empty --> marker with a «Створити першу нотатку» button.
- Bootstrap pagination under the grid.
```

### 3.3 Single object page and delete confirmation

```text
[DJANGO CONTRACT + MODEL]

Two screens:
1) «Нотатка»: title, badges (priority, notebook, tags, group), the full content
   with line breaks, created and updated dates, «Редагувати» and «Видалити» buttons.
2) «Видалити нотатку?»: a warning card with the note's title and two buttons.
   Deletion is a POST form only (method="post" + <!-- csrf_token -->), the «Скасувати» button is a link.
```

### 3.4 Components that will become `{% include %}`

```text
[DJANGO CONTRACT + MODEL]

On a separate canvas, make a library of reusable components, each in a frame captioned
with the template file name:
- components/note_card.html — a note card (as in the list);
- components/empty_state.html — icon, text, button (text and button are parameters);
- components/pagination.html — pagination with «Попередня / Наступна»;
- components/confirm_modal.html — a confirmation modal with a POST form.
Above each component, list in a comment the variables it expects
(for example <!-- params: note -->).
```

### 3.5 Variants and responsiveness check

```text
Give me 3 layout variants for the «Мої нотатки» screen: card grid, compact table,
list with previews. Follow the same contract. Under each variant
write in one sentence when it is the better choice.
```

```text
Show the current screen at 390px and 1400px width side by side. List what changes
between them and name the Bootstrap classes responsible for it.
```

---

## 4. Prompts for forms { #prompts-forms }

A form is where a design most often "breaks" Django: extra fields, no room for errors, invented field types. That is why forms get their own prompts.

### 4.1 Create / edit form

```text
[DJANGO CONTRACT + MODEL]

The «Нова нотатка» / «Редагування нотатки» screen inside the dashboard layout:
a centered card (col-lg-8 col-xl-6), the card heading changes (<!-- var: title -->).
Fields — exactly the NoteForm fields in the same order, with the same labels and help texts:
- title → <input type="text">, content → <textarea rows="8">,
- priority, notebook, group → <select class="form-select">,
- tags → <select multiple>, is_pinned → form-check with a checkbox.
Mark required fields with an asterisk.
Buttons: «Зберегти» (submit) and «Скасувати» (link <!-- url: notes_app:note_list -->).
Draw three states side by side:
1) an empty form;
2) the form after a failed submit: title is empty (is-invalid + «Це поле обов'язкове.»),
   a general error on top in alert-danger;
3) the list page after a successful save with alert-success «Нотатку створено».
```

### 4.2 Login and sign-up

```text
[DJANGO CONTRACT]

Two screens without the sidebar (base only): «Вхід» and «Реєстрація».
Login: the fields username («Ім'я користувача») and password («Пароль») — as in Django AuthenticationForm,
links «Забули пароль?» and «Зареєструватися».
Sign-up: username, password1 («Пароль»), password2 («Підтвердження пароля») — as in UserCreationForm,
under password1 — a help text with the list of password requirements.
For each screen show an error state: for login — a general error in an alert
(«Неправильне ім'я користувача або пароль»), for sign-up — an error under password2.
```

### 4.3 Filters and search (GET form)

```text
[DJANGO CONTRACT + MODEL]

A filter panel above the notes list: search q, notebook, priority, «лише закріплені».
This is a GET form (method="get", no csrf), buttons «Застосувати» and «Скинути».
The selected filter values must be visible (selected / checked) — show the state
where the notebook «Робота» and the priority «🟠 Високий» are selected.
```

!!! warning "What not to ask for in a form design"
    Do not ask for "JavaScript validation" or "submitting without a page reload" as the main mechanism. Data is validated by the Django form on the server (`is_valid()`), and the design only **shows** its result: `is-invalid` and the error text.

---

## 5. How to take the design out { #export }

The **Export** button is in the top right corner of the project. Three options matter for Django:

| Option | What you get | When to use it |
|---|---|---|
| **Export as standalone HTML** | a single HTML page that opens in a browser | show it to a client; take the markup of one page |
| **Download as .zip** | an archive with the project files | several screens, your own images and styles |
| **Handoff to Claude Code** → **Send to local coding agent** or **Send to Claude Code Web** | Claude Code continues from the design, not from scratch or from a screenshot | move the design straight into your Django repository |

The other export options (PDF, PPTX, Google Slides, send to Canva, Vercel, v0 and so on) are not needed for Django templates.

```mermaid
flowchart TD
    Q1{"How many screens<br>are you moving?"}:::decision
    Q1 -- "one" --> H["Standalone HTML<br>+ § 6 prompts in chat"]:::step
    Q1 -- "several" --> Q2{"Have Claude Code<br>and a repository?"}:::decision
    Q2 -- yes --> CC["Handoff to Claude Code<br>Send to local coding agent"]:::success
    Q2 -- no --> Z[".zip<br>+ manual transfer by checklist"]:::step

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

!!! note "Handoff and plans"
    Claude Code is not available on every plan. If you don't have it, take the standalone HTML or the .zip and move it yourself — the prompts from [§ 6](#prompts-django) work just as well in a regular chat with Claude if you attach the HTML and your files (`forms.py`, `urls.py`, existing templates) to the message.

---

## 6. Prompts for moving into Django { #prompts-django }

These prompts are for Claude Code after a Handoff (it sees your repository) or for a chat where you attached the design HTML and the needed project files. Give **one prompt at a time** and check the result after each.

### 6.1 Reconnaissance: read the project first

```text
Before changing any files, read and briefly describe:
- settings.py: TEMPLATES (DIRS, context_processors), INSTALLED_APPS (crispy_forms? django_bootstrap5?), STATIC_URL, MESSAGE_TAGS;
- templates/base.html and templates/layouts/dashboard.html: which {% block %} already exist;
- notes_app/urls.py: app_name and route names;
- notes_app/forms.py: NoteForm fields, labels, help_texts, whether there is a FormHelper;
- notes_app/views.py: which context variables each view passes (notes, form, note, title…).
Do not change anything. Build a table "design screen → view → template → context variables".
```

### 6.2 Cut the design into templates

```text
Move the design into Django Templates without changing models, views and urls:
- shared parts (head, navbar, flash messages, footer) → an updated templates/base.html,
  keep the existing blocks: title, extra_css, body, content, extra_js;
- sidebar and topbar → templates/layouts/dashboard.html (blocks body, topbar_title, content);
- every component from the design library → templates/components/<name>.html,
  parameters via {% include "components/…" with … %};
- every screen → notes_app/templates/notes_app/<page>.html with {% extends "layouts/dashboard.html" %}
  and only {% block content %} / {% block topbar_title %}.
Replace the markers from the design like this:
<!-- django:for … --> → {% for … %}, <!-- django:empty --> → {% empty %},
<!-- url: name pk=… --> → {% url 'name' … %}, <!-- csrf_token --> → {% csrf_token %},
<!-- block x --> → {% block x %}{% endblock %}.
Replace the sample data from the design with the context variables from the reconnaissance table.
Show the diff of every file.
```

### 6.3 Static files

```text
Move the custom CSS and images from the design:
- CSS from <style> → static/css/app.css, include it in base.html via {% load static %} and
  <link rel="stylesheet" href="{% static 'css/app.css' %}"> in block extra_css or right after Bootstrap;
- images and icons → static/img/, every src via {% static %};
- keep Bootstrap and Bootstrap Icons from the CDN at the same version already in base.html — do not add a second copy.
List the styles that duplicate Bootstrap classes and replace them with classes.
```

### 6.4 Form: design → Django form

```text
Move the note form design into Django. The fields, labels and help_texts are already in NoteForm — do not duplicate them in HTML.
The approach we use in the project: [crispy | loop over fields | django-bootstrap5].
- crispy: describe the design structure in NoteForm.helper.layout (Row, Column, Field, Submit),
  the template is {% crispy form %};
- loop over fields: {% for field in form %} with label, {{ field }}, field.errors (invalid-feedback d-block),
  field.help_text (form-text); add the form-control / form-select / form-check-input classes
  via widgets in Meta or in the form's __init__;
- general errors: {{ form.non_field_errors }} in alert-danger above the fields.
Mandatory: method="post", {% csrf_token %}, do not add novalidate unless needed.
Do not change anything in validation (clean_*, is_valid) or in views.
```

### 6.5 Flash messages

```text
Replace the static alerts from the design with Django messages:
{% if messages %}{% for message in messages %} … class="alert alert-{{ message.tags }} alert-dismissible" … {% endfor %}{% endif %}.
Check MESSAGE_TAGS in settings.py: the error level must produce the danger class.
```

### 6.6 Check after the move

```text
Check the result and report what was actually run:
- python manage.py check;
- template and view tests (notes_app.tests.test_views, notes_app.tests.test_forms);
- open every page: list (with notes and empty), create (empty form and with an error),
  detail, delete — without TemplateSyntaxError and NoReverseMatch;
- find in the templates: hard-coded sample data, href="#", |safe on user data,
  POST forms without {% csrf_token %}, fields without a label.
For every finding — file and line.
```

---

## 7. The form after the design: three ways in code { #forms-code }

The design showed **how** the form should look. How to render it in Django is a project decision. Here is the same form in three ways.

```mermaid
flowchart TD
    subgraph T1["Design"]
        direction LR
        D1["input#id_title<br>+ is-invalid"]:::step --> D2["invalid-feedback<br>'Це поле обов'язкове.'"]:::warning
    end
    subgraph T2["Django handles the POST"]
        direction LR
        V1["NoteForm(request.POST)"]:::step --> V2{"is_valid()"}:::decision --> V3["form.errors<br>title: required"]:::error
    end
    subgraph T3["The template shows the result"]
        direction LR
        R1["field.errors<br>not empty"]:::warning --> R2["is-invalid class<br>+ error text"]:::success
    end
    T1 --> T2 --> T3

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

### 7.1 Loop over fields (full control over the markup)

```django
<form method="post">
  {% csrf_token %}

  {% if form.non_field_errors %}
    <div class="alert alert-danger">{{ form.non_field_errors }}</div>
  {% endif %}

  {% for field in form %}
    <div class="mb-3">
      <label class="form-label" for="{{ field.id_for_label }}">
        {{ field.label }}{% if field.field.required %} *{% endif %}
      </label>
      {{ field }}
      {% for error in field.errors %}
        <div class="invalid-feedback d-block">{{ error }}</div>
      {% endfor %}
      {% if field.help_text %}
        <div class="form-text">{{ field.help_text }}</div>
      {% endif %}
    </div>
  {% endfor %}

  <button type="submit" class="btn btn-primary">Зберегти</button>
  <a href="{% url 'notes_app:note_list' %}" class="btn btn-outline-secondary">Скасувати</a>
</form>
```

The Bootstrap classes for the `<input>` elements themselves are added in the form, not in the template:

```python
class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['title', 'content', 'priority', 'notebook', 'tags', 'group', 'is_pinned']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 8}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'notebook': forms.Select(attrs={'class': 'form-select'}),
            'tags': forms.SelectMultiple(attrs={'class': 'form-select'}),
            'group': forms.Select(attrs={'class': 'form-select'}),
            'is_pinned': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
```

The red `is-invalid` border on the field itself can be added in the form's `__init__` after validation, or you can use a ready renderer from `django-bootstrap5` (`{% bootstrap_form form %}`) or crispy — they do it on their own.

### 7.2 crispy-forms (how Notes Chat App does it)

In the project, `NoteForm` has a `FormHelper` and a `Layout`, and `note_form.html` contains only `{% crispy form %}` inside a card. In this case the design moves **into Python**: rows and columns from the mockup become `Row` / `Column` in `helper.layout`, buttons become `Submit`. Details — the [Crispy Forms](../04_forms_and_validation/crispy_forms_full.md) chapter.

### 7.3 `{{ form.as_div }}` (a quick prototype)

`{{ form.as_div }}` renders all fields with one template line. Bootstrap classes are then set only through `widgets`, and errors look like "Django defaults". It is good for quickly checking that the form works before you move the design over.

| Way | Where the markup is | Errors | When |
|---|---|---|---|
| Loop over fields | template | as in the design, by hand | a non-standard form design |
| crispy / django-bootstrap5 | Python / tag | automatic | standard Bootstrap forms |
| `as_div` | Django | default | prototype |

---

## 8. Review checklist { #review }

Generated code is a **draft**. Before committing, go through the list:

| What to check | How |
|---|---|
| Every `POST` form has `{% csrf_token %}` | search for `method="post"` in templates |
| No `safe` filter and no `{% autoescape off %}` on user data | search for `safe` in templates |
| No hard-coded sample data | search for examples from the design ("Купити молоко", dates) |
| No `href="#"` and no `.html` links | search for `href="#"`, `.html"` |
| Form fields come from `NoteForm`, not written by hand | the form template has no `<input name="title">` |
| Deletion is `POST` only | the delete button is inside `<form method="post">` |
| One Bootstrap version | one Bootstrap `<link>` in `base.html` |
| Every field has a `label`, icon buttons have `aria-label` | review the templates |
| Pages open without `NoReverseMatch` / `TemplateSyntaxError` | `python manage.py check` + open every page |
| Tests pass | the test command from the project README |

---

## 9. Common mistakes { #mistakes }

| Mistake | Consequence | The right way |
|---|---|---|
| A prompt without the data model | the design has invented fields the database doesn't have | always add the "MODEL" block with the real fields |
| A prompt without the contract | React, Tailwind, custom CSS — hard to move over | the Django contract from [§ 2](#contract) in every prompt |
| Moving "everything in one prompt" | a huge diff that can't be reviewed | reconnaissance → templates → static → form → messages → check |
| Validation only in JS from the design | data is not checked on the server | `is_valid()` in the form, the design only shows errors |
| Duplicating form fields in HTML | a field change in `forms.py` never reaches the template | render fields from `form` (loop, crispy) |
| A design only at 1400px | everything falls apart on a phone | prompt 3.5: check at 390px and 1400px |
| Long iterations in small messages | the shared usage limit runs out | one complete prompt, edits via comments on elements |

---

## 10. Practice { #practice }

**The full cycle on one page (1–2 hours):**

1. Open Claude → **Output → Design** (or the Artifacts tab → the Design template).
2. Write the contract ([§ 2](#contract)) and the "MODEL" block from your `forms.py` and `urls.py`.
3. Prompt 4.1: the note form in three states. Ask for 2 variants, pick one.
4. Fix the details with inline comments (for example, "label above the field, not to the left").
5. Export → standalone HTML (or Handoff to Claude Code, if you have it).
6. Prompts 6.1 → 6.4 → 6.5 → 6.6 one at a time, checking the diff after each.
7. Go through the checklist from [§ 8](#review) and take screenshots: empty form, form with an error, the list after saving.

**Self-check:**

1. Why does the contract require `id="id_<field_name>"`?
2. Why is the `<!-- django:for … -->` marker better than asking to "draw 6 cards"?
3. Where should the Bootstrap classes for `<input>` live when rendering with a loop over fields?
4. Which export option should you choose to move five screens into a repository?

??? success "Answers"

    1. Django generates exactly these `id`s (`field.id_for_label`), so `<label for>` and the styles from the design keep working after replacing the markup with `{{ field }}`.
    2. The marker shows which part repeats — when moving it over it becomes one block inside `{% for %}`, not six copies.
    3. In the form's `widgets` (or `__init__`) — the template only outputs `{{ field }}`.
    4. Handoff to Claude Code → Send to local coding agent (or .zip if you don't have Claude Code).

---

## Sources

- Anthropic Help Center: [Get started with Claude Design](https://support.claude.com/en/articles/14604416-get-started-with-claude-design), [Set up your design system in Claude Design](https://support.claude.com/en/articles/14604397-set-up-your-design-system-in-claude-design), [Move from standalone Claude Design to Claude](https://support.claude.com/en/articles/17440474), [What are artifacts and how do I use them?](https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them)
- Django: [Working with forms — rendering fields manually](https://docs.djangoproject.com/en/5.2/topics/forms/#rendering-fields-manually), [The messages framework](https://docs.djangoproject.com/en/5.2/ref/contrib/messages/), [CSRF protection](https://docs.djangoproject.com/en/5.2/ref/csrf/), [Managing static files](https://docs.djangoproject.com/en/5.2/howto/static-files/)
- [Bootstrap 5.3 — Forms: validation](https://getbootstrap.com/docs/5.3/forms/validation/), [django-crispy-forms](https://django-crispy-forms.readthedocs.io/), [django-bootstrap5](https://django-bootstrap5.readthedocs.io/)

---

**Next →** [Part VI. Application Architecture](../06_application_architecture/README.md) — the interface is ready and the application is growing: besides notes there are todos and a shopping list for his mother, and the views are swelling with queries and logic. Next, Dmytro splits the code into layers.
