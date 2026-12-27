---
title: "CheckboxSelectMultiple у Django: теги кнопками, колір, next"
description: "Поле ManyToMany у формі Django: вибір тегів кнопками Bootstrap замість списку, input type=color з переглядом і безпечне повернення через next."
---

# CheckboxSelectMultiple у Django: теги кнопками, колір, next

**Коротко.** Щоб вибирати кілька тегів, дай полю `ManyToManyField` віджет `CheckboxSelectMultiple` і пройди його циклом `{% for option in form.tags %}`: кожен тег можна показати кнопкою. Колір вибирають через `input type="color"`, а після створення тегу повертають на форму за адресою з `next`, перевіреною на сервері.

Що вже є: три способи показати форму і правило, що кожне поле в шаблоні – це `BoundField`. Що додає ця сторінка: **поля, яким стандартного вигляду замало** – вибір тегів, колір і повернення до форми, з якої користувач прийшов.

---

## Проблема: теги списком на телефоні

Дмитро додає нотатку в маршрутці. Полів «Заголовок» і «Текст» йому вистачає, а от теги Django показує списком `<select multiple>`: щоб вибрати два, на комп'ютері треба тримати Ctrl, а на телефоні відкривати окреме вікно. Мама Олена взагалі не здогадалася, що там можна вибрати кілька.

Хочеться інакше: усі теги видно одразу, натиснув – вибрав, натиснув ще раз – зняв. Що для цього треба змінити: модель, форму чи лише вигляд?

<details><summary>Перевір себе</summary>

Лише вигляд. Дані лишаються ті самі: сервер отримає список `pk` вибраних тегів, хоч би як їх показали. Тому модель і сервіс не чіпаємо, міняємо віджет у формі та кілька рядків шаблону.
</details>

---

## Крок 1 – віджет CheckboxSelectMultiple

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

`queryset` обмежено тегами користувача. Це не лише про зручність: форма прийме тільки ті значення, які є в `queryset`. Якщо хтось надішле `pk` тегу, якого там немає, перевірка не пройде:

```python
>>> form = NoteForm({"title": "Молоко", "tags": ["1", "99"]}, user=dmytro)
>>> form.is_valid()
False
>>> form.errors["tags"]
['Зробить коректний вибір, 99 немає серед варіантів вибору.']
```

---

## Крок 2 – кожен тег окремо

`{{ form.tags }}` виведе всі прапорці одним блоком. Але поле можна пройти циклом, і тоді кожен варіант – окремий об'єкт `BoundWidget`:

| Вираз | Приклад | Що це |
|---|---|---|
| `option.data.value` | `2` | `pk` тегу, піде у `value` |
| `option.choice_label` | `сім'я` | текст, тобто `str(tag)` |
| `option.id_for_label` | `id_tags_1` | унікальний `id` прапорця, до нього прив'яжемо `<label>` |
| `option.data.selected` | `True` | тег уже прив'язаний до нотатки, яку редагують |
| `option.data.value.instance` | об'єкт `Tag` | сам тег, звідси можна взяти `color` |

`option.data.value` виглядає як число, але це `ModelChoiceIteratorValue`: обгортка, що пам'ятає об'єкт моделі. Тому колір тегу доступний у шаблоні без окремого запиту.

---

## Крок 3 – прапорець стає кнопкою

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
    <span class="text-muted">Тегів ще немає.
        <a href="{% url 'notes_app:tag_create' %}?next={{ request.path|urlencode }}">Створити тег</a>
    </span>
{% endfor %}
</div>
{% for error in form.tags.errors %}<div class="text-danger small">{{ error }}</div>{% endfor %}
```

Ось що отримає браузер для нотатки, у якої вже є тег «сім'я» (атрибут `style` пропущено):

```html
<input type="checkbox" class="btn-check" name="tags" value="1" id="id_tags_0">
<label class="btn btn-sm btn-outline-primary" for="id_tags_0">django</label>
<input type="checkbox" class="btn-check" name="tags" value="2" id="id_tags_1" checked>
<label class="btn btn-sm btn-outline-primary" for="id_tags_1">сім&#x27;я</label>
```

**Чому натискання на напис працює.** `<label>` з атрибутом `for` перемикає прапорець із таким самим `id`. Це звичайна поведінка HTML, JavaScript не потрібен. Клас `btn-check` ховає сам прапорець, а Bootstrap фарбує сусідній `<label>`, коли прапорець вибрано.

**Чому в усіх прапорців однакове `name`.** Браузер надішле лише вибрані, під одним іменем: `tags=1&tags=2`. Django збере їх у список, а `form.cleaned_data["tags"]` дасть `QuerySet` тегів.

!!! warning "Не ховай прапорець через display: none"
    Тоді до нього не можна дістатися клавішею Tab, і вибрати тег без миші неможливо. `btn-check` ховає прапорець лише візуально.

🤔 **Як думаєш:** що станеться з тегами, якщо користувач зняв усі й натиснув «Зберегти»?

<details><summary>Перевір себе</summary>

Браузер не надішле `tags` узагалі, і `cleaned_data["tags"]` буде порожнім набором. Сервіс `update_note` має відрізняти «порожній список» (прибрати всі теги) від `None` (не змінювати): саме тому там стоїть `if tag_ids is not None`. Деталі – у [services і selectors](../03_crud_and_architecture/services_and_selectors.md).
</details>

---

## Крок 4 – колір тегу з переглядом

У тегу є поле `color`, рядок на зразок `#4dabf7`. Вписувати його руками ніхто не буде. У браузері вже є вибір кольору, досить змінити тип поля:

```python
class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ["name", "color"]
        widgets = {
            "color": forms.TextInput(attrs={"type": "color", "class": "form-control form-control-color"}),
        }
```

Тепер покажемо, який вигляд матиме тег, ще до збереження:

```html
{# templates/notes_app/tag_form.html #}
<span class="badge" id="tagPreview">назва</span>

{% block extra_js %}
<script>
(function () {
    const color = document.getElementById("{{ form.color.id_for_label }}");
    const name = document.getElementById("{{ form.name.id_for_label }}");
    const preview = document.getElementById("tagPreview");

    function update() {
        preview.style.backgroundColor = color.value;
        preview.textContent = name.value.trim() || "назва";
    }

    color.addEventListener("input", update);
    name.addEventListener("input", update);
    update();
})();
</script>
{% endblock %}
```

Два місця, які варто помітити:

- `{{ form.color.id_for_label }}` Django підставляє на сервері. Браузер отримує вже готове `getElementById("id_color")`, тому `id` не треба вписувати вручну.
- Назву вставляємо через `textContent`, а не `innerHTML`. Інакше тег із назвою `<img onerror=...>` виконав би код на сторінці. Те саме правило знадобиться в [чаті](../07_async_django/7b_websocket_client.md).

Подія `input` спрацьовує під час кожної зміни, а `change` – лише коли вибір завершено. Для живого перегляду потрібна перша.

!!! warning "Не лишай теги шаблону в HTML-коментарях"
    `<!-- {{ form.title }} -->` не вимикає код: Django все одно виконає вираз, і поле опиниться в коментарі сторінки. А `<!-- {% empty %} -->` поза циклом дасть `TemplateSyntaxError`. Для пояснень у шаблоні є `{# … #}` і `{% comment %}`.

---

## Крок 5 – повернутися туди, звідки прийшов

Тарас пише нотатку, а потрібного тегу немає. Він натискає «Створити тег», зберігає його, і куди потрапить? Було б добре повернутися до форми нотатки. Для цього посилання передає адресу поточної сторінки в параметрі `next`:

```html
<a href="{% url 'notes_app:tag_create' %}?next={{ request.path|urlencode }}">Створити тег</a>
```

Форма тегу зберігає цю адресу в прихованому полі, щоб вона не загубилася під час POST:

```html
<form method="post">
    {% csrf_token %}
    <input type="hidden" name="next" value="{{ next }}">
    ...
</form>
```

Перша спроба у view напрошується сама:

```python
return redirect(request.POST["next"])   # небезпечно
```

🤔 **Як думаєш:** що тут може піти не так, якщо адресу з `next` бачить і змінює користувач?

<details><summary>Перевір себе</summary>

Хтось надішле посилання на твій сайт із `?next=https://evil.example/login`. Людина бачить знайомий домен, створює тег і опиняється на чужій сторінці, схожій на твій вхід. Така вразливість зветься open redirect.
</details>

Django має готову перевірку, і `notes_chat_app` нею користується:

```python
# notes_app/views.py
from django.utils.http import url_has_allowed_host_and_scheme

next_url = request.GET.get("next") or request.POST.get("next")
if not next_url or not url_has_allowed_host_and_scheme(
    next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
):
    next_url = "notes_app:note_create"
```

Що вона відповідає для різних адрес:

| `next` | Результат |
|---|---|
| `/notes/new/` | `True` |
| `https://evil.example/login` | `False` |
| `//evil.example` | `False` |
| `javascript:alert(1)` | `False` |

Третій рядок найпідступніший: адреса починається з `/`, тож проста перевірка `next.startswith("/")` її пропустила б, а браузер перейшов би на інший сайт.

---

## Чого ще бракує

Після повернення форма нотатки порожня: перехід на іншу сторінку стирає все, що Тарас уже написав. Параметр `next` повертає людину на сторінку, але не повертає її текст. Найпростіша порада – відкривати «Створити тег» у новій вкладці (`target="_blank"`). Краще рішення – створювати тег у вікні поверх форми, не залишаючи сторінку: як зробити таке вікно, показано в [компонентах](components.md).

А ще ми пишемо HTML руками для кожного поля. Для тегів воно того варте, а для решти полів це зайва робота, яку зніме crispy-forms.

---

## 🧭 Перевір розуміння

<details><summary>Чому для вибору тегів не довелося змінювати модель і сервіс?</summary>

Віджет відповідає лише за те, як поле виглядає і як читається з POST. Сервер, як і раніше, отримує список `pk`, а `cleaned_data["tags"]` – той самий `QuerySet`.
</details>

<details><summary>Чому `queryset` у формі – це ще й захист?</summary>

Форма приймає лише значення з `queryset`. Чужий `pk`, надісланий вручну, дасть помилку «немає серед варіантів вибору», і нотатка не збережеться.
</details>

<details><summary>Чому перевірка `next.startswith("/")` не захищає?</summary>

`//evil.example` теж починається з `/`, але для браузера це повна адреса іншого сайту. `url_has_allowed_host_and_scheme` розбирає адресу так, як це робить браузер.
</details>

---

## Офіційна документація

- [Django: CheckboxSelectMultiple](https://docs.djangoproject.com/en/5.2/ref/forms/widgets/#checkboxselectmultiple) – віджет і цикл по варіантах у шаблоні
- [Django: ModelMultipleChoiceField](https://docs.djangoproject.com/en/5.2/ref/forms/fields/#modelmultiplechoicefield) – `queryset` і `ModelChoiceIteratorValue`
- [Bootstrap: Checks and radios](https://getbootstrap.com/docs/5.3/forms/checks-radios/) – клас `btn-check`
- [MDN: input type="color"](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/color) – вибір кольору в браузері

---

**Далі →** [Crispy Forms](crispy_forms.md) – як не писати вручну HTML для решти полів: `FormHelper` і `Layout`.
