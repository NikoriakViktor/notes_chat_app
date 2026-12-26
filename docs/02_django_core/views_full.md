---
title: "Views у Django: функції чи класи, приклади обох"
description: "View отримує request і повертає HttpResponse. Коли обрати функцію, а коли ListView чи CreateView: приклади обох варіантів для нотаток."
---

# Views у Django: функції чи класи, приклади обох

**Коротко.** View – це функція або клас, що отримує `request` і повертає `HttpResponse`. Функції легше читати, і вони краще підходять для складної логіки, а класи `ListView` чи `CreateView` скорочують типовий CRUD. Застосунок цієї книги написано на функціях.

> **Що вже є.** URL dispatcher уже знайшов маршрут для `/notes/`. Тепер — функція, яку він викликає. Приклади нижче вже використовують ORM, форми й декоратори доступу: тут достатньо загальної ідеї, а детально вони розбираються в [Частині III](../03_database_and_orm/README.md), [Частині IV](../04_forms_and_validation/README.md) і [Частині VII](../07_auth_and_security/README.md).
>
> View — це точка де HTTP-запит зустрічається з твоєю бізнес-логікою.
> Django отримує request і повертає response. Все інше — деталі реалізації.

## Звідки береться біль

Ти відкриваєш `views.py` через пів року і бачиш функцію на 200 рядків.
У ній пошук, фільтр за тегами, перевірка прав, підрахунок статистики,
два `try/except` і рендер. Правиш одну умову — ламається сторінка в іншому кінці проєкту.

Ніхто не писав її такою навмисно. Кожен рядок колись був «швидко, тільки тут».
Ця глава — про те, як view лишається короткою, навіть коли проєкт росте.

---

## Навігація

| Розділ | Що всередині |
|--------|--------------|
| [1. Контракт View](#1-контракт-view) | HttpRequest → callable → HttpResponse |
| [2. Lifecycle запиту](#2-lifecycle-запиту) | URL dispatch → View → Response |
| [3. FBV — функціональні представлення](#3-fbv--функціональні-представлення) | def view, GET/POST, форми, декоратори |
| [4. CBV — класові представлення](#4-cbv--класові-представлення) | dispatch(), as_view(), class attributes |
| [5. Generic Views](#5-generic-views) | ListView, DetailView, CreateView, UpdateView, DeleteView |
| [6. Mixins](#6-mixins) | LoginRequiredMixin, UserPassesTestMixin, кастомні |
| [7. Форми у Views](#7-форми-у-views) | FBV + Form, FormView, CreateView |
| [8. Декорування CBV](#8-декорування-cbv) | method_decorator, LoginRequiredMixin vs @decorator |
| [9. Вибір FBV vs CBV](#9-вибір-fbv-vs-cbv) | Коли що використовувати |
| [10. Антипатерни](#10-антипатерни) | Fat View, ORM у View, логіка в шаблоні |

---

## 1. Контракт View

Django View — це **Python callable** (функція або метод класу) що дотримується одного контракту:

```
HttpRequest  →  [ callable ]  →  HttpResponse
```

Це весь контракт. Django не вимагає нічого більше.

```python
from django.http import HttpRequest, HttpResponse

# Мінімальна можлива View — функція:
def hello(request: HttpRequest) -> HttpResponse:
    return HttpResponse("Hello!")

# Клас-еквівалент:
from django.views import View

class HelloView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return HttpResponse("Hello!")
```

> **Ключова думка:** View не знає про SQL, не знає про бізнес-логіку, не тримає стан.
> View лише: (1) отримує запит, (2) делегує роботу в selector/service, (3) повертає відповідь.

```mermaid
graph LR
    A["HttpRequest<br>(request)"] --> B["View<br>(callable)"]
    B --> C["HttpResponse<br>(HTML / JSON / redirect)"]
    B -.->|delegate| D["selectors.py<br>(READ)"]
    B -.->|delegate| E["services.py<br>(WRITE)"]

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;

    class A,B,C step;
    class D,E success;
```

### View — офіціант, а не кухар

Контракт простий — дисципліна важча. Офіціант приймає замовлення, перевіряє,
чи гість сидить за своїм столиком, передає замовлення на кухню і приносить страву.
Він не готує.

У Notes Chat App «кухня» — це два модулі: `selectors.py` (читання) і `services.py` (створення, зміна, видалення).
Реальна view створення нотатки робить рівно три речі:

```python
# notes_app/views.py
@login_required
def note_create(request):
    if request.method == 'POST':
        form = NoteForm(request.POST, user=request.user)          # 1. прийняти й перевірити
        if form.is_valid():
            tags = form.cleaned_data.get('tags')
            note = services.create_note(                           # 2. віддати на кухню
                user=request.user,
                title=form.cleaned_data['title'],
                content=form.cleaned_data.get('content', ''),
                priority=form.cleaned_data.get('priority', 1),
                notebook=form.cleaned_data.get('notebook'),
                group=form.cleaned_data.get('group'),
                tag_ids=[t.id for t in tags] if tags else None,
            )
            messages.success(request, f'✅ Нотатку "{note.title}" створено!')
            return redirect('notes_app:note_detail', pk=note.pk)  # 3. відповісти
    else:
        form = NoteForm(user=request.user)
    return render(request, 'notes_app/note_form.html', {
        'form': form, 'title': 'Нова нотатка', 'action': 'Створити',
    })
```

Ні `Note.objects` у view, ні правил «якщо пріоритет > 3, то…». Після успішного POST —
`redirect`, а не `render`: інакше F5 відправить форму вдруге (патерн Post/Redirect/Get, розділ 3.2).

```mermaid
sequenceDiagram
    participant B as Браузер
    participant V as note_create
    participant F as NoteForm
    participant S as services.create_note
    participant DB as PostgreSQL

    B->>V: POST /notes/new/
    V->>F: is_valid()
    F-->>V: так
    V->>S: create_note(user, title, ...)
    S->>DB: INSERT у transaction.atomic()
    DB-->>S: note
    S-->>V: note
    V-->>B: 302 → /notes/42/
    B->>V: GET /notes/42/
    Note over B,V: F5 повторить лише GET — дубля не буде
```

---

## 2. Lifecycle запиту

### Повний шлях від браузера до відповіді

```mermaid
sequenceDiagram
    participant Browser as Браузер
    participant Middleware as Middleware Stack
    participant URLconf as urls.py
    participant View as views.py
    participant Service as services / selectors
    participant DB as PostgreSQL

    Browser->>Middleware: HTTP Request
    Middleware->>Middleware: CSRF / Session / Auth checks
    Middleware->>URLconf: request (перевірений)
    URLconf->>View: view(request, **url_kwargs)

    alt GET запит
        View->>Service: selectors.get_user_notes(user)
        Service->>DB: SELECT ...
        DB-->>Service: rows
        Service-->>View: QuerySet
        View->>Browser: render(template, context) → 200 HTML
    else POST запит
        View->>View: form = NoteForm(request.POST)
        View->>View: form.is_valid()
        alt valid
            View->>Service: services.create_note(...)
            Service->>DB: INSERT ...
            DB-->>Service: created object
            Service-->>View: Note
            View->>Browser: redirect('note_detail', pk) → 302
        else invalid
            View->>Browser: render(form with errors) → 200
        end
    end
```

### URL Dispatch — як Django знаходить View

```python
# notes_project/urls.py  — головний роутер
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('notes_app.urls', namespace='notes_app')),
]

# notes_app/urls.py  — app-level роутер
from django.urls import path
from . import views

app_name = 'notes_app'

urlpatterns = [
    path('notes/',                 views.note_list,   name='note_list'),
    path('notes/new/',             views.note_create, name='note_create'),
    path('notes/<int:pk>/',        views.note_detail, name='note_detail'),
    path('notes/<int:pk>/edit/',   views.note_edit,   name='note_edit'),
    path('notes/<int:pk>/delete/', views.note_delete, name='note_delete'),
]
```

```mermaid
flowchart TD
    A["GET /notes/42/edit/"] --> B[Django URL Dispatcher]
    B --> C{Збіг з urlpatterns?}
    C -->|"path('', include(...))"| D[notes_app URLs]
    D -->|"path('notes/42/edit/', ...)"| E["views.note_edit(request, pk=42)"]
    C -->|Немає збігу| F["404 Not Found"]
    E --> G["get_object_or_404(Note, pk=42, user=request.user)"]
    G -->|Знайдено| H["render form"]
    G -->|Не знайдено| F

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;

    class A,B,D,E,G step;
    class C decision;
    class H success;
    class F error;
```

---

## 3. FBV — Функціональні представлення

FBV — це проста Python функція. Приймає `request` і повертає `HttpResponse`.

### 3.1 Базова анатомія FBV

```python
# notes_app/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import Note
from .forms import NoteForm
from . import selectors, services


@login_required                             # ← декоратор: перевіряє аутентифікацію
def note_list(request):
    """
    GET /notes/  → список нотаток з фільтрами.

    View робить рівно три речі:
    1. Читає параметри з request
    2. Делегує в selector
    3. Рендерить шаблон
    """
    # 1. Параметри з URL query string: /notes/?q=python&tag=5
    search = request.GET.get('q', '').strip()
    tag_id = request.GET.get('tag')

    # 2. Читання через Selector — не прямий ORM у View!
    notes     = selectors.get_user_notes(request.user, search=search or None)
    notebooks = selectors.get_user_notebooks(request.user)
    tags      = selectors.get_user_tags(request.user)

    # 3. Render: QuerySet ще лінивий — SQL виконається тут під час рендеру
    return render(request, 'notes_app/note_list.html', {
        'notes':     notes,
        'notebooks': notebooks,
        'tags':      tags,
        'search':    search,
    })
```

### 3.2 GET/POST розгалуження та PRG патерн

```mermaid
flowchart TD
    A[HTTP Request] --> B{request.method?}
    B -->|GET| C["form = NoteForm(user=request.user)<br>— порожня форма"]
    B -->|POST| D["form = NoteForm(request.POST, user=request.user)<br>— зв'язана форма"]
    C --> Z["render(request, template, form) → 200"]
    D --> E{form.is_valid?}
    E -->|True| F["services.create_note(user, **cleaned_data)"]
    F --> G["redirect('note_detail', pk=note.pk) → 302<br>PRG: F5 безпечний!"]
    E -->|False| Z

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;

    class A,C,D,F,Z step;
    class B,E decision;
    class G success;
```

```python
@login_required
def note_create(request):
    """
    GET  /notes/new/ → показати порожню форму
    POST /notes/new/ → обробити і зберегти

    PRG (Post / Redirect / Get) — стандартний патерн для форм.
    """
    if request.method == 'POST':
        form = NoteForm(request.POST, user=request.user)

        if form.is_valid():
            note = services.create_note(
                user=request.user,
                title=form.cleaned_data['title'],
                content=form.cleaned_data.get('content', ''),
                priority=form.cleaned_data.get('priority', 1),
                tag_ids=[t.id for t in form.cleaned_data.get('tags', [])],
            )
            messages.success(request, f'Нотатку "{note.title}" створено!')
            return redirect('notes_app:note_detail', pk=note.pk)  # ← PRG!
        # is_valid=False → падаємо до render нижче (форма з помилками)

    else:
        form = NoteForm(user=request.user)    # GET: порожня форма

    return render(request, 'notes_app/note_form.html', {
        'form':   form,
        'action': 'Створити',
        'title':  'Нова нотатка',
    })
```

### 3.3 get_object_or_404 та перевірка прав

```python
@login_required
def note_edit(request, pk):
    # get_object_or_404:
    #   якщо не знайдено → 404 Not Found (не 500 Internal Server Error)
    #   user=request.user → перевіряємо що це НАША нотатка (не чужа!)
    note = get_object_or_404(Note, pk=pk, user=request.user)

    if request.method == 'POST':
        form = NoteForm(request.POST, instance=note, user=request.user)
        if form.is_valid():
            services.update_note(
                note,
                title=form.cleaned_data['title'],
                content=form.cleaned_data.get('content', ''),
            )
            return redirect('notes_app:note_detail', pk=note.pk)
    else:
        # instance=note → форма попередньо заповнена поточними даними
        form = NoteForm(instance=note, user=request.user)

    return render(request, 'notes_app/note_form.html', {
        'form':   form,
        'note':   note,
        'action': 'Зберегти',
        'title':  f'Редагувати: {note.title}',
    })


@login_required
def note_delete(request, pk):
    """
    GET  /notes/42/delete/ → сторінка підтвердження
    POST /notes/42/delete/ → видалення → redirect

    Чому тільки POST для видалення?
    Браузери, боти, пошукові системи автоматично переходять за GET-посиланнями.
    GET /notes/42/delete/ при кліку на посилання → нотатка зникає без підтвердження!
    """
    note = get_object_or_404(Note, pk=pk, user=request.user)

    if request.method == 'POST':
        title = note.title
        services.delete_note(note)
        messages.warning(request, f'Нотатку "{title}" видалено.')
        return redirect('notes_app:note_list')

    return render(request, 'notes_app/note_confirm_delete.html', {'note': note})
```

### 3.4 Декоратори для FBV

```python
from django.contrib.auth.decorators import login_required, permission_required
from django.views.decorators.http import require_POST, require_http_methods

# @login_required: якщо не залогінений → redirect на login page
@login_required
def note_list(request): ...

# @require_POST: дозволяє тільки POST → 405 Method Not Allowed для інших
@login_required
@require_POST
def note_delete_api(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    services.delete_note(note)
    return redirect('notes_app:note_list')

# Кілька методів:
@require_http_methods(["GET", "POST"])
def note_form_view(request): ...

# @permission_required: перевіряє конкретний дозвіл Django
@permission_required('notes_app.can_moderate')
def moderation_view(request): ...
```

---

## 4. CBV — Класові представлення

### 4.1 Навіщо CBV існують

FBV мають проблему: **шаблонна логіка повторюється**. Кожна CRUD-view містить однакову структуру:

```python
# FBV для List — завжди однаково:
def note_list(request):
    qs = Note.objects.filter(user=request.user)
    return render(request, 'note_list.html', {'notes': qs})

# FBV для Detail — майже однаково:
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    return render(request, 'note_detail.html', {'note': note})

# FBV для Delete — знову та сама структура...
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    if request.method == 'POST':
        note.delete()
        return redirect('note_list')
    return render(request, 'confirm_delete.html', {'note': note})
```

CBV вирішують це через **ООП**: успадкування, перевизначення методів, mixins.

### 4.2 dispatch() — серце CBV

Коли запит приходить до CBV, Django викликає `dispatch()`. Це **маршрутизатор HTTP-методів**:

```
HTTP Request → as_view() → dispatch() → get() / post() / put() / delete()
```

```python
# Спрощена внутрішня реалізація View.dispatch():
class View:
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options']

    @classmethod
    def as_view(cls, **initkwargs):
        """Повертає функцію-обгортку для urls.py."""
        def view(request, *args, **kwargs):
            self = cls(**initkwargs)         # ← новий екземпляр для кожного запиту!
            self.setup(request, *args, **kwargs)
            return self.dispatch(request, *args, **kwargs)
        return view

    def dispatch(self, request, *args, **kwargs):
        """Маршрутизує на відповідний метод класу за HTTP-методом."""
        method_name = request.method.lower()
        if method_name in self.http_method_names:
            handler = getattr(self, method_name, self.http_method_not_allowed)
        else:
            handler = self.http_method_not_allowed
        return handler(request, *args, **kwargs)
```

```mermaid
flowchart TD
    A["HTTP POST /notes/new/"] --> B["URLconf: NoteCreateView.as_view()"]
    B --> C["View.__init__() — новий екземпляр"]
    C --> D["View.setup(request, *args, **kwargs)"]
    D --> E["View.dispatch(request)"]
    E --> F{request.method.lower?}
    F -->|get| G["View.get(request)"]
    F -->|post| H["View.post(request)"]
    F -->|delete| I["View.delete(request)"]
    F -->|Не визначений| J["405 Method Not Allowed"]
    G --> K["HttpResponse"]
    H --> K

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;

    class A,B,C,D,E,G,H,I step;
    class F decision;
    class K success;
    class J error;
```

### 4.3 FBV → CBV: порівняння

```python
# ─── FBV ─────────────────────────────────────────────────────────────
def note_list(request):
    if not request.user.is_authenticated:
        return redirect('/login/')
    if request.method == 'GET':
        notes = selectors.get_user_notes(request.user)
        return render(request, 'note_list.html', {'notes': notes})
    return HttpResponseNotAllowed(['GET'])


# ─── CBV (базовий View) ───────────────────────────────────────────────
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin

class NoteListView(LoginRequiredMixin, View):
    template_name = 'note_list.html'     # ← class attribute

    def get(self, request):              # ← окремий метод для GET
        notes = selectors.get_user_notes(request.user)
        return render(request, self.template_name, {'notes': notes})
    # POST → 405 автоматично (немає методу post())
    # auth → LoginRequiredMixin (немає if is_authenticated)
```

### 4.4 as_view() — підключення до URL

```python
# urls.py
from django.urls import path
from .views import NoteListView, NoteDetailView

urlpatterns = [
    # FBV — передаємо функцію напряму:
    path('notes/', views.note_list, name='note_list'),

    # CBV — обов'язково викликаємо .as_view():
    path('notes/', NoteListView.as_view(), name='note_list'),

    # as_view() приймає class attributes як kwargs:
    path('notes/', NoteListView.as_view(template_name='custom_list.html')),
    #                                    ↑ override атрибута для цього URL
]
```

### 4.5 Перевизначення class attributes

```python
# Успадкування дозволяє змінювати поведінку без редагування батьківського класу:

class BaseUserView(LoginRequiredMixin, View):
    """Базовий клас для всіх views що вимагають user фільтрацію."""
    model = None

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)


class NoteListView(BaseUserView):
    model = Note
    template_name = 'note_list.html'

    def get_queryset(self):
        # Розширюємо батьківський — + оптимізація
        return super().get_queryset().select_related('notebook').prefetch_related('tags')

    def get(self, request):
        return render(request, self.template_name, {'notes': self.get_queryset()})


class NotebookListView(BaseUserView):
    model = Notebook
    template_name = 'notebook_list.html'

    def get(self, request):
        return render(request, self.template_name, {'notebooks': self.get_queryset()})
```

---

## 5. Generic Views

Django надає вбудовані CBV для найпоширеніших CRUD-операцій.
Вони містять **80% роботи автоматично** — ти тільки налаштовуєш.

### Ієрархія Generic Views

```mermaid
graph TD
    A[View] --> B["TemplateView<br>статична сторінка"]
    A --> C["ListView<br>список об'єктів"]
    A --> D["DetailView<br>один об'єкт"]
    A --> E["FormView<br>будь-яка форма"]
    E --> F["CreateView<br>створення через ModelForm"]
    E --> G["UpdateView<br>редагування через ModelForm"]
    A --> H["DeleteView<br>видалення"]

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;

    class A,B,C,D,H step;
    class E decision;
    class F,G success;
```

### 5.1 ListView

```python
from django.views.generic import ListView
from django.contrib.auth.mixins import LoginRequiredMixin

class NoteListView(LoginRequiredMixin, ListView):
    model = Note
    template_name = 'notes_app/note_list.html'
    context_object_name = 'notes'           # ← ім'я у шаблоні (default: object_list)
    paginate_by = 20                         # ← пагінація автоматично!
    ordering = ['-is_pinned', '-updated_at']

    def get_queryset(self):
        """
        Перевизначаємо default queryset (Model.objects.all())
        щоб фільтрувати по user і додати оптимізацію.
        """
        qs = Note.objects.filter(
            user=self.request.user,
            is_archived=False,
        ).select_related('notebook').prefetch_related('tags')

        search = self.request.GET.get('q')
        if search:
            qs = qs.filter(title__icontains=search)

        return qs

    def get_context_data(self, **kwargs):
        """Додаємо додаткові дані до контексту."""
        context = super().get_context_data(**kwargs)   # ← 'notes' вже тут!
        context['notebooks'] = selectors.get_user_notebooks(self.request.user)
        context['tags']      = selectors.get_user_tags(self.request.user)
        context['search']    = self.request.GET.get('q', '')
        return context

# ListView автоматично:
# 1. Викликає get_queryset()
# 2. Передає result у context[context_object_name]
# 3. Обробляє paginate_by → додає page_obj у контекст
# 4. Рендерить template_name
```

### 5.2 DetailView

```python
from django.views.generic import DetailView

class NoteDetailView(LoginRequiredMixin, DetailView):
    model = Note
    template_name = 'notes_app/note_detail.html'
    context_object_name = 'note'

    def get_queryset(self):
        """Фільтруємо по user → автоматично 404 для чужих нотаток."""
        return Note.objects.filter(
            user=self.request.user
        ).select_related('notebook', 'user').prefetch_related('tags', 'reminders')

# DetailView автоматично:
# 1. Бере pk або slug з URL kwargs
# 2. Викликає get_queryset().get(pk=pk) → або об'єкт або 404
# 3. Передає об'єкт у context[context_object_name]
# 4. Рендерить template_name
```

### 5.3 CreateView

```python
from django.views.generic.edit import CreateView
from django.urls import reverse_lazy

class NoteCreateView(LoginRequiredMixin, CreateView):
    model = Note
    form_class = NoteForm                              # ← наша форма
    template_name = 'notes_app/note_form.html'
    success_url = reverse_lazy('notes_app:note_list') # ← після успіху

    def get_form_kwargs(self):
        """Передаємо user у форму (для фільтрації queryset у полях)."""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        """Викликається коли form.is_valid() == True."""
        # Використовуємо Service замість form.save():
        note = services.create_note(
            user=self.request.user,
            title=form.cleaned_data['title'],
            content=form.cleaned_data.get('content', ''),
            priority=form.cleaned_data.get('priority', 1),
            tag_ids=[t.id for t in form.cleaned_data.get('tags', [])],
        )
        messages.success(self.request, f'Нотатку "{note.title}" створено!')
        return redirect('notes_app:note_detail', pk=note.pk)

    def form_invalid(self, form):
        """Викликається коли form.is_valid() == False."""
        messages.error(self.request, 'Виправ помилки у формі.')
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Створити'
        context['title'] = 'Нова нотатка'
        return context

# CreateView автоматично:
# GET  → get_form() → render з порожньою формою
# POST → get_form(request.POST) → is_valid():
#          True  → form_valid(form)  → success_url redirect
#          False → form_invalid(form) → render з помилками
```

### 5.4 UpdateView

```python
from django.views.generic.edit import UpdateView

class NoteUpdateView(LoginRequiredMixin, UpdateView):
    model = Note
    form_class = NoteForm
    template_name = 'notes_app/note_form.html'

    def get_queryset(self):
        # Тільки свої нотатки — чужі → 404
        return Note.objects.filter(user=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        services.update_note(
            self.object,
            title=form.cleaned_data['title'],
            content=form.cleaned_data.get('content', ''),
        )
        return redirect('notes_app:note_detail', pk=self.object.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Зберегти'
        context['title'] = f'Редагувати: {self.object.title}'
        return context

# UpdateView ≈ CreateView але:
# - get_queryset().get(pk=pk) для знаходження об'єкта
# - GET → форма попередньо заповнена instance=self.object
```

### 5.5 DeleteView

```python
from django.views.generic.edit import DeleteView

class NoteDeleteView(LoginRequiredMixin, DeleteView):
    model = Note
    template_name = 'notes_app/note_confirm_delete.html'
    success_url = reverse_lazy('notes_app:note_list')

    def get_queryset(self):
        return Note.objects.filter(user=self.request.user)

    def form_valid(self, form):
        """Перевизначаємо щоб використати Service і message."""
        title = self.object.title
        services.delete_note(self.object)
        messages.warning(self.request, f'Нотатку "{title}" видалено.')
        return redirect(self.success_url)

# DeleteView автоматично:
# GET  → render сторінки підтвердження
# POST → self.object.delete() → redirect success_url
```

### Що Generic Views роблять автоматично

| Generic View | Автоматично | Зазвичай перевизначають |
|---|---|---|
| `ListView` | `all()`, paginate, render | `get_queryset()` — фільтрація по user |
| `DetailView` | `get(pk=pk)` → 404, render | `get_queryset()` — права доступу |
| `CreateView` | GET форма, POST валідація, `form.save()` | `form_valid()` якщо потрібен Service |
| `UpdateView` | GET заповнена форма, POST оновлення | `get_queryset()` + `form_valid()` |
| `DeleteView` | GET підтвердження, POST видалення | `get_queryset()` + `form_valid()` |

---

## 6. Mixins

Mixin — це клас що надає **одну конкретну поведінку** і не є самостійним view.
Комбінується через **multiple inheritance** (множинне успадкування).

### 6.1 Вбудовані auth mixins

```python
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UserPassesTestMixin,
)

# LoginRequiredMixin: якщо не залогінений → redirect на login
class NoteListView(LoginRequiredMixin, ListView):
    login_url = '/accounts/login/'       # ← куди redirect (default: settings.LOGIN_URL)
    redirect_field_name = 'next'         # ← ?next=/notes/ щоб повернутись після логіну
    model = Note
    ...


# PermissionRequiredMixin: перевіряє конкретний дозвіл
class AdminNoteView(PermissionRequiredMixin, ListView):
    permission_required = 'notes_app.can_moderate'
    model = Note


# UserPassesTestMixin: довільна логіка перевірки
class OwnerOnlyNoteView(UserPassesTestMixin, DetailView):
    model = Note

    def test_func(self):
        """Повертає True → доступ дозволений, False → 403 Forbidden."""
        note = self.get_object()
        return self.request.user == note.user
```

### 6.2 Правильний порядок MRO

```python
# ✅ ПРАВИЛЬНО: Mixin ПЕРШИЙ, Generic View ОСТАННІЙ
class NoteListView(LoginRequiredMixin, ListView):
    ...

# ❌ НЕПРАВИЛЬНО: Generic View першим ламає MRO
class NoteListView(ListView, LoginRequiredMixin):
    ...
```

```mermaid
graph LR
    A["NoteListView"] -->|MRO порядок| B["LoginRequiredMixin"]
    B --> C["ListView"]
    C --> D["View"]
    D --> E["object"]

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    class A,D,E step;
    class C success;
    class B warning;
```

> **Чому:** Python MRO (C3 linearization) іде зліва направо.
> `dispatch()` з `LoginRequiredMixin` має спрацювати ПЕРЕД `dispatch()` з `View`.
> Тому Mixin завжди перший.

### 6.3 Кастомний Mixin

```python
class UserQuerySetMixin:
    """
    Автоматично фільтрує queryset по поточному user.
    Підключається до будь-якого Generic View з get_queryset().
    """
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


# Використання — один рядок замість get_queryset() у кожному view:
class NoteListView(LoginRequiredMixin, UserQuerySetMixin, ListView):
    model = Note        # get_queryset() автоматично фільтрує по user!

class NoteDetailView(LoginRequiredMixin, UserQuerySetMixin, DetailView):
    model = Note

class NoteDeleteView(LoginRequiredMixin, UserQuerySetMixin, DeleteView):
    model = Note
    success_url = reverse_lazy('notes_app:note_list')
```

### 6.4 Обмеження: один Generic View parent

```python
# ❌ НЕ БУДЕ ПРАЦЮВАТИ: два Generic Views в одному класі
class BadView(ListView, CreateView):
    # Конфлікт методів get() і post() між ListView і CreateView
    # MRO не вирішить — поведінка непередбачувана
    ...

# ✅ Рішення 1: окремі класи
class NoteListView(LoginRequiredMixin, ListView): ...
class NoteCreateView(LoginRequiredMixin, CreateView): ...

# ✅ Рішення 2: FBV для складних комбінацій (список + форма на одній сторінці)
@login_required
def note_list_and_create(request):
    notes = selectors.get_user_notes(request.user)
    form = NoteForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        services.create_note(user=request.user, **form.cleaned_data)
        return redirect('notes_app:note_list')
    return render(request, 'note_list_create.html', {'notes': notes, 'form': form})
```

---

## 7. Форми у Views

### 7.1 FBV + Form — стандартний патерн

```mermaid
sequenceDiagram
    participant Browser
    participant FBV as FBV (note_create)
    participant Form as NoteForm
    participant Service as services.create_note

    Browser->>FBV: GET /notes/new/
    FBV->>Form: NoteForm(user=request.user)
    Form-->>FBV: порожня форма
    FBV->>Browser: render(form) → 200 HTML

    Browser->>FBV: POST /notes/new/ (дані форми)
    FBV->>Form: NoteForm(request.POST, user=request.user)
    FBV->>Form: form.is_valid()

    alt valid
        Form-->>FBV: True + cleaned_data
        FBV->>Service: create_note(user, title, ...)
        Service-->>FBV: Note object
        FBV->>Browser: redirect(note_detail, pk) → 302
    else invalid
        Form-->>FBV: False + form.errors
        FBV->>Browser: render(form with errors) → 200
    end
```

```python
# Стандартна структура FBV з формою — запам'ятай назавжди:
@login_required
def note_create(request):
    if request.method == 'POST':
        form = NoteForm(request.POST, user=request.user)    # ← bound form
        if form.is_valid():
            note = services.create_note(user=request.user, ...)
            return redirect('notes_app:note_detail', pk=note.pk)  # ← PRG
    else:
        form = NoteForm(user=request.user)                  # ← unbound form

    return render(request, 'template.html', {'form': form})
```

### 7.2 FormView — CBV для будь-якої форми

```python
from django.views.generic.edit import FormView
from django.urls import reverse_lazy

class NoteCreateFormView(LoginRequiredMixin, FormView):
    template_name = 'notes_app/note_form.html'
    form_class = NoteForm
    success_url = reverse_lazy('notes_app:note_list')

    def get_form_kwargs(self):
        """Додаємо user у kwargs для форми."""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        """Автоматично викликається коли form.is_valid() == True."""
        services.create_note(
            user=self.request.user,
            title=form.cleaned_data['title'],
        )
        return super().form_valid(form)  # ← redirect на success_url
```

### 7.3 Внутрішній механізм FormView

```mermaid
flowchart TD
    A[HTTP Request] --> B{request.method?}
    B -->|GET| C["get_form() → unbound form"]
    B -->|POST| D["get_form() → bound form з request.POST"]
    C --> E["get_context_data(form=form)"]
    D --> F{"form.is_valid()?"}
    F -->|True| G["form_valid(form)"]
    F -->|False| H["form_invalid(form)"]
    G --> I["redirect до success_url → 302"]
    H --> J["get_context_data(form=form)"]
    E --> K["render_to_response(context) → 200"]
    J --> K

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;

    class A,C,D,E,J step;
    class B,F decision;
    class G,I,K success;
    class H error;
```

### 7.4 FBV vs CBV для форм — порівняння

| | FBV | FormView | CreateView |
|---|---|---|---|
| GET форма | `form = Form()` → render | автоматично | автоматично |
| POST bind | `form = Form(POST)` | автоматично | автоматично |
| is_valid | `if form.is_valid()` | автоматично | автоматично |
| success redirect | `redirect(...)` | `success_url` | `success_url` |
| Flexibilty | максимальна | середня | мінімальна |
| Читабельність | явна | ОО-стиль | декларативна |

---

## 8. Декорування CBV

FBV декоруються через `@decorator`. CBV — складніше, бо це клас, не функція.

### Спосіб 1: через URLconf (один екземпляр)

```python
# urls.py
from django.contrib.auth.decorators import login_required
from django.views.generic import TemplateView

urlpatterns = [
    # Декоратор застосовується тільки до цього URL:
    path('secret/', login_required(TemplateView.as_view(template_name='secret.html'))),
]
# ⚠️ Не декорує весь клас — тільки цей конкретний URL
```

### Спосіб 2: method_decorator на dispatch (весь клас)

```python
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

# Один декоратор — на клас:
@method_decorator(login_required, name='dispatch')
class ProtectedView(TemplateView):
    template_name = 'secret.html'

# Кілька декораторів — список:
decorators = [never_cache, login_required]

@method_decorator(decorators, name='dispatch')
class ProtectedView(TemplateView):
    template_name = 'secret.html'
# Порядок виконання: never_cache → login_required (зліва направо)

# Або декорувати конкретний метод (не dispatch):
class NoteDetailView(DetailView):
    @method_decorator(login_required)
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
```

### Спосіб 3: LoginRequiredMixin (рекомендований для auth)

```python
# Найчистіший спосіб для auth:
from django.contrib.auth.mixins import LoginRequiredMixin

class NoteListView(LoginRequiredMixin, ListView):
    model = Note
    # LoginRequiredMixin перевизначає dispatch() автоматично — чистіше ніж декоратор
```

### Порівняння підходів декорування

| Спосіб | Код | Коли використовувати |
|--------|-----|---------------------|
| URLconf decorator | `login_required(View.as_view())` | Швидко для одного URL |
| `@method_decorator` | `@method_decorator(dec, name='dispatch')` | Нестандартні декоратори (cache, vary_on) |
| Mixin | `LoginRequiredMixin` | Auth/permissions — завжди краще |

---

## 9. Вибір: FBV vs CBV

```mermaid
flowchart TD
    A[Нова View потрібна] --> B{Стандартна CRUD?}
    B -->|Список| C[ListView]
    B -->|Деталь| D[DetailView]
    B -->|Створення| E[CreateView]
    B -->|Редагування| F[UpdateView]
    B -->|Видалення| G[DeleteView]
    B -->|Тільки форма| H[FormView]
    B -->|ні| I{Складна бізнес-логіка?}
    I -->|так| J[FBV — максимальний контроль]
    I -->|Спільна поведінка для кількох views| K[CBV + Mixin]
    I -->|Кілька форм на одній сторінці| J

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;

    class A step;
    class B,I decision;
    class C,D,E,F,G,H,J,K success;
```

| Ситуація | Рекомендація |
|----------|-------------|
| CRUD зі стандартними шаблонами | Generic CBV |
| Складна POST логіка | FBV або CBV + form_valid() |
| Кілька форм на одній сторінці | FBV |
| Потрібна спільна поведінка | CBV + Mixin |
| API endpoint (JSON) | FBV або DRF APIView |
| Навчання / читабельність | FBV |

### Чому Notes Chat App — на FBV

Позиція автора, без «залежить від ситуації».

**Усі 38 HTML-views у `notes_app/views.py` — функції. Жодного класу.** Це рішення, а не «не встигли».

Generic CBV зручні, коли view сама ходить у модель: `get_queryset()` → `Model.objects…`,
`form_valid()` → `form.save()`. У нас між view і моделлю стоять selectors і services.
Щойно ти підключаєш їх до CBV, доводиться перевизначати `get_queryset()` під selector
і `form_valid()` під service у кожному класі. Автоматика зникає, а ціна лишається:
логіка розмазана по методах, `super()`-ланцюжку і MRO.

FBV із сервісним шаром читається зверху вниз за 30 секунд — для навчального проєкту це правильний вибір.

**Де клас — нормально.** REST API в `notes_app/api.py` — клас `NoteViewSet(viewsets.ViewSet)`:
роутер DRF сам будує URL для `list` / `retrieve` / `create` і дії `pin`. Але й там методи
лише викликають selectors і services — правило «офіціант не готує» однакове для функцій і класів.

**Коли вердикт змінюється.** Немає сервісного шару, і застосунок — чесний CRUD
(довідники, внутрішня адмінка)? Тоді Generic CBV виграють: менше коду, пагінація з коробки,
`LoginRequiredMixin` для прав.

| Проєкт | Вибір |
|---|---|
| Є selectors / services | FBV |
| Стандартний CRUD без сервісного шару | Generic CBV |
| Спільна поведінка для багатьох views (не CRUD) | CBV + Mixin |
| REST API | DRF `ViewSet` / `APIView` |

---

## 10. Антипатерни

| Антипатерн | Що не так | Виправлення |
|-----------|-----------|------------|
| ORM прямо у View | `Note.objects.filter(...)` у `views.py` | Перенести в `selectors.py` |
| Бізнес-логіка у View | `if note.priority > 3: note.is_pinned = True` | Перенести в `services.py` |
| Логіка у шаблоні | `{% if note.user.profile.settings.allow_pin %}` | Logic → View / Service |
| Fat View | 200+ рядків у view функції | Розбити на Selector + Service + форми |
| `.get()` без 404 | `Note.objects.get(pk=pk)` → 500 якщо нема | `get_object_or_404()` |
| DELETE через GET | `GET /notes/delete/?pk=5` | Тільки POST для деструктивних операцій |
| `print()` в production | `print(request.POST)` | Django logging + Debug Toolbar |
| `request.POST[key]` в ORM | Прямо в `Note.objects.create(title=request.POST['title'])` | Через форму → `cleaned_data` |
| `render()` після успішного POST | F5 створює дубль | `redirect()` після POST (PRG) |
| `get_object_or_404(Note, pk=pk)` без `user=` | будь-хто відкриє чужу нотатку за `pk` (IDOR) | фільтр за власником або selector з правилом доступу |
| `redirect(request.GET.get('next'))` | open redirect на сайт атакувальника | `url_has_allowed_host_and_scheme()` |
| `try/except` з traceback у відповіді | у production видно шляхи й код | нічого не ловити у view; `DEBUG=False` + шаблон `500.html` + `LOGGING` |
| Generic CBV поверх сервісного шару | перевизначення в кожному класі, автоматика не працює | FBV або CBV лише там, де немає services |

**Документація:**
[Writing views](https://docs.djangoproject.com/en/5.2/topics/http/views/) · [`redirect`](https://docs.djangoproject.com/en/5.2/topics/http/shortcuts/#redirect) · [`get_object_or_404`](https://docs.djangoproject.com/en/5.2/topics/http/shortcuts/#get-object-or-404) · [Class-based views](https://docs.djangoproject.com/en/5.2/topics/class-based-views/intro/) · [Generic editing views](https://docs.djangoproject.com/en/5.2/topics/class-based-views/generic-editing/) · [DRF ViewSets](https://www.django-rest-framework.org/api-guide/viewsets/)

---

## Швидка шпаргалка

```python
# === FBV шаблон ===
@login_required
def my_view(request, pk):
    obj = get_object_or_404(MyModel, pk=pk, user=request.user)

    if request.method == 'POST':
        form = MyForm(request.POST, instance=obj)
        if form.is_valid():
            services.update_my_object(obj, **form.cleaned_data)
            return redirect('my_app:detail', pk=obj.pk)
    else:
        form = MyForm(instance=obj)

    return render(request, 'template.html', {'form': form, 'obj': obj})


# === CBV (ListView) ===
class MyListView(LoginRequiredMixin, ListView):
    model = MyModel
    template_name = 'my_list.html'
    context_object_name = 'objects'
    paginate_by = 20

    def get_queryset(self):
        return MyModel.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['extra'] = 'data'
        return ctx


# === URL реєстрація ===
urlpatterns = [
    # FBV:
    path('',       views.my_view,            name='my_view'),
    # CBV:
    path('list/',  views.MyListView.as_view(), name='my_list'),
]
```

---

## Зв'язок з рештою документації

| Тема | Файл |
|------|------|
| Forms (Trust Boundary, Validation Pipeline) | [DJANGO_FORMS.md](../04_forms_and_validation/django_forms_full.md) |
| Services (бізнес-логіка, atomic, on_commit) | [DJANGO_SERVICES.md](../06_application_architecture/django_services_full.md) |
| Selectors (читання даних, N+1) | [DJANGO_SELECTORS.md](../06_application_architecture/django_selectors_full.md) |
| ORM: QuerySet, select_related, prefetch_related | [DJANGO_ORM_DEEP.md](../03_database_and_orm/django_orm_full.md) |
| Практичний проект (notes_chat_app) | [notes_chat_app/README.md](https://github.com/NikoriakViktor/notes_chat_app/blob/main/README.md) |

---

**Далі →** [Request Lifecycle](request_lifecycle.md) — URL і view розібрано окремо; тепер — повний шлях запиту крізь Django, разом із middleware до і після view.
