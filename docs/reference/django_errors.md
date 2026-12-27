---
title: "Помилки Django: що означають і як їх виправити"
description: "Вісімнадцять частих помилок Django з точним текстом: no such table, TemplateDoesNotExist, NoReverseMatch, CSRF 403, DisallowedHost. Причина й виправлення."
---

# Помилки Django: що означають і як їх виправити

**Коротко.** Читай помилку Django з останнього рядка: там назва винятку й причина. Потім знайди в traceback останній рядок зі **свого** файлу – саме там починається виправлення. Нижче вісімнадцять частих помилок із точним текстом, причиною і кодом, який їх прибирає.

Тексти помилок отримано на Django 5.2 у маленькому застосунку: модель `Note` з полями `title` і `owner`, застосунок `notes`. Знайди свою помилку в таблиці або пошуком по сторінці (Ctrl+F).

| Що бачиш | Де шукати причину |
|---|---|
| [`No module named 'django'`](#no-module) | віртуальне середовище |
| [`settings are not configured`](#not-configured) | запуск повз `manage.py` |
| [`doesn't declare an explicit app_label`](#app-label) | `INSTALLED_APPS` |
| [`That port is already in use`](#port) | попередній `runserver` |
| [`no such table`](#no-such-table) | міграції |
| [`non-nullable field without specifying a default`](#non-nullable) | нове поле моделі |
| [`NOT NULL constraint failed`](#not-null) | view, що створює об'єкт |
| [`matching query does not exist`](#does-not-exist) | `.get()` |
| [`TemplateDoesNotExist`](#template) | тека шаблонів |
| [`NoReverseMatch`](#no-reverse-match) | назва маршруту |
| [`didn't return an HttpResponse object`](#no-response) | `return` у view |
| [`MultiValueDictKeyError`](#key-error) | `request.POST["..."]` |
| [`CSRF verification failed`](#csrf) | форма або домен |
| [`expected a number but got ... AnonymousUser`](#anonymous) | вхід користувача |
| [`SynchronousOnlyOperation`](#sync-only) | ORM в async view |
| [`DisallowedHost`](#disallowed-host) | `ALLOWED_HOSTS` |
| [`Server Error (500)` без пояснень](#error-500) | `DEBUG = False` і логи |
| [404 на CSS](#static) | `collectstatic` |

---

## Запуск проєкту

### ModuleNotFoundError: No module named 'django' { #no-module }

```text
ModuleNotFoundError: No module named 'django'
```

Python, яким ти запустив команду, не бачить Django. Найчастіше віртуальне середовище не активоване, і працює системний Python.

```bash
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m django --version
```

Якщо третя команда показала номер версії, а помилка лишилася, проєкт запускає інший Python. Перевір, який інтерпретатор вибрано в редакторі.

### ImproperlyConfigured: settings are not configured { #not-configured }

```text
django.core.exceptions.ImproperlyConfigured: Requested setting INSTALLED_APPS, but settings are not configured. You must either define the environment variable DJANGO_SETTINGS_MODULE or call settings.configure() before accessing settings.
```

Ти імпортував модель у звичайному скрипті або в `python` без `manage.py`. Django не знає, які налаштування читати. Для спроб відкрий оболонку Django:

```bash
python manage.py shell
```

Для скрипту, який треба запускати часто, напиши [власну команду `manage.py`](../02_django_core/management_commands_full.md).

### RuntimeError: Model class doesn't declare an explicit app_label { #app-label }

```text
RuntimeError: Model class notes.models.Note doesn't declare an explicit app_label and isn't in an application in INSTALLED_APPS.
```

Застосунок створено, але проєкт про нього не знає. Додай його в `settings.py`:

```python
INSTALLED_APPS = [
    # ...
    "notes",
]
```

### Error: That port is already in use { #port }

Порт `8000` зайнятий: зазвичай це твій попередній `runserver` в іншому терміналі. Зупини його через Ctrl+C або візьми інший порт:

```bash
python manage.py runserver 8001
```

---

## База даних

### OperationalError: no such table { #no-such-table }

```text
django.db.utils.OperationalError: no such table: notes_note
```

Модель у коді є, а таблиці в базі немає. У PostgreSQL та сама ситуація звучить як `relation "notes_note" does not exist`.

```bash
python manage.py makemigrations notes
python manage.py migrate
python manage.py showmigrations notes
```

Перша команда описує зміни моделі у файлі, друга виконує їх у базі. Якщо `makemigrations` без назви застосунку каже «No changes detected», а таблиці немає, перевір, чи є застосунок в `INSTALLED_APPS` і чи є в ньому тека `migrations` з файлом `__init__.py`. Як це влаштовано: [міграції Django](../tutorials/03_crud_and_architecture/migrations.md).

Те саме попередження Django дає ще під час запуску сервера:

```text
You have 19 unapplied migration(s). Your project may not work properly until you apply the migrations for app(s): admin, auth, contenttypes, notes, sessions.
Run 'python manage.py migrate' to apply them.
```

### It is impossible to add a non-nullable field without specifying a default { #non-nullable }

```text
It is impossible to add a non-nullable field 'body' to note without specifying a default. This is because the database needs something to populate existing rows.
Please select a fix:
 1) Provide a one-off default now (will be set on all existing rows with a null value for this column)
 2) Quit and manually define a default value in models.py.
```

Ти додав поле, а в таблиці вже можуть бути рядки. Що записати в них у нову колонку? Django цього не вирішує за тебе. Для тексту вибери `2` і дай порожнє значення:

```python
body = models.TextField(blank=True, default="")
```

Для зв'язку з іншою моделлю порожнього рядка не буває, тому зазвичай пишуть `null=True`.

### IntegrityError: NOT NULL constraint failed { #not-null }

```text
django.db.utils.IntegrityError: NOT NULL constraint failed: notes_note.owner_id
```

База відмовилася зберегти рядок без обов'язкового значення. Останнє слово підказує поле: `owner_id`, тобто нотатка без власника. Його має поставити view, а не форма:

```python
@login_required
def note_create(request):
    form = NoteForm(request.POST or None)
    if form.is_valid():
        note = form.save(commit=False)
        note.owner = request.user
        note.save()
        return redirect("notes:detail", pk=note.pk)
    return render(request, "notes/form.html", {"form": form})
```

### DoesNotExist: matching query does not exist { #does-not-exist }

```text
notes.models.Note.DoesNotExist: Note matching query does not exist.
```

`.get()` чекає рівно один рядок, а знайшов нуль. На сайті це звичайна річ: нотатку видалили, а посилання лишилося. Користувач має побачити 404, а не помилку сервера:

```python
from django.shortcuts import get_object_or_404

note = get_object_or_404(Note, pk=pk, owner=request.user)
```

Умова `owner=request.user` заодно не дає відкрити чужу нотатку. Протилежна помилка, `MultipleObjectsReturned`, означає, що рядків кілька: тоді потрібен `.filter()`.

---

## Маршрути, views і шаблони

### TemplateDoesNotExist { #template }

```text
django.template.exceptions.TemplateDoesNotExist: notes/list.html
```

Django пройшов усі теки шаблонів і не знайшов файлу. Шлях має повторювати назву застосунку двічі:

```text
notes/
└── templates/
    └── notes/
        └── list.html      →  render(request, "notes/list.html")
```

Перевір по черзі:

1. Застосунок є в `INSTALLED_APPS`, а в `TEMPLATES` стоїть `"APP_DIRS": True`.
2. Тека зветься `templates`, з літерою `s`.
3. Спільні шаблони проєкту лежать у теці, вказаній у `DIRS`: `"DIRS": [BASE_DIR / "templates"]`.
4. Після створення нової теки `templates` сервер перезапущено.

На жовтій сторінці помилки є розділ «Template-loader postmortem» – точний список шляхів, де Django шукав.

### NoReverseMatch { #no-reverse-match }

Помилка має два варіанти, і виправляють їх по-різному.

```text
django.urls.exceptions.NoReverseMatch: Reverse for 'note_list' not found. 'note_list' is not a valid view function or pattern name.
```

**Назви немає.** Якщо в `urls.py` є `app_name = "notes"`, назву пишуть разом із ним:

```python
redirect("notes:note_list")
```

```html
<a href="{% url 'notes:note_list' %}">Нотатки</a>
```

```text
django.urls.exceptions.NoReverseMatch: Reverse for 'detail' with no arguments not found. 1 pattern(s) tried: ['notes/(?P<pk>[0-9]+)/\\Z']
```

**Назва є, але бракує аргументу.** Маршрут чекає `pk`:

```python
reverse("notes:detail", args=[note.pk])
```

```html
<a href="{% url 'notes:detail' note.pk %}">{{ note.title }}</a>
```

Якщо аргумент ти передав, а помилка та сама, значення порожнє: у шаблоні немає змінної `note` або об'єкт ще не збережено.

### The view didn't return an HttpResponse object. It returned None instead { #no-response }

```text
ValueError: The view notes.views.none didn't return an HttpResponse object. It returned None instead.
```

Один зі шляхів у view закінчився без `return`. Найчастіше `return render(...)` стоїть усередині `if request.method == "POST":` або забуто саме слово `return`. Перевір, що відповідь є для GET, для правильної форми й для форми з помилками.

### MultiValueDictKeyError { #key-error }

```text
django.utils.datastructures.MultiValueDictKeyError: 'title'
```

Код бере `request.POST["title"]`, а форма такого поля не надіслала. Перевір атрибут `name` в `<input name="title">`: без нього браузер поле не надсилає. Необов'язкове поле бери через `.get()`:

```python
title = request.POST.get("title", "")
```

А коли полів більше ніж одне-два, доручи це [формі Django](../tutorials/04_templates_and_forms/forms_evolution.md).

---

## Користувач і безпека

### Forbidden (403): CSRF verification failed { #csrf }

```text
Forbidden (403)
CSRF verification failed. Request aborted.
```

Точну причину видно в терміналі, де працює сервер:

```text
Forbidden (CSRF token missing.): /form/
```

У формі немає токена. Додай його одразу після `<form>`:

```html
<form method="post">
  {% csrf_token %}
  ...
</form>
```

Якщо локально все працює, а на сервері з HTTPS ні, у терміналі буде «Origin checking failed». Тоді додай свій домен разом зі схемою:

```python
CSRF_TRUSTED_ORIGINS = ["https://notes.example.com"]
```

Не вимикай перевірку через `@csrf_exempt`: вона захищає користувачів від чужих сайтів. Докладніше: [шлях запиту в Django](../02_django_core/request_lifecycle.md).

### Field 'id' expected a number but got AnonymousUser { #anonymous }

```text
TypeError: Field 'id' expected a number but got <SimpleLazyObject: <django.contrib.auth.models.AnonymousUser object at 0x7755ca919eb0>>.
```

View шукає нотатки користувача, а сторінку відкрив гість. Він не має `id`. Пускай сюди лише тих, хто увійшов:

```python
from django.contrib.auth.decorators import login_required

@login_required
def note_list(request):
    notes = Note.objects.filter(owner=request.user)
```

Гість отримає перехід на `/accounts/login/?next=/notes/`, а після входу повернеться назад.

### SynchronousOnlyOperation { #sync-only }

```text
django.core.exceptions.SynchronousOnlyOperation: You cannot call this from an async context - use a thread or sync_to_async.
```

У `async def` викликано звичайний запит ORM. Є три способи, від найпростішого:

```python
total = await Note.objects.acount()                       # методи з літерою a

titles = [note.title async for note in Note.objects.all()]  # цикл async for

total = await sync_to_async(Note.objects.count)()         # будь-яка звичайна функція
```

У WebSocket consumer для цього є `database_sync_to_async`. Докладніше: [async views у Django](../tutorials/07_async_django/7a_async_views.md).

---

## Після розгортання

### DisallowedHost: Invalid HTTP_HOST header { #disallowed-host }

```text
Invalid HTTP_HOST header: 'evil.example'. You may need to add 'evil.example' to ALLOWED_HOSTS.
```

Сайт відкрили за адресою, якої немає в списку дозволених. Якщо це твій домен, додай його без `https://` і без шляху:

```python
ALLOWED_HOSTS = ["notes.example.com"]
```

Якщо домен чужий, нічого не роби: Django правильно відмовив, боти часто так стукають. Не став `["*"]`: тоді підроблена адреса може потрапити, наприклад, у лист для зміни пароля.

З вимкненим `DEBUG` і порожнім списком сервер навіть не стартує:

```text
CommandError: You must set settings.ALLOWED_HOSTS if DEBUG is False.
```

### Server Error (500) з DEBUG = False { #error-500 }

Користувач бачить лише «Server Error (500)», і в терміналі теж порожньо. Так працює журнал Django за замовчуванням: у консоль він пише тільки з `DEBUG = True`, а без нього намагається надіслати лист адміністраторам. Направ журнал у консоль:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
```

Тепер кожна помилка 500 залишає в журналі повний traceback:

```text
Internal Server Error: /boom/
Traceback (most recent call last):
  ...
ZeroDivisionError: division by zero
```

Не вмикай `DEBUG = True` на сервері, щоб подивитися помилку: сторінка з traceback покаже всім твій код і частину налаштувань.

### Статика не завантажується: 404 на CSS { #static }

З `DEBUG = True` статику роздає `runserver`. З `DEBUG = False` він цього не робить, і сайт лишається без стилів. Файли треба зібрати в одну теку й віддавати через nginx або WhiteNoise.

```bash
python manage.py collectstatic
```

Якщо команда падає, бракує налаштування:

```text
ImproperlyConfigured: You're using the staticfiles app without having set the STATIC_ROOT setting to a filesystem path.
```

```python
STATIC_ROOT = BASE_DIR / "staticfiles"
```

---

## Помилки Notes Chat App { #notes-chat-app }

Ці помилки належать саме застосунку книги, який працює в Docker.

| Що бачиш | Причина | Що зробити |
|---|---|---|
| `DATABASE_URL не встановлено. Запускай через docker compose.` | Django запущено без бази: запасної SQLite в проєкті немає | `docker compose up` або своя змінна `DATABASE_URL` |
| `connection to server at "localhost" (127.0.0.1), port 5432 failed: Connection refused` | PostgreSQL не запущено | `docker compose up -d db` |
| Чат не підключається | сервер без ASGI, користувач не ввійшов або не є учасником групи | у DevTools відкрий Network → WS і подивись код відповіді на `/ws/groups/<pk>/chat/` |
| Контейнер `web` зі станом `unhealthy` | впали міграції або сервер | `docker compose logs web` |

Помилки nginx, ngrok і Redis зібрано на сторінці [перевірки перед запуском](../tutorials/09_deployment/production_checklist.md).

---

## Якщо твоєї помилки тут немає

1. Прочитай **останній** рядок traceback: назва винятку й пояснення.
2. Піднімися до останнього рядка з файлом твого проєкту, а не з `site-packages`.
3. Запитай себе, що змінилося з моменту, коли все працювало: `git diff`.
4. Шукай в інтернеті назву винятку без своїх назв: `NoReverseMatch with no arguments`, а не весь текст.

## Офіційна документація

- [Django exceptions](https://docs.djangoproject.com/en/5.2/ref/exceptions/) – усі винятки Django
- [Migrations](https://docs.djangoproject.com/en/5.2/topics/migrations/) – міграції
- [URL dispatcher](https://docs.djangoproject.com/en/5.2/topics/http/urls/) – простори назв і `reverse()`
- [CSRF protection](https://docs.djangoproject.com/en/5.2/ref/csrf/) – чому 403 і як налаштувати
- [Logging](https://docs.djangoproject.com/en/5.2/topics/logging/) – журнал за замовчуванням
- [How to manage static files](https://docs.djangoproject.com/en/5.2/howto/static-files/) – статика
