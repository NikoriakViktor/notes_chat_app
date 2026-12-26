---
title: "Claude Design і Django: промпти для сторінок, форм і шаблонів"
description: "Claude Design малює інтерфейс за описом словами. Готові промпти для сторінок і форм, перенесення в шаблони Django та чек-лист перевірки."
---

# Claude Design і Django: промпти для сторінок, форм і шаблонів

**Коротко.** Claude Design малює інтерфейс за описом словами. Щоб результат легко став шаблоном Django, додай у промпт вимоги: Bootstrap 5, імена полів форми, стани помилок і спільний `base.html`. Тут є готові промпти й чек-лист перевірки.

> Попередній розділ, [«Від макета до шаблону»](ui_design_tools_full.md), показав карту інструментів. Тут — один інструмент докладно: **Claude Design**, у якому інтерфейс описують словами, а Claude малює його на полотні поруч із розмовою.
> Головне в розділі — не «як отримати гарну картинку», а **як отримати дизайн, який легко стає Django-шаблоном**: з правильними полями форми, станами помилок, `{% for %}` замість трьох копій картки і `{% url %}` замість `href="page.html"`.
> Для цього в розділі є **бібліотека промптів**: для дизайну сторінок, для форм, для перенесення в Django Templates і для перевірки результату.

**Проєкт для практики:** Notes Chat App — `NoteForm` у `notes_app/forms.py`, шаблони `templates/base.html`, `templates/layouts/dashboard.html`, `notes_app/templates/notes_app/note_form.html`, маршрути `notes_app/urls.py` (простір імен `notes_app`).

**Маршрут розділу:**

| § | Питання | Що зрозумієш |
|---|---------|--------------|
| [0](#what) | Що таке Claude Design і де він? | де відкрити, які плани, які обмеження |
| [1](#workflow) | Як проходить робота? | старт → дизайн-система → опис → правки → експорт |
| [2](#contract) | Як зробити дизайн «зручним для Django»? | «контракт Django» — текст, який іде в кожен промпт |
| [3](#prompts-design) | Промпти для сторінок | список, деталі, layout, порожній стан |
| [4](#prompts-forms) | Промпти для форм | поля з моделі, помилки, help text, CSRF |
| [5](#export) | Як забрати дизайн? | HTML, .zip, Handoff у Claude Code |
| [6](#prompts-django) | Промпти для перенесення в Django | розрізати на шаблони, форма, static, url, messages |
| [7](#forms-code) | Як виглядає результат для форми? | три способи рендерити форму після дизайну |
| [8](#review) | Як перевірити, що вийшло? | чек-лист безпеки, даних і доступності |
| [9](#mistakes) | Типові помилки | чого не робити |
| [10](#practice) | Практика | повний цикл на одній сторінці |

---

## 0. Що таке Claude Design { #what }

**Claude Design** — режим Claude для дизайнів, інтерактивних прототипів, односторінкових документів та іншої візуальної роботи. Ти пишеш у розмові, що потрібно, а Claude будує дизайн на **полотні (canvas)** поруч із чатом. Технічно це один із шаблонів, з якого створюється **артефакт** Claude.

### Де його відкрити

| Де | Як |
|---|---|
| Розмова на claude.ai або в програмі для комп'ютера | попроси дизайн у повідомленні або обери **Output → Design** у полі повідомлення |
| Вкладка **Artifacts** | обери шаблон **Design** (у новому інтерфейсі вкладка може називатися **Library** → кнопка **New**) |
| Claude Code | попроси дизайн у сесії або виклич команду `/design` |
| Мобільні програми iOS / Android | переглядати й редагувати можна, а доступ (Share) змінюють на вебі або в програмі для комп'ютера |

!!! warning "Окремий сайт claude.ai/design закривається"
    Старий окремий сайт Claude Design працює до **14 грудня 2026 року**. Проєкти звідти можна перенести в Claude (меню «…» → **Move to Claude**); чати й коментарі окремого сайту не переносяться. Нові дизайни роби вже в Claude — через розмову або вкладку Artifacts.

### Хто має доступ

| План | Claude Design | Дизайн-системи (beta) |
|---|---|---|
| Free | так | ні (свої наявні можна лише завантажити) |
| Pro, Max, Ultra, Team | так, увімкнено за замовчуванням | так, увімкнено за замовчуванням |
| Enterprise | так (вмикає власник організації) | вимкнено, доки власник не ввімкне **Design systems** |

Claude Design витрачає **ті самі ліміти використання**, що й звичайні розмови та Claude Code: окремої квоти немає. Довгі ітерації над дизайном швидше вичерпують ліміт, тому формулюй промпт одразу повно (див. [§ 2](#contract)).

### Відомі обмеження (станом на грудень 2026)

- **немає історії версій** — перед великою зміною попроси: «Save what we have and try a completely different approach» (збережи поточне і спробуй інший підхід);
- **inline-коментарі** іноді зникають, перш ніж Claude їх прочитає — тоді встав той самий текст у чат;
- спільне редагування кількома людьми одночасно поки нестабільне;
- для додавання тексту, фігур і нотаток на полотні потрібна миша або тачпад;
- **Figma немає серед форматів експорту**: Figma-файли можна дати лише як джерело для дизайн-системи.

---

## 1. Як проходить робота { #workflow }

```mermaid
flowchart TD
    S["Старт<br>розмова · Artifacts → Design · /design"]:::step --> DS["Дизайн-система<br>необов'язково"]:::step
    DS --> C["Контекст<br>скріни, base.html, forms.py"]:::step
    C --> P["Промпт<br>+ контракт Django"]:::warning
    P --> R{"Подобається?"}:::decision
    R -- ні --> E["Правки<br>чат · коментар · полотно"]:::step
    E --> R
    R -- так --> X["Export<br>HTML · .zip · Handoff"]:::success
    X --> D["Django Templates<br>у твоєму репозиторії"]:::success

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

### 1.1 Дизайн-система (якщо є платний план)

Дизайн-система — це збережені кольори, шрифти, компоненти й правила компонування, які Claude застосовує до кожного нового дизайну. Її можна попросити побудувати з **підключених застосунків, завантажених файлів, Figma-файлів, презентацій, логотипів і шрифтів**, або з репозиторію GitHub чи локального коду.

Для Django-проєкту найкорисніше джерело — **твої власні шаблони**: завантаж `templates/base.html`, `templates/layouts/dashboard.html`, один-два шаблони сторінок і файл зі своїм CSS. Тоді нові екрани вийдуть у тому самому стилі, що й наявний застосунок. Протестуй систему на пробному проєкті й увімкни перемикач **Published**, щоб вона стала типовою для команди. Керування: **Settings → Capabilities → Design systems → Manage**.

!!! note "`/design-sync` — для React-проєктів"
    У Claude Code команда `/design-sync` читає токени й компоненти напряму, коли дизайн-система побудована на React-компонентах. Для Django-шаблонів простіше завантажити `base.html` і CSS як файли.

На плані Free дизайн-систем немає — тоді стиль задає **контракт Django** з [§ 2](#contract): «Bootstrap 5.3, тема за замовчуванням, іконки Bootstrap Icons».

### 1.2 Три способи правити дизайн

| Спосіб | Коли | Приклад |
|---|---|---|
| **Чат** | структурні зміни, варіанти | «Дай 3 варіанти розкладки сторінки списку: сітка карток, таблиця, список з прев'ю» |
| **Inline-коментар** (клік по елементу на полотні) | зміна одного компонента | на картці: «додай бейдж пріоритету в правий верхній кут» |
| **Пряме редагування на полотні** | швидкі візуальні правки | перетягнути, змінити розмір, вирівняти |

Правило: **чат — для структури, коментар — для компонента, полотно — для пікселів**.

---

## 2. «Контракт Django»: текст для кожного промпту { #contract }

### Проблема

Якщо написати «зроби гарну сторінку нотаток», Claude обере вигляд і технології сам: може з'явитися власний CSS на 300 рядків, Tailwind, React-компоненти, вигадані поля («Автор», «Лайки»), форма без `method`. Такий результат гарний на полотні, але перенести його в Django важко.

### Рішення

Перед кожним промптом дизайну встав **контракт** — короткий опис обмежень, які роблять результат зручним для Django. Скопіюй його собі в нотатки один раз:

```text
КОНТРАКТ DJANGO (дотримуйся в усіх екранах):
- Технології: чистий HTML5 + Bootstrap 5.3.3 з CDN jsDelivr + Bootstrap Icons 1.11.
  Без React, Vue, Tailwind, jQuery і без збірки. Власний CSS — мінімум, в одному <style>.
- Класи: лише класи Bootstrap (container/row/col, card, btn, form-control, form-select,
  is-invalid, invalid-feedback, form-text, alert, table, badge, nav). Не вигадуй класів.
- Дані: використовуй лише поля з моделі нижче. Не додавай полів, яких немає в моделі.
- Повтори: блок, який повторюється для кожного об'єкта, познач коментарями
  <!-- django:for note in notes --> ... <!-- django:endfor -->.
  Порожній стан познач <!-- django:empty -->.
- Посилання: замість адрес пиши href="#" і коментар з іменем маршруту,
  наприклад <!-- url: notes_app:note_detail pk=note.pk -->.
- Форми: method="post", біля початку форми коментар <!-- csrf_token -->,
  кожне поле має <label for="id_<ім'я_поля>"> і id="id_<ім'я_поля>" (як генерує Django).
- Стани форми: покажи поруч два варіанти — порожня форма і форма з помилками
  (is-invalid + invalid-feedback під полем + alert для загальних помилок).
- Повідомлення: зона для flash-повідомлень над вмістом сторінки (alert-success / alert-danger, з кнопкою закриття).
- Адаптивність: має працювати на 390px і 1400px; на телефоні — одна колонка.
- Доступність: усі поля з label, у кнопок-іконок — aria-label, контраст тексту достатній.
- Мова інтерфейсу: українська.
```

І **модель даних** — справжні поля з твого `models.py` / `forms.py`. Для Notes Chat App:

```text
МОДЕЛЬ Note (поля форми NoteForm, у цьому порядку):
- title: рядок до 200 символів, обов'язкове — label «Заголовок»
- content: довгий текст, необов'язкове — «Зміст»
- priority: вибір з 4 значень: «🟢 Низький», «🟡 Середній», «🟠 Високий», «🔴 Терміново» — «Пріоритет»
- notebook: вибір записника, необов'язкове — «Записник», help: «Залиш порожнім — нотатка буде без записника.»
- tags: кілька тегів — «Теги», help: «Можна обрати кілька тегів.»
- group: вибір групи, необов'язкове — «Група (спільний доступ)»
- is_pinned: прапорець — «Закріпити нотатку», help: «Закріплені нотатки відображаються першими.»
Поля лише для показу (не в формі): created_at, updated_at, is_archived, автор (user).
Маршрути: notes_app:note_list, notes_app:note_create, notes_app:note_detail pk,
notes_app:note_edit pk, notes_app:note_delete pk.
```

!!! tip "Чому id=\"id_title\""
    Django генерує для поля `title` атрибут `id="id_title"`, а `{{ field.id_for_label }}` повертає саме цей рядок. Якщо дизайн одразу використовує такі `id`, `<label for>` і стилі для конкретного поля працюватимуть і після заміни на `{{ form.title }}`.

---

## 3. Промпти для сторінок { #prompts-design }

Кожен промпт нижче починається з рядка «[КОНТРАКТ DJANGO + МОДЕЛЬ]» — на його місце встав текст з [§ 2](#contract).

### 3.1 Каркас застосунку: base + dashboard

```text
[КОНТРАКТ DJANGO + МОДЕЛЬ]

Створи каркас вебзастосунку «Notes» для двох рівнів Django-шаблонів:
1) base.html: <head> з Bootstrap, navbar (логотип, пошук, меню користувача: «Профіль», «Вийти»),
   зона flash-повідомлень, основний вміст, footer.
2) dashboard-розкладка всередині base: ліворуч sidebar (Нотатки, Записники, Теги, Групи,
   Чат), зверху topbar з заголовком сторінки, праворуч вміст.
Познач коментарями місця для блоків шаблону:
<!-- block title -->, <!-- block topbar_title -->, <!-- block content -->, <!-- block extra_js -->.
Активний пункт sidebar підсвічений; на телефоні sidebar ховається в offcanvas.
Покажи сторінку з порожнім вмістом, щоб було видно лише каркас.
```

### 3.2 Список об'єктів

```text
[КОНТРАКТ DJANGO + МОДЕЛЬ]

Екран «Мої нотатки» всередині dashboard-розкладки.
- Заголовок і кнопка «Нова нотатка» (<!-- url: notes_app:note_create -->).
- Фільтри зверху: пошук за заголовком, вибір записника, вибір пріоритету — звичайна GET-форма.
- Сітка карток: 1 колонка на телефоні, 2 на планшеті, 3 на моніторі.
  Картка: title, перші 80 символів content, бейдж priority, назва записника, теги-бейджі,
  дата updated_at, іконка 📌 якщо is_pinned; кнопки «Відкрити», «Редагувати», «Видалити».
- Обгорни картку маркерами <!-- django:for note in notes --> … <!-- django:endfor -->.
- Покажи 6 карток з реалістичними українськими даними, а нижче окремо — порожній стан
  під маркером <!-- django:empty --> з кнопкою «Створити першу нотатку».
- Під сіткою — пагінація Bootstrap.
```

### 3.3 Сторінка одного об'єкта і підтвердження видалення

```text
[КОНТРАКТ DJANGO + МОДЕЛЬ]

Два екрани:
1) «Нотатка»: заголовок, бейджі (priority, записник, теги, група), повний content
   з переносами рядків, дати створення і зміни, кнопки «Редагувати» і «Видалити».
2) «Видалити нотатку?»: картка-попередження з назвою нотатки і двома кнопками.
   Видалення — лише POST-форма (method="post" + <!-- csrf_token -->), кнопка «Скасувати» — посилання.
```

### 3.4 Компоненти, які стануть `{% include %}`

```text
[КОНТРАКТ DJANGO + МОДЕЛЬ]

Окремим полотном зроби бібліотеку повторюваних компонентів, кожен у рамці з підписом
імені файлу шаблону:
- components/note_card.html — картка нотатки (як у списку);
- components/empty_state.html — іконка, текст, кнопка (текст і кнопка — параметри);
- components/pagination.html — пагінація з «Попередня / Наступна»;
- components/confirm_modal.html — модальне вікно підтвердження з POST-формою.
Над кожним компонентом коментарем перелічи змінні, які він очікує
(наприклад <!-- params: note -->).
```

### 3.5 Варіанти і перевірка адаптивності

```text
Дай 3 варіанти розкладки екрана «Мої нотатки»: сітка карток, компактна таблиця,
список з прев'ю. Дотримуйся того самого контракту. Під кожним варіантом
одним реченням напиши, коли він кращий.
```

```text
Покажи поточний екран на ширині 390px і 1400px поруч. Перелічи, що змінюється
між ними, і назви класи Bootstrap, які за це відповідають.
```

---

## 4. Промпти для форм { #prompts-forms }

Форма — місце, де дизайн найчастіше «ламає» Django: зайві поля, немає місця для помилок, вигадані типи полів. Тому для форм окремі промпти.

### 4.1 Форма створення / редагування

```text
[КОНТРАКТ DJANGO + МОДЕЛЬ]

Екран «Нова нотатка» / «Редагування нотатки» всередині dashboard-розкладки:
картка по центру (col-lg-8 col-xl-6), заголовок картки змінюється (<!-- var: title -->).
Поля — рівно поля NoteForm у тому самому порядку, з тими самими label і help text:
- title → <input type="text">, content → <textarea rows="8">,
- priority, notebook, group → <select class="form-select">,
- tags → <select multiple>, is_pinned → form-check з прапорцем.
Обов'язкові поля познач зірочкою.
Кнопки: «Зберегти» (submit) і «Скасувати» (посилання <!-- url: notes_app:note_list -->).
Намалюй три стани поруч:
1) порожня форма;
2) форма після невдалої відправки: title порожній (is-invalid + «Це поле обов'язкове.»),
   загальна помилка зверху в alert-danger;
3) сторінка списку після успішного збереження з alert-success «Нотатку створено».
```

### 4.2 Вхід і реєстрація

```text
[КОНТРАКТ DJANGO]

Два екрани без sidebar (лише base): «Вхід» і «Реєстрація».
Вхід: поля username («Ім'я користувача») і password («Пароль») — як у Django AuthenticationForm,
посилання «Забули пароль?» і «Зареєструватися».
Реєстрація: username, password1 («Пароль»), password2 («Підтвердження пароля») — як у UserCreationForm,
під password1 — help text зі списком вимог до пароля.
Для кожного екрана покажи стан з помилкою: для входу — загальна помилка в alert
(«Неправильне ім'я користувача або пароль»), для реєстрації — помилка під password2.
```

### 4.3 Фільтри і пошук (GET-форма)

```text
[КОНТРАКТ DJANGO + МОДЕЛЬ]

Панель фільтрів над списком нотаток: пошук q, записник, пріоритет, «лише закріплені».
Це GET-форма (method="get", без csrf), кнопки «Застосувати» і «Скинути».
Обрані значення фільтрів мають бути видні (selected / checked) — покажи стан,
де вибрано записник «Робота» і пріоритет «🟠 Високий».
```

!!! warning "Чого не просити в дизайні форми"
    Не проси «валідацію на JavaScript» чи «відправку без перезавантаження» як основний механізм. Перевірку даних робить Django-форма на сервері (`is_valid()`), а дизайн лише **показує** її результат: `is-invalid` і текст помилки.

---

## 5. Як забрати дизайн { #export }

Кнопка **Export** у правому верхньому куті проєкту. Для Django важливі три варіанти:

| Варіант | Що отримуєш | Коли брати |
|---|---|---|
| **Export as standalone HTML** | одна HTML-сторінка, що відкривається в браузері | показати замовнику; взяти розмітку однієї сторінки |
| **Download as .zip** | архів з файлами проєкту | кілька екранів, свої картинки й стилі |
| **Handoff to Claude Code** → **Send to local coding agent** або **Send to Claude Code Web** | Claude Code продовжує роботу з дизайну, а не з нуля чи скріншота | перенести дизайн одразу у твій Django-репозиторій |

Інші варіанти експорту (PDF, PPTX, Google Slides, надіслати в Canva, Vercel, v0 тощо) для Django-шаблонів не потрібні.

```mermaid
flowchart TD
    Q1{"Скільки екранів<br>переносиш?"}:::decision
    Q1 -- "один" --> H["Standalone HTML<br>+ промпти § 6 у чаті"]:::step
    Q1 -- "кілька" --> Q2{"Є Claude Code<br>і репозиторій?"}:::decision
    Q2 -- так --> CC["Handoff to Claude Code<br>Send to local coding agent"]:::success
    Q2 -- ні --> Z[".zip<br>+ ручне перенесення за чек-листом"]:::step

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

!!! note "Handoff і плани"
    Claude Code доступний не на всіх планах. Якщо його немає, бери standalone HTML або .zip і переносиш сам — промпти з [§ 6](#prompts-django) так само працюють у звичайному чаті з Claude, якщо прикласти до повідомлення HTML і свої файли (`forms.py`, `urls.py`, наявні шаблони).

---

## 6. Промпти для перенесення в Django { #prompts-django }

Ці промпти — для Claude Code після Handoff (він бачить твій репозиторій) або для чату, куди ти приклав HTML дизайну й потрібні файли проєкту. Дай **один промпт за раз** і перевіряй результат після кожного.

### 6.1 Розвідка: спершу прочитати проєкт

```text
Перш ніж змінювати файли, прочитай і коротко опиши:
- settings.py: TEMPLATES (DIRS, context_processors), INSTALLED_APPS (crispy_forms? django_bootstrap5?), STATIC_URL, MESSAGE_TAGS;
- templates/base.html і templates/layouts/dashboard.html: які {% block %} вже є;
- notes_app/urls.py: app_name і імена маршрутів;
- notes_app/forms.py: поля NoteForm, labels, help_texts, чи є FormHelper;
- notes_app/views.py: які змінні контексту передає кожен view (notes, form, note, title…).
Нічого не змінюй. Склади таблицю «екран дизайну → view → шаблон → змінні контексту».
```

### 6.2 Розрізати дизайн на шаблони

```text
Перенеси дизайн у Django Templates, не змінюючи моделей, views і urls:
- спільне (head, navbar, flash-повідомлення, footer) → оновлений templates/base.html,
  збережи наявні блоки: title, extra_css, body, content, extra_js;
- sidebar і topbar → templates/layouts/dashboard.html (блоки body, topbar_title, content);
- кожен компонент з бібліотеки дизайну → templates/components/<ім'я>.html,
  параметри — через {% include "components/…" with … %};
- кожен екран → notes_app/templates/notes_app/<сторінка>.html з {% extends "layouts/dashboard.html" %}
  і лише {% block content %} / {% block topbar_title %}.
Маркери з дизайну заміни так:
<!-- django:for … --> → {% for … %}, <!-- django:empty --> → {% empty %},
<!-- url: name pk=… --> → {% url 'name' … %}, <!-- csrf_token --> → {% csrf_token %},
<!-- block x --> → {% block x %}{% endblock %}.
Тестові дані з дизайну заміни на змінні контексту з таблиці розвідки.
Покажи diff кожного файлу.
```

### 6.3 Статика

```text
Перенеси власний CSS і картинки з дизайну:
- CSS з <style> → static/css/app.css, підключи в base.html через {% load static %} і
  <link rel="stylesheet" href="{% static 'css/app.css' %}"> у block extra_css або одразу після Bootstrap;
- картинки й іконки → static/img/, усі src через {% static %};
- Bootstrap і Bootstrap Icons залиш з CDN тієї самої версії, що вже є в base.html — не додавай другу копію.
Перелічи стилі, які дублюють класи Bootstrap, і заміни їх класами.
```

### 6.4 Форма: дизайн → Django-форма

```text
Перенеси дизайн форми нотатки в Django. Поля, labels і help_texts уже є в NoteForm — не дублюй їх у HTML.
Варіант, який використовуємо в проєкті: [crispy | цикл по полях | django-bootstrap5].
- crispy: опиши структуру дизайну в NoteForm.helper.layout (Row, Column, Field, Submit),
  шаблон — {% crispy form %};
- цикл по полях: {% for field in form %} з label, {{ field }}, field.errors (invalid-feedback d-block),
  field.help_text (form-text); класи form-control / form-select / form-check-input додай
  через widgets у Meta або в __init__ форми;
- загальні помилки: {{ form.non_field_errors }} в alert-danger над полями.
Обов'язково: method="post", {% csrf_token %}, novalidate не додавай без потреби.
Нічого не змінюй у валідації (clean_*, is_valid) і у views.
```

### 6.5 Flash-повідомлення

```text
Заміни статичні alert з дизайну на Django messages:
{% if messages %}{% for message in messages %} … class="alert alert-{{ message.tags }} alert-dismissible" … {% endfor %}{% endif %}.
Перевір MESSAGE_TAGS у settings.py: рівень error має давати клас danger.
```

### 6.6 Перевірка після перенесення

```text
Перевір результат і звітуй, що реально запущено:
- python manage.py check;
- тести шаблонів і views (notes_app.tests.test_views, notes_app.tests.test_forms);
- відкрий кожну сторінку: список (з нотатками і порожній), створення (порожня форма і з помилкою),
  деталі, видалення — без TemplateSyntaxError і NoReverseMatch;
- знайди в шаблонах: жорстко вписані тестові дані, href="#", |safe на даних користувача,
  POST-форми без {% csrf_token %}, поля без label.
Для кожної знахідки — файл і рядок.
```

---

## 7. Форма після дизайну: три способи в коді { #forms-code }

Дизайн показав, **як** має виглядати форма. Як її рендерити в Django — рішення проєкту. Ось одна й та сама форма трьома способами.

```mermaid
flowchart TD
    subgraph T1["Дизайн"]
        direction LR
        D1["input#id_title<br>+ is-invalid"]:::step --> D2["invalid-feedback<br>«Це поле обов'язкове.»"]:::warning
    end
    subgraph T2["Django обробляє POST"]
        direction LR
        V1["NoteForm(request.POST)"]:::step --> V2{"is_valid()"}:::decision --> V3["form.errors<br>title: обов'язкове"]:::error
    end
    subgraph T3["Шаблон показує результат"]
        direction LR
        R1["field.errors<br>не порожні"]:::warning --> R2["клас is-invalid<br>+ текст помилки"]:::success
    end
    T1 --> T2 --> T3

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

### 7.1 Цикл по полях (повний контроль над розміткою)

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

Класи Bootstrap для самих `<input>` додаються у формі, а не в шаблоні:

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

Червону рамку `is-invalid` на самому полі можна додати в `__init__` форми після валідації або взяти готовий рендер з `django-bootstrap5` (`{% bootstrap_form form %}`) чи crispy — вони роблять це самі.

### 7.2 crispy-forms (так зроблено в Notes Chat App)

У проєкті `NoteForm` має `FormHelper` і `Layout`, а `note_form.html` містить лише `{% crispy form %}` у картці. Дизайн у цьому випадку переноситься **в Python**: ряди й колонки з макета стають `Row` / `Column` у `helper.layout`, кнопки — `Submit`. Детально — розділ [Crispy Forms](../04_forms_and_validation/crispy_forms_full.md).

### 7.3 `{{ form.as_div }}` (швидкий прототип)

`{{ form.as_div }}` рендерить усі поля одним рядком шаблону. Bootstrap-класи тоді задаються лише через `widgets`, а помилки виглядають «за замовчуванням Django». Підходить, щоб швидко перевірити, що форма працює, перш ніж переносити дизайн.

| Спосіб | Розмітка де | Помилки | Коли |
|---|---|---|---|
| Цикл по полях | шаблон | як у дизайні, руками | нестандартний дизайн форми |
| crispy / django-bootstrap5 | Python / тег | автоматично | стандартні форми Bootstrap |
| `as_div` | Django | стандартні | прототип |

---

## 8. Чек-лист перевірки { #review }

Згенерований код — **чернетка**. Перш ніж комітити, пройди список:

| Що перевірити | Як |
|---|---|
| Кожна `POST`-форма має `{% csrf_token %}` | пошук `method="post"` у шаблонах |
| Немає фільтра `safe` і `{% autoescape off %}` на даних користувача | пошук `safe` у шаблонах |
| Немає жорстко вписаних тестових даних | пошук прикладів з дизайну («Купити молоко», дати) |
| Немає `href="#"` і `.html`-посилань | пошук `href="#"`, `.html"` |
| Поля форми — з `NoteForm`, а не вписані руками | у шаблоні форми немає `<input name="title">` |
| Видалення — лише `POST` | кнопка видалення в `<form method="post">` |
| Одна версія Bootstrap | один `<link>` Bootstrap у `base.html` |
| Кожне поле має `label`, кнопки-іконки — `aria-label` | огляд шаблонів |
| Сторінки відкриваються без `NoReverseMatch` / `TemplateSyntaxError` | `python manage.py check` + відкрити кожну сторінку |
| Тести проходять | команда тестів з README проєкту |

---

## 9. Типові помилки { #mistakes }

| Помилка | Наслідок | Як правильно |
|---|---|---|
| Промпт без моделі даних | у дизайні вигадані поля, яких немає в базі | завжди додавай блок «МОДЕЛЬ» з реальними полями |
| Промпт без контракту | React, Tailwind, свій CSS — важко перенести | контракт Django з [§ 2](#contract) у кожному промпті |
| Перенести «все одним промптом» | величезний diff, який неможливо перевірити | розвідка → шаблони → статика → форма → messages → перевірка |
| Валідація лише в JS з дизайну | дані без перевірки на сервері | `is_valid()` у формі, дизайн лише показує помилки |
| Дублювати поля форми в HTML | зміна поля в `forms.py` не доходить до шаблону | рендер полів з `form` (цикл, crispy) |
| Дизайн лише на 1400px | на телефоні все розлазиться | промпт 3.5: перевірка 390px і 1400px |
| Довгі ітерації дрібними повідомленнями | вичерпується спільний ліміт використання | один повний промпт, правки — коментарями по елементах |

---

## 10. Практика { #practice }

**Повний цикл на одній сторінці (1–2 години):**

1. Відкрий Claude → **Output → Design** (або вкладка Artifacts → шаблон Design).
2. Склади контракт ([§ 2](#contract)) і блок «МОДЕЛЬ» зі своїх `forms.py` і `urls.py`.
3. Промпт 4.1: форма нотатки у трьох станах. Попроси 2 варіанти, обери один.
4. Виправ деталі inline-коментарями (наприклад, «label над полем, а не ліворуч»).
5. Export → standalone HTML (або Handoff to Claude Code, якщо є).
6. Промпти 6.1 → 6.4 → 6.5 → 6.6 по одному, перевіряючи diff після кожного.
7. Перевір чек-лист з [§ 8](#review) і зроби скріншоти: порожня форма, форма з помилкою, список після збереження.

**Самоперевірка:**

1. Навіщо в контракті вимога `id="id_<ім'я_поля>"`?
2. Чому маркер `<!-- django:for … -->` кращий, ніж прохання «намалюй 6 карток»?
3. Де мають жити Bootstrap-класи для `<input>` при рендері циклом по полях?
4. Який варіант експорту обрати для перенесення п'яти екранів у репозиторій?

??? success "Відповіді"

    1. Django генерує саме такі `id` (`field.id_for_label`), тож `<label for>` і стилі з дизайну працюють після заміни на `{{ field }}`.
    2. Маркер показує, яка частина повторюється, — при перенесенні вона стає одним блоком у `{% for %}`, а не шістьма копіями.
    3. У `widgets` (або `__init__`) форми — шаблон лише виводить `{{ field }}`.
    4. Handoff to Claude Code → Send to local coding agent (або .zip, якщо Claude Code немає).

---

## Джерела

- Anthropic Help Center: [Get started with Claude Design](https://support.claude.com/en/articles/14604416-get-started-with-claude-design), [Set up your design system in Claude Design](https://support.claude.com/en/articles/14604397-set-up-your-design-system-in-claude-design), [Move from standalone Claude Design to Claude](https://support.claude.com/en/articles/17440474), [What are artifacts and how do I use them?](https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them)
- Django: [Working with forms — rendering fields manually](https://docs.djangoproject.com/en/5.2/topics/forms/#rendering-fields-manually), [The messages framework](https://docs.djangoproject.com/en/5.2/ref/contrib/messages/), [CSRF protection](https://docs.djangoproject.com/en/5.2/ref/csrf/), [Managing static files](https://docs.djangoproject.com/en/5.2/howto/static-files/)
- [Bootstrap 5.3 — Forms: validation](https://getbootstrap.com/docs/5.3/forms/validation/), [django-crispy-forms](https://django-crispy-forms.readthedocs.io/), [django-bootstrap5](https://django-bootstrap5.readthedocs.io/)

---

**Далі →** [Частина VI. Архітектура застосунку](../06_application_architecture/README.md) — інтерфейс готовий, і застосунок росте: крім нотаток з'являються справи й список покупок для мами, а views розпухають від запитів і логіки. Далі Дмитро розкладає код по шарах.
