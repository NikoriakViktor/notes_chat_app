---
title: "Django CheckboxSelectMultiple example: tags, color, next"
description: "A ManyToMany field in a Django form: choose tags with Bootstrap buttons, not a list, pick a color with a preview and return safely through next."
---

# Django CheckboxSelectMultiple example: tags, color, next

**In short.** To choose several tags, give the `ManyToManyField` the `CheckboxSelectMultiple` widget and loop over it with `{% for option in form.tags %}`: each tag can be shown as a button. A color is picked with `input type="color"`, and after a tag is created the user goes back to the form at the address in `next`, checked on the server.

What you already have: three ways to show a form and the rule that every field in a template is a `BoundField`. What this page adds: **fields for which the standard look is not enough** – choosing tags, a color, and going back to the form the user came from.

---

## The problem: tags as a list on a phone

Dmytro adds a note on a minibus. The “Title” and “Text” fields suit him, but Django shows the tags as a `<select multiple>` list: to choose two, you have to hold Ctrl on a computer or open a separate window on a phone. His mother Olena did not even guess that several could be chosen there.

We want something else: all the tags are visible at once, press to choose, press again to clear. What has to change for that: the model, the form or only the look?

<details><summary>Check yourself</summary>

Only the look. The data stays the same: the server receives a list of the `pk` values of the chosen tags however they were shown. So we do not touch the model or the service; we change the widget in the form and a few lines of the template.
</details>

---

## Step 1 – the CheckboxSelectMultiple widget

```python
# notes_app/forms.py
class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["title", "tags"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "tags": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tags"].queryset = Tag.objects.filter(user=user)
```

The `queryset` is limited to the user's tags. This is not only about convenience: the form accepts only the values that are in the `queryset`. If somebody sends the `pk` of a tag that is not there, the check fails:

```python
>>> form = NoteForm({"title": "Milk", "tags": ["1", "99"]}, user=dmytro)
>>> form.is_valid()
False
>>> form.errors["tags"]
['Select a valid choice. 99 is not one of the available choices.']
```

---

## Step 2 – each tag separately

`{{ form.tags }}` prints all the checkboxes as one block. But you can loop over the field, and then every option is a separate `BoundWidget` object:

| Expression | Example | What it is |
|---|---|---|
| `option.data.value` | `2` | the `pk` of the tag, goes into `value` |
| `option.choice_label` | `family` | the text, that is `str(tag)` |
| `option.id_for_label` | `id_tags_1` | the unique `id` of the checkbox; the `<label>` will point to it |
| `option.data.selected` | `True` | the tag is already attached to the note being edited |
| `option.data.value.instance` | a `Tag` object | the tag itself, from which you can take `color` |

`option.data.value` looks like a number, but it is a `ModelChoiceIteratorValue`: a wrapper that remembers the model object. That is why the color of the tag is available in the template without a separate query.

---

## Step 3 – a checkbox becomes a button

```html
{# templates/notes_app/note_form.html #}
<div class="d-flex flex-wrap gap-2">
{% for option in form.tags %}
    <input type="checkbox"
           class="btn-check"
           name="{{ form.tags.html_name }}"
           value="{{ option.data.value }}"
           id="{{ option.id_for_label }}"
           {% if option.data.selected %}checked{% endif %}>
    <label class="btn btn-sm btn-outline-primary"
           for="{{ option.id_for_label }}"
           style="--bs-btn-active-bg: {{ option.data.value.instance.color }};">
        {{ option.choice_label }}
    </label>
{% empty %}
    <span class="text-muted">No tags yet.
        <a href="{% url 'notes_app:tag_create' %}?next={{ request.path|urlencode }}">Create a tag</a>
    </span>
{% endfor %}
</div>
{% for error in form.tags.errors %}<div class="text-danger small">{{ error }}</div>{% endfor %}
```

This is what the browser receives for a note that already has the “family” tag (the `style` attribute is left out):

```html
<input type="checkbox" class="btn-check" name="tags" value="1" id="id_tags_0">
<label class="btn btn-sm btn-outline-primary" for="id_tags_0">django</label>
<input type="checkbox" class="btn-check" name="tags" value="2" id="id_tags_1" checked>
<label class="btn btn-sm btn-outline-primary" for="id_tags_1">family</label>
```

**Why pressing the text works.** A `<label>` with the `for` attribute toggles the checkbox that has the same `id`. This is ordinary HTML behaviour, no JavaScript is needed. The `btn-check` class hides the checkbox itself, and Bootstrap colors the neighbouring `<label>` when the checkbox is chosen.

**Why all the checkboxes have the same `name`.** The browser sends only the chosen ones, under one name: `tags=1&tags=2`. Django collects them into a list, and `form.cleaned_data["tags"]` gives a `QuerySet` of tags.

!!! warning "Do not hide the checkbox with display: none"
    Then the Tab key cannot reach it, and nobody can choose a tag without a mouse. `btn-check` hides the checkbox only visually.

🤔 **What do you think:** what happens to the tags if the user cleared all of them and pressed “Save”?

<details><summary>Check yourself</summary>

The browser does not send `tags` at all, and `cleaned_data["tags"]` is an empty set. The `update_note` service has to tell an “empty list” (remove all the tags) from `None` (do not change them): that is why it has `if tag_ids is not None`. Details are in [services and selectors](../03_crud_and_architecture/services_and_selectors.md).
</details>

---

## Step 4 – the color of a tag with a preview

A tag has a `color` field, a string such as `#4dabf7`. Nobody will type it by hand. The browser already has a color picker, so changing the type of the field is enough:

```python
class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ["name", "color"]
        widgets = {
            "color": forms.TextInput(attrs={"type": "color", "class": "form-control form-control-color"}),
        }
```

Now let us show what the tag will look like before it is saved:

```html
{# templates/notes_app/tag_form.html #}
<span class="badge" id="tagPreview">name</span>

{% block extra_js %}
<script>
(function () {
    const color = document.getElementById("{{ form.color.id_for_label }}");
    const name = document.getElementById("{{ form.name.id_for_label }}");
    const preview = document.getElementById("tagPreview");

    function update() {
        preview.style.backgroundColor = color.value;
        preview.textContent = name.value.trim() || "name";
    }

    color.addEventListener("input", update);
    name.addEventListener("input", update);
    update();
})();
</script>
{% endblock %}
```

Two places are worth noticing:

- Django fills in `{{ form.color.id_for_label }}` on the server. The browser receives a ready `getElementById("id_color")`, so you do not write the `id` by hand.
- We insert the name through `textContent`, not `innerHTML`. Otherwise a tag named `<img onerror=...>` would run code on the page. The same rule will be needed in the [chat](../07_async_django/7b_websocket_client.md).

The `input` event fires on every change, and `change` only when the choice is finished. A live preview needs the first one.

!!! warning "Do not leave template tags in HTML comments"
    `<!-- {{ form.title }} -->` does not switch the code off: Django still runs the expression, and the field ends up in a comment of the page. And `<!-- {% empty %} -->` outside a loop gives a `TemplateSyntaxError`. For explanations in a template there are `{# … #}` and `{% comment %}`.

---

## Step 5 – go back to where the user came from

Taras is writing a note, and the tag he needs does not exist. He presses “Create a tag” and saves it, and where does he end up? It would be good to return to the note form. For this the link passes the address of the current page in the `next` parameter:

```html
<a href="{% url 'notes_app:tag_create' %}?next={{ request.path|urlencode }}">Create a tag</a>
```

The tag form keeps this address in a hidden field, so that it is not lost during the POST:

```html
<form method="post">
    {% csrf_token %}
    <input type="hidden" name="next" value="{{ next }}">
    ...
</form>
```

The first attempt in the view suggests itself:

```python
return redirect(request.POST["next"])   # unsafe
```

🤔 **What do you think:** what can go wrong here if the user sees and changes the address in `next`?

<details><summary>Check yourself</summary>

Somebody sends a link to your site with `?next=https://evil.example/login`. The person sees a familiar domain, creates a tag and lands on a foreign page that looks like your login. This vulnerability is called an open redirect.
</details>

Django has a ready check, and `notes_chat_app` uses it:

```python
# notes_app/views.py
from django.utils.http import url_has_allowed_host_and_scheme

next_url = request.GET.get("next") or request.POST.get("next")
if not next_url or not url_has_allowed_host_and_scheme(
    next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
):
    next_url = "notes_app:note_create"
```

What it answers for different addresses:

| `next` | Result |
|---|---|
| `/notes/new/` | `True` |
| `https://evil.example/login` | `False` |
| `//evil.example` | `False` |
| `javascript:alert(1)` | `False` |

The third row is the trickiest: the address starts with `/`, so a simple `next.startswith("/")` check would let it through, and the browser would go to another site.

---

## What is still missing

After the return the note form is empty: moving to another page erases everything Taras has already written. The `next` parameter brings the person back to the page but does not bring back their text. The simplest advice is to open “Create a tag” in a new tab (`target="_blank"`). A better solution is to create the tag in a window on top of the form without leaving the page: how to make such a window is shown in [components](components.md).

We also write HTML by hand for every field. For the tags it is worth it, but for the other fields it is extra work that crispy-forms takes away.

---

## 🧭 Check your understanding

<details><summary>Why did choosing tags not require changes in the model and the service?</summary>

A widget is responsible only for how a field looks and how it is read from the POST. The server still receives a list of `pk` values, and `cleaned_data["tags"]` is the same `QuerySet`.
</details>

<details><summary>Why is the `queryset` in the form also a protection?</summary>

The form accepts only values from the `queryset`. Someone else's `pk` sent by hand gives the error “is not one of the available choices”, and the note is not saved.
</details>

<details><summary>Why does the `next.startswith("/")` check not protect?</summary>

`//evil.example` also starts with `/`, but for the browser it is the full address of another site. `url_has_allowed_host_and_scheme` parses the address the way a browser does.
</details>

---

## Official documentation

- [Django: CheckboxSelectMultiple](https://docs.djangoproject.com/en/5.2/ref/forms/widgets/#checkboxselectmultiple) – the widget and a loop over the options in a template
- [Django: ModelMultipleChoiceField](https://docs.djangoproject.com/en/5.2/ref/forms/fields/#modelmultiplechoicefield) – `queryset` and `ModelChoiceIteratorValue`
- [Bootstrap: Checks and radios](https://getbootstrap.com/docs/5.3/forms/checks-radios/) – the `btn-check` class
- [MDN: input type="color"](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/color) – the color picker in a browser

---

**Next →** [Crispy Forms](crispy_forms.md) – how not to write HTML by hand for the other fields: `FormHelper` and `Layout`.
