---
title: "Django errors: what they mean and how to fix them"
description: "Eighteen common Django errors with the exact message: no such table, TemplateDoesNotExist, NoReverseMatch, CSRF 403, DisallowedHost. Cause and fix."
---

# Django errors: what they mean and how to fix them

**In short.** Read a Django error from its last line: it holds the exception name and the reason. Then find the last line of the traceback that points to **your own** file, because that is where the fix starts. Below are eighteen common errors with the exact message, the cause and the code that removes them.

The messages come from Django 5.2 and a small application: a `Note` model with `title` and `owner` in an app called `notes`. Find your error in the table or search the page (Ctrl+F).

| What you see | Where the cause is |
|---|---|
| [`No module named 'django'`](#no-module) | the virtual environment |
| [`settings are not configured`](#not-configured) | running without `manage.py` |
| [`doesn't declare an explicit app_label`](#app-label) | `INSTALLED_APPS` |
| [`That port is already in use`](#port) | your previous `runserver` |
| [`no such table`](#no-such-table) | migrations |
| [`non-nullable field without specifying a default`](#non-nullable) | a new model field |
| [`NOT NULL constraint failed`](#not-null) | the view that creates the object |
| [`matching query does not exist`](#does-not-exist) | `.get()` |
| [`TemplateDoesNotExist`](#template) | the template folder |
| [`NoReverseMatch`](#no-reverse-match) | the route name |
| [`didn't return an HttpResponse object`](#no-response) | `return` in the view |
| [`MultiValueDictKeyError`](#key-error) | `request.POST["..."]` |
| [`CSRF verification failed`](#csrf) | the form or the domain |
| [`expected a number but got ... AnonymousUser`](#anonymous) | the user is not logged in |
| [`SynchronousOnlyOperation`](#sync-only) | the ORM in an async view |
| [`DisallowedHost`](#disallowed-host) | `ALLOWED_HOSTS` |
| [`Server Error (500)` with no details](#error-500) | `DEBUG = False` and the logs |
| [404 for CSS](#static) | `collectstatic` |

---

## Starting the project

### ModuleNotFoundError: No module named 'django' { #no-module }

```text
ModuleNotFoundError: No module named 'django'
```

The Python that runs your command cannot see Django. Most often the virtual environment is not activated and the system Python is used instead.

```bash
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m django --version
```

If the third command prints a version number and the error is still there, the project is run by a different Python. Check which interpreter your editor uses.

### ImproperlyConfigured: settings are not configured { #not-configured }

```text
django.core.exceptions.ImproperlyConfigured: Requested setting INSTALLED_APPS, but settings are not configured. You must either define the environment variable DJANGO_SETTINGS_MODULE or call settings.configure() before accessing settings.
```

You imported a model in a plain script or in `python` without `manage.py`, so Django does not know which settings to read. To try things out, open the Django shell:

```bash
python manage.py shell
```

For a script you need to run often, write [your own `manage.py` command](../02_django_core/management_commands_full.md).

### RuntimeError: Model class doesn't declare an explicit app_label { #app-label }

```text
RuntimeError: Model class notes.models.Note doesn't declare an explicit app_label and isn't in an application in INSTALLED_APPS.
```

The app exists, but the project does not know about it. Add it to `settings.py`:

```python
INSTALLED_APPS = [
    # ...
    "notes",
]
```

### Error: That port is already in use { #port }

Port `8000` is taken, usually by your previous `runserver` in another terminal. Stop it with Ctrl+C or use another port:

```bash
python manage.py runserver 8001
```

---

## The database

### OperationalError: no such table { #no-such-table }

```text
django.db.utils.OperationalError: no such table: notes_note
```

The model exists in the code, but the table does not exist in the database. In PostgreSQL the same situation reads `relation "notes_note" does not exist`.

```bash
python manage.py makemigrations notes
python manage.py migrate
python manage.py showmigrations notes
```

The first command describes the model changes in a file, the second one runs them in the database. If `makemigrations` without an app name says "No changes detected" and the table is still missing, check that the app is in `INSTALLED_APPS` and that it has a `migrations` folder with an `__init__.py` file. How it works: [Django migrations](../tutorials/03_crud_and_architecture/migrations.md).

Django also warns you about this when the server starts:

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

You added a field, and the table may already have rows. What should go into the new column for them? Django does not decide that for you. For text, choose `2` and give an empty value:

```python
body = models.TextField(blank=True, default="")
```

A relation to another model has no empty string, so there people usually write `null=True`.

### IntegrityError: NOT NULL constraint failed { #not-null }

```text
django.db.utils.IntegrityError: NOT NULL constraint failed: notes_note.owner_id
```

The database refused to save a row without a required value. The last word names the field: `owner_id`, so this is a note without an owner. The view must set it, not the form:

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

`.get()` expects exactly one row and found none. On a website this is normal: the note was deleted, but the link is still around. The user should see a 404, not a server error:

```python
from django.shortcuts import get_object_or_404

note = get_object_or_404(Note, pk=pk, owner=request.user)
```

The `owner=request.user` condition also stops people from opening someone else's note. The opposite error, `MultipleObjectsReturned`, means there are several rows, and then you need `.filter()`.

---

## Routes, views and templates

### TemplateDoesNotExist { #template }

```text
django.template.exceptions.TemplateDoesNotExist: notes/list.html
```

Django went through all the template folders and did not find the file. The path has to repeat the app name twice:

```text
notes/
└── templates/
    └── notes/
        └── list.html      →  render(request, "notes/list.html")
```

Check these in order:

1. The app is in `INSTALLED_APPS`, and `TEMPLATES` has `"APP_DIRS": True`.
2. The folder is called `templates`, with an `s`.
3. Project-wide templates are in a folder listed in `DIRS`: `"DIRS": [BASE_DIR / "templates"]`.
4. The server was restarted after you created a new `templates` folder.

The yellow error page has a "Template-loader postmortem" section with the exact list of paths Django tried.

### NoReverseMatch { #no-reverse-match }

The error comes in two forms, and each has its own fix.

```text
django.urls.exceptions.NoReverseMatch: Reverse for 'note_list' not found. 'note_list' is not a valid view function or pattern name.
```

**There is no such name.** If `urls.py` has `app_name = "notes"`, write the name together with it:

```python
redirect("notes:note_list")
```

```html
<a href="{% url 'notes:note_list' %}">Notes</a>
```

```text
django.urls.exceptions.NoReverseMatch: Reverse for 'detail' with no arguments not found. 1 pattern(s) tried: ['notes/(?P<pk>[0-9]+)/\\Z']
```

**The name exists, but an argument is missing.** The route expects a `pk`:

```python
reverse("notes:detail", args=[note.pk])
```

```html
<a href="{% url 'notes:detail' note.pk %}">{{ note.title }}</a>
```

If you did pass the argument and the error is the same, its value is empty: the template has no `note` variable, or the object has not been saved yet.

### The view didn't return an HttpResponse object. It returned None instead { #no-response }

```text
ValueError: The view notes.views.none didn't return an HttpResponse object. It returned None instead.
```

One of the paths through the view ended without a `return`. Most often `return render(...)` sits inside `if request.method == "POST":`, or the word `return` itself is missing. Check that there is a response for GET, for a valid form and for a form with errors.

### MultiValueDictKeyError { #key-error }

```text
django.utils.datastructures.MultiValueDictKeyError: 'title'
```

The code reads `request.POST["title"]`, but the form did not send that field. Check the `name` attribute in `<input name="title">`: without it the browser does not send the field. Read an optional field with `.get()`:

```python
title = request.POST.get("title", "")
```

And once there are more than one or two fields, leave this work to [a Django form](../tutorials/04_templates_and_forms/forms_evolution.md).

---

## Users and security

### Forbidden (403): CSRF verification failed { #csrf }

```text
Forbidden (403)
CSRF verification failed. Request aborted.
```

The exact reason is in the terminal where the server runs:

```text
Forbidden (CSRF token missing.): /form/
```

The form has no token. Add it right after `<form>`:

```html
<form method="post">
  {% csrf_token %}
  ...
</form>
```

If it works locally but not on a server with HTTPS, the terminal says "Origin checking failed". Then add your domain together with the scheme:

```python
CSRF_TRUSTED_ORIGINS = ["https://notes.example.com"]
```

Do not switch the check off with `@csrf_exempt`: it protects your users from other websites. More detail: [the Django request lifecycle](../02_django_core/request_lifecycle.md).

### Field 'id' expected a number but got AnonymousUser { #anonymous }

```text
TypeError: Field 'id' expected a number but got <SimpleLazyObject: <django.contrib.auth.models.AnonymousUser object at 0x7755ca919eb0>>.
```

The view looks up the user's notes, but a guest opened the page, and a guest has no `id`. Let only logged-in users in:

```python
from django.contrib.auth.decorators import login_required

@login_required
def note_list(request):
    notes = Note.objects.filter(owner=request.user)
```

A guest is redirected to `/accounts/login/?next=/notes/` and comes back after logging in.

### SynchronousOnlyOperation { #sync-only }

```text
django.core.exceptions.SynchronousOnlyOperation: You cannot call this from an async context - use a thread or sync_to_async.
```

An ordinary ORM query was called inside `async def`. There are three ways out, the simplest first:

```python
total = await Note.objects.acount()                       # methods that start with a

titles = [note.title async for note in Note.objects.all()]  # an async for loop

total = await sync_to_async(Note.objects.count)()         # any ordinary function
```

In a WebSocket consumer, use `database_sync_to_async`. More detail: [async views in Django](../tutorials/07_async_django/7a_async_views.md).

---

## After deployment

### DisallowedHost: Invalid HTTP_HOST header { #disallowed-host }

```text
Invalid HTTP_HOST header: 'evil.example'. You may need to add 'evil.example' to ALLOWED_HOSTS.
```

The site was opened at an address that is not on the allowed list. If the domain is yours, add it without `https://` and without a path:

```python
ALLOWED_HOSTS = ["notes.example.com"]
```

If the domain is not yours, do nothing: Django was right to refuse, and bots knock like this all the time. Do not set `["*"]`: a forged address could then end up in, for example, a password reset email.

With `DEBUG` off and an empty list the server does not even start:

```text
CommandError: You must set settings.ALLOWED_HOSTS if DEBUG is False.
```

### Server Error (500) with DEBUG = False { #error-500 }

The user sees only "Server Error (500)", and the terminal is empty too. This is how Django logs by default: it writes to the console only with `DEBUG = True`, and without it tries to email the site admins. Send the log to the console:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
```

Now every 500 error leaves a full traceback in the log:

```text
Internal Server Error: /boom/
Traceback (most recent call last):
  ...
ZeroDivisionError: division by zero
```

Do not turn `DEBUG = True` on a server to look at an error: the traceback page shows everyone your code and part of your settings.

### Static files not loading: 404 for CSS { #static }

With `DEBUG = True`, `runserver` serves static files. With `DEBUG = False` it does not, and the site is left without styles. Collect the files into one folder and serve them with nginx or WhiteNoise.

```bash
python manage.py collectstatic
```

If the command fails, a setting is missing:

```text
ImproperlyConfigured: You're using the staticfiles app without having set the STATIC_ROOT setting to a filesystem path.
```

```python
STATIC_ROOT = BASE_DIR / "staticfiles"
```

---

## Notes Chat App errors { #notes-chat-app }

These errors belong to the book's own application, which runs in Docker.

| What you see | Cause | What to do |
|---|---|---|
| `DATABASE_URL не встановлено. Запускай через docker compose.` (DATABASE_URL is not set) | Django was started without a database: the project has no SQLite fallback | `docker compose up` or your own `DATABASE_URL` variable |
| `connection to server at "localhost" (127.0.0.1), port 5432 failed: Connection refused` | PostgreSQL is not running | `docker compose up -d db` |
| The chat does not connect | the server runs without ASGI, the user is not logged in or is not a member of the group | in DevTools open Network → WS and look at the response code for `/ws/groups/<pk>/chat/` |
| The `web` container is `unhealthy` | the migrations or the server failed | `docker compose logs web` |

The nginx, ngrok and Redis errors are collected on the [pre-launch check](../tutorials/09_deployment/production_checklist.md) page.

---

## If your error is not here

1. Read the **last** line of the traceback: the exception name and the explanation.
2. Go up to the last line that points to a file in your project rather than in `site-packages`.
3. Ask yourself what has changed since everything worked: `git diff`.
4. Search the web for the exception without your own names: `NoReverseMatch with no arguments` rather than the whole message.

## Official documentation

- [Django exceptions](https://docs.djangoproject.com/en/5.2/ref/exceptions/) – every Django exception
- [Migrations](https://docs.djangoproject.com/en/5.2/topics/migrations/) – how migrations work
- [URL dispatcher](https://docs.djangoproject.com/en/5.2/topics/http/urls/) – namespaces and `reverse()`
- [CSRF protection](https://docs.djangoproject.com/en/5.2/ref/csrf/) – why you get a 403 and how to configure it
- [Logging](https://docs.djangoproject.com/en/5.2/topics/logging/) – the default log
- [How to manage static files](https://docs.djangoproject.com/en/5.2/howto/static-files/) – static files
