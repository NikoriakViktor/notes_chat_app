---
title: "Figma для Django: від макета до шаблону, безкоштовні UI-набори"
description: "Backend-розробнику не обов'язково малювати з нуля: візьми готовий набір на Bootstrap або Tailwind чи зроби швидкий ескіз у Figma або Penpot."
---

# Figma для Django: від макета до шаблону, безкоштовні UI-набори

**Коротко.** Backend-розробнику не обов'язково малювати з нуля: візьми готовий набір на Bootstrap або Tailwind чи зроби швидкий ескіз у Figma або Penpot. Потім повтори його в HTML, розбий на `base.html` і частини та підстав дані з view.

**Що вже є.** Ти знаєш принципи інтерфейсу й умієш верстати з Bootstrap. Тепер — як не починати з чистого аркуша: макет у Figma чи готовий UI-набір і шлях від нього до Django-шаблону.

> Цей розділ — для backend-розробника, якому треба, щоб сторінка **виглядала пристойно**, але який не хоче ставати фронтенд-дизайнером.
> Ми не вчимо «малювати». Ми вчимо **шлях**: ідея → макет → готовий HTML з Bootstrap або Tailwind → Django Templates з даними з бази.
> Живі вікна нижче — справжні Bootstrap 5.3 і Tailwind CSS 4 з CDN: міняй параметри та HTML і дивись результат.

**Проєкт для практики:** Notes Chat App — шаблони `templates/base.html`, `templates/layouts/dashboard.html`, `templates/components/*.html` і сторінки `notes_app/templates/notes_app/`. Як ці шаблони збираються — у розділах [Bootstrap 5](bootstrap_5_full.md) і [Advanced Templates](advanced_templates_full.md).

**Маршрут розділу:**

| § | Питання | Що зрозумієш |
|---|---------|--------------|
| [0](#why) | Навіщо backend-розробнику макет? | хто відповідає за дані, структуру і вигляд |
| [1](#one-button) | Bootstrap чи Tailwind? | одна кнопка — два підходи, живий конструктор |
| [2](#tools-map) | Які бувають інструменти? | 5 категорій: від Figma до AI-генераторів |
| [3](#free) | Що з цього безкоштовне? | безкоштовний стек без жодної оплати |
| [4](#figma) | Як працювати у Figma? | фрейм, Auto Layout, сітка, компоненти, передача в код |
| [5](#penpot) | А без обмежень Figma? | Penpot — відкритий аналог з вкладкою Code |
| [6](#to-django) | Як макет стає Django-шаблоном? | алгоритм розрізання на `base.html`, `include`, `{% for %}` |
| [7](#export) | Що робити з експортом конструктора? | чек-лист «HTML з конструктора → Django» |
| [8](#mistakes) | Типові помилки | чого не робити |
| [9](#practice) | Практика | завдання на один вечір |

---

## 0. Навіщо backend-розробнику макет { #why }

### Проблема: «працює, але страшне»

Модель є, view повертає `Note.objects.all()`, форма зберігає дані. Але сторінка — білий лист з Times New Roman. Ти відкриваєш порожній `note_list.html` і не знаєш, **з чого почати**: яка ширина, куди кнопку, які кольори.

Наївне рішення — одразу писати HTML і «підкручувати» класи, доки не стане гарно. Результат:

- кожна сторінка виглядає трохи по-різному (відступи 12px тут, 20px там);
- розмітка картки скопійована в п'ять шаблонів, і правка в одному не доходить до інших;
- години йдуть на те, щоб «посунути кнопку на 4 пікселі».

### Рішення: спершу вирішити, як має виглядати, потім кодувати

Дизайнери роблять це завжди: спершу **макет** (картинка сторінки, де вже вирішено, що де стоїть), потім код. Для backend-розробника макетом може бути:

1. **готовий UI-набір** (Tabler, AdminLTE, приклади Bootstrap) — макет уже хтось намалював і зверстав;
2. **швидкий ескіз у Figma або Penpot** — 20 хвилин коробок без краси;
3. **AI-генератор** — текстовий опис → чернетка HTML.

Хто що робить у готовому застосунку:

```mermaid
flowchart TD
    M["Макет<br>Figma · Penpot · UI-набір"]:::warning --> H["HTML + класи<br>Bootstrap або Tailwind"]:::step
    H --> T["Django Templates<br>base.html · include · block"]:::step
    V["View + ORM<br>які дані показати"]:::decision --> T
    T --> B["Браузер<br>розкладає і малює сторінку"]:::success

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

!!! tip "Головне речення розділу"
    **Django відповідає за дані, HTML — за структуру, Bootstrap або Tailwind — за вигляд, а макет — за рішення «як має виглядати», прийняте до коду.**
    Макет не потрапляє в проєкт. У проєкт потрапляє HTML, який з нього зроблено.

---

## 1. Одна кнопка — два підходи { #one-button }

CSS-фреймворк — це готовий CSS-файл, у якому вже описані класи. Різниця між Bootstrap і Tailwind — **яка одиниця** в тебе в руках.

```html
<!-- голий HTML: браузер малює системну сіру кнопку -->
<button>Зберегти</button>

<!-- Bootstrap: один клас = готовий компонент -->
<button class="btn btn-primary">Зберегти</button>

<!-- Tailwind: кнопку збирають з дрібних утиліт -->
<button class="bg-blue-600 text-white px-4 py-2 rounded-lg">Зберегти</button>
```

- **Bootstrap** схожий на LEGO з великими готовими деталями: `btn`, `card`, `navbar`, `modal`. Назвав деталь — отримав оформлення.
- **Tailwind** — це LEGO з дрібних цеглинок: колір фону, відступ, заокруглення окремо. Більше свободи, більше класів.

Конструктор: обери фреймворк, колір, розмір — і дивись, як змінюється і вигляд, і HTML.

<div class="ui-lab" data-mode="button"></div>

Той самий компонент у двох фреймворках поруч. Відкрий «HTML прикладу» і порівняй довжину класів:

<div class="ui-lab" data-mode="compare" data-preset="card"></div>

<div class="ui-lab" data-mode="compare" data-preset="form"></div>

### Що обрати для Django-проєкту

| Питання | Bootstrap 5 | Tailwind CSS |
|---|---|---|
| Як підключити | один `<link>` з CDN у `base.html` | для продакшну потрібна збірка (Tailwind CLI або `django-tailwind`); CDN-скрипт — лише для прототипів |
| Готові компоненти | так: navbar, card, modal, alert, форми | ні; беруться з наборів (Flowbite, DaisyUI, Preline, HyperUI) |
| Форми Django | `django-bootstrap5`, `crispy-bootstrap5` | `crispy-tailwind` або ручна розмітка |
| JS-поведінка (меню, модальні вікна) | вбудований `bootstrap.bundle.min.js` | свій JS або бібліотека набору |
| Кастомний «неповторний» дизайн | потребує перевизначень | природний підхід |

```mermaid
flowchart TD
    Q1{"Головне — backend,<br>дизайн «щоб було охайно»?"}:::decision
    Q1 -- так --> BS["Bootstrap 5<br>+ готовий набір (Tabler, AdminLTE)"]:::success
    Q1 -- ні --> Q2{"Є дизайн-макет<br>з власним стилем?"}:::decision
    Q2 -- так --> TW["Tailwind CSS<br>+ збірка в проєкті"]:::success
    Q2 -- ні --> Q3{"Готовий налаштувати<br>збірку CSS?"}:::decision
    Q3 -- так --> TWK["Tailwind + DaisyUI / Flowbite"]:::step
    Q3 -- ні --> BS

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

Notes Chat App використовує Bootstrap 5.3 з CDN (див. `templates/base.html`), тому далі приклади — на Bootstrap; для Tailwind алгоритм той самий.

---

## 2. Карта інструментів { #tools-map }

Інструментів сотні, але всі вони потрапляють в одну з п'яти категорій. Важливо розуміти **категорію**: вона каже, що ти отримаєш на виході.

```mermaid
flowchart TD
    G["Як отримати інтерфейс"]:::warning
    G --> D["Дизайн-редактори<br>Figma · Penpot"]:::step
    G --> C["Візуальні конструктори<br>Bootstrap Studio · Pinegrow · Windframe"]:::step
    G --> K["Готові UI-набори<br>Tabler · AdminLTE · Flowbite · DaisyUI"]:::step
    G --> P["Пісочниці<br>CodePen · Codeply · Tailwind Play"]:::step
    G --> A["AI-генератори<br>Claude Design · Stitch · v0"]:::step
    D --> D1["макет-картинка<br>код пишеш сам"]:::decision
    C --> C1["HTML + CSS<br>мишкою"]:::decision
    K --> K1["готовий HTML<br>копіюєш і адаптуєш"]:::success
    P --> P1["експеримент з кодом<br>миттєвий результат"]:::decision
    A --> A1["чернетка коду<br>обов'язково перевіряти"]:::decision

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

### 2.1 Дизайн-редактори — малюємо макет

| Інструмент | Ціна | Що дає |
|---|---|---|
| [Figma](https://www.figma.com/) | безкоштовний план Starter; освітній план для підтверджених студентів і викладачів | професійний стандарт: фрейми, Auto Layout, компоненти, спільнота з тисячами безкоштовних UI-наборів |
| [Penpot](https://penpot.app/) | безкоштовний, open source, можна розгорнути у себе | те саме коло задач; вкладка **Inspect → Code** показує CSS і HTML без доплати |

Детально — [§ 4](#figma) і [§ 5](#penpot).

### 2.2 Візуальні конструктори — HTML мишкою

| Інструмент | Фреймворк | Ціна | Коли брати |
|---|---|---|---|
| [Bootstrap Studio](https://bootstrapstudio.io/) | Bootstrap | платна ліцензія; входить до [GitHub Student Developer Pack](https://education.github.com/pack) | зібрати сторінку з компонентів і бачити дерево HTML |
| [Pinegrow](https://pinegrow.com/) | Bootstrap, Tailwind | платний, є пробний період | візуально редагувати **вже наявні** HTML-файли |
| [bootstrap.build](https://bootstrap.build/) | Bootstrap | безкоштовний | налаштувати тему (кольори, шрифти) і шаблони |
| [Windframe](https://windframe.dev/) | Tailwind | безкоштовний старт, розширені можливості платні | Tailwind-сторінки з блоків, імпорт HTML |
| [Shuffle](https://shuffle.dev/) | Bootstrap, Tailwind | безкоштовний старт, повні можливості платні | сторінки з готових UI-блоків |
| [Windbase](https://windbase.dev/) | Tailwind (+ DaisyUI, Flowbite) | open source | компоненти drag-and-drop, експорт HTML |
| [GrapesJS](https://grapesjs.com/) | будь-який | open source ядро | конструктор, який можна **вбудувати у власний Django-застосунок** (наприклад, редактор лендингів для адміністратора) |

### 2.3 Готові UI-набори — найшвидший шлях

Тут нічого не треба малювати: сторінки вже зверстані, ти копіюєш HTML і підставляєш дані Django.

| Набір | Фреймворк | Ліцензія | Що всередині |
|---|---|---|---|
| [Bootstrap Examples](https://getbootstrap.com/docs/5.3/examples/) | Bootstrap | MIT | офіційні приклади: dashboard, sign-in, checkout, album, blog |
| [Tabler](https://tabler.io/) | Bootstrap 5 | MIT | dashboard, таблиці, форми, сторінки входу, іконки |
| [AdminLTE](https://adminlte.io/) | Bootstrap 5 | MIT | класична адмін-панель із sidebar |
| [Bootswatch](https://bootswatch.com/) | Bootstrap | MIT | безкоштовні теми: заміни один `<link>` — і весь сайт інший |
| [Flowbite](https://flowbite.com/) | Tailwind | MIT (базові компоненти) | компоненти і сторінки, є платні блоки |
| [Preline UI](https://preline.co/) | Tailwind | безкоштовні компоненти + платні Pro | сучасні інтерфейси з інтерактивністю |
| [DaisyUI](https://daisyui.com/) | Tailwind | MIT | короткі класи-компоненти (`btn`, `card`) поверх Tailwind і готові теми |
| [HyperUI](https://www.hyperui.dev/) | Tailwind | MIT | HTML-блоки для копіювання |

!!! note "Перевір ліцензію"
    Ціни й умови інструментів змінюються. Перед використанням у реальному проєкті відкрий сторінку ліцензії: MIT дозволяє комерційне використання, а «free» в конструкторах часто означає «безкоштовно з обмеженнями експорту».

### 2.4 Пісочниці — пишеш код, бачиш результат

- [CodePen](https://codepen.io/pen/) — HTML/CSS/JS у трьох вікнах, у налаштуваннях пера підключаєш Bootstrap з CDN;
- [Codeply](https://www.codeply.com/) — пісочниця з готовими шаблонами Bootstrap і Tailwind;
- [Tailwind Play](https://play.tailwindcss.com/) — офіційна пісочниця Tailwind з підказками класів.

Пісочниця — найкраще місце, щоб «помацати» компонент з документації, перш ніж нести його в шаблон.

### 2.5 AI-генератори — чернетка за описом

**Claude Design** (у Claude: **Output → Design** або вкладка Artifacts → шаблон Design; доступний і на плані Free) малює інтерфейс на полотні за описом у чаті й експортує HTML або передає дизайн у Claude Code. Як писати промпти так, щоб результат одразу лягав у Django-шаблони й форми, — окремий розділ [Claude Design → Django](claude_design_django_full.md).

[Google Stitch](https://stitch.withgoogle.com/), [v0](https://v0.app/), Figma Make також генерують інтерфейс за текстовим описом. v0 орієнтований на React і Tailwind, тож для Django Templates результат доведеться переписати: прибрати JSX, `className` → `class`, компоненти → `{% include %}`.

!!! warning "AI дає чернетку, а не шаблон"
    Згенерований код часто має вигадані класи, неіснуючі іконки, форми без `{% csrf_token %}` і жорстко вписані дані. Сприймай його як макет: структуру береш, код перевіряєш рядок за рядком.

---

## 3. Безкоштовний стек { #free }

Повний шлях від ідеї до сторінки можна пройти без жодної оплати:

| Етап | Безкоштовний інструмент | Результат |
|---|---|---|
| Ескіз сторінки | Figma Starter або Penpot | фрейм з коробками: шапка, sidebar, сітка карток |
| Дизайн за описом | Claude Design (план Free) з «контрактом Django» | екрани й форми, готові до перенесення в шаблони ([розділ](claude_design_django_full.md)) |
| Готові деталі | Bootstrap Examples, Tabler, Bootswatch | HTML, який уже працює на будь-якому екрані |
| Експеримент з компонентом | CodePen, Codeply, Tailwind Play | перевірений шматок HTML |
| Перенесення в Django | твій редактор коду | `base.html`, `components/*.html`, сторінки з `{% for %}` |
| Перевірка на телефоні | DevTools браузера (режим пристрою) | сторінка на 390px і 1400px |

---

## 4. Figma для backend-розробника { #figma }

Figma — редактор інтерфейсів у браузері (є і програма для Windows/macOS). Тобі не потрібні всі її можливості. Потрібні п'ять понять — і кожне має **прямий відповідник у коді**.

### 4.1 Словник: Figma → CSS/Bootstrap → Django

| Figma | Що це | У коді | У Django |
|---|---|---|---|
| **Frame** (`F`) | прямокутна область — «екран» або «коробка» | `<div>`, `<section>`, `<body>` | шаблон сторінки або блок |
| **Layout grid** | сітка колонок поверх фрейму | `container → row → col-*` | `base.html` з `container` |
| **Auto Layout** (`Shift`+`A`) | елементи стають у ряд або стовпчик з відступом | `display: flex`, `gap`; у Bootstrap `d-flex gap-3`, `row g-3` | — |
| **Component** (`Ctrl`+`Alt`+`K`) | повторюваний елемент: змінив оригінал — змінились копії | один клас або шматок HTML | `{% include "components/note_card.html" %}` |
| **Variants** | стани компонента: primary/danger, small/large | модифікатори `btn-primary`, `btn-sm` | параметр `{% include ... with level="danger" %}` |
| **Styles / Variables** | збережені кольори, шрифти, відступи | CSS-змінні; у Bootstrap `--bs-primary` | один файл `static/css/theme.css` |
| **Prototype** | клікабельні переходи між фреймами | посилання | `{% url 'notes_app:note_detail' note.pk %}` |

### 4.2 Перший макет за 20 хвилин

1. **Акаунт.** Зареєструйся на figma.com — план Starter безкоштовний. Студенти й викладачі можуть подати заявку на освітній план (Figma for Education). У Starter є обмеження (кількість файлів у командних проєктах, історія версій, немає Dev Mode), але для навчального макета їх не відчуєш.
2. **Файл.** «New design file». Назви файл так само, як проєкт: `Notes — макет`.
3. **Фрейм сторінки.** Натисни `F`, справа обери пресет `Desktop` (1440 px). Поруч — ще один фрейм `iPhone` (390 px): одразу думаєш про телефон.
4. **Сітка Bootstrap.** Виділи фрейм → панель **Layout grid** → `+` → тип `Columns`, `Count: 12`, `Gutter: 24`, `Margin` під ширину `container` (для 1440 px контейнер Bootstrap має 1320 px, тобто поля по 60 px). Тепер коробки лягають на ті самі 12 колонок, що й `col-*`.
5. **Коробки замість краси.** Прямокутники (`R`) і текст (`T`): шапка, sidebar, заголовок, три картки. Сірі прямокутники — нормально. Це wireframe.
6. **Auto Layout.** Виділи три картки → `Shift`+`A`. Тепер це ряд з однаковим відступом — те саме, що `row g-3` у Bootstrap. Зміни `gap` на 24 — це `g-4`.
7. **Компонент картки.** Виділи одну картку → `Ctrl`+`Alt`+`K` (на Mac `⌘`+`⌥`+`K`). Інші картки зроби копіями компонента (`Alt` + перетягування). Тепер у тебе одна «картка», як буде один `components/note_card.html`.
8. **Готовий UI-набір замість малювання.** Відкрий **Community** у Figma і знайди «Bootstrap 5 UI kit» або «Tailwind UI kit». Натисни «Open in Figma» — набір скопіюється в твої файли, і кнопки/форми/navbar уже намальовані за правилами фреймворку.
9. **Прототип.** Вкладка **Prototype**: протягни стрілку від картки до фрейму «Деталі нотатки». Кнопка ▶ покаже клікабельну модель — зручно узгодити з замовником, **до** написання views.

```mermaid
flowchart TD
    subgraph S1["Фрейм Desktop 1440"]
        direction LR
        F1["Layout grid<br>12 колонок, gutter 24"]:::step --> F2["Коробки<br>шапка · sidebar · картки"]:::step
    end
    subgraph S2["Auto Layout + компонент"]
        direction LR
        A1["3 картки → Shift+A<br>ряд з gap 24"]:::warning --> A2["Ctrl+Alt+K<br>компонент «Картка»"]:::step
    end
    subgraph S3["Передача в код"]
        direction LR
        C1["row g-4<br>col-md-4"]:::success --> C2["components/<br>note_card.html"]:::success
    end
    S1 --> S2 --> S3

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

### 4.3 Як читати макет, коли пишеш код

Виділи будь-який елемент — права панель покаже **розміри, відступи, колір (HEX), шрифт, заокруглення**. Цього досить, щоб обрати класи:

| Бачиш у Figma | Пишеш у Bootstrap |
|---|---|
| ширина 4 з 12 колонок | `col-md-4` |
| Auto Layout, horizontal, gap 16 | `d-flex gap-3` (`gap-3` = 1rem = 16 px) |
| padding 24 з усіх боків | `p-4` |
| corner radius 8 | `rounded-2` |
| тінь | `shadow-sm` |
| колір `#0D6EFD` | `btn-primary`, `text-primary` |
| текст 14 px сірий | `small text-muted` (або `text-body-secondary`) |

!!! note "Dev Mode — платний"
    **Dev Mode** у Figma (режим для розробника з готовими фрагментами CSS і порівнянням версій) доступний лише на платних планах. На Starter ти бачиш властивості в правій панелі й переносиш їх у класи вручну — для Bootstrap це навіть краще, бо ти пишеш `p-4`, а не `padding: 24px`. Якщо потрібен безкоштовний «код з макета» — див. [Penpot](#penpot).

### 4.4 Експорт картинок

Іконки й ілюстрації: виділи елемент → панель **Export** → формат `SVG` (іконки, логотипи) або `PNG`/`WebP` (фото, `2x` для чітких екранів). Файли кладеш у `static/img/` і підключаєш через `{% static %}`:

```django
{% load static %}
<img src="{% static 'img/logo.svg' %}" alt="Notes" height="32">
```

---

## 5. Penpot — безкоштовна альтернатива { #penpot }

[Penpot](https://penpot.app/) — відкритий (open source) редактор інтерфейсів у браузері. Працює з тими ж поняттями: **Board** (= фрейм), **Flex Layout** і **Grid Layout** (= Auto Layout, але прямо на CSS flexbox і grid), **Components**.

Чим він корисний backend-розробнику:

- **безкоштовно і без лімітів файлів**; можна розгорнути на власному сервері (Docker);
- вкладка **Inspect → Code** показує CSS і HTML/SVG виділеного елемента — те, що у Figma доступне в платному Dev Mode;
- макети зберігаються у відкритих форматах, без прив'язки до одного сервісу.

Порядок роботи той самий, що в [§ 4.2](#figma): Board 1440 → сітка 12 колонок → коробки → Flex Layout → компоненти → Inspect для перевірки відступів.

!!! tip "CSS з Inspect — довідка, а не готовий файл"
    Penpot покаже `display: flex; gap: 24px; padding: 24px`. У Bootstrap-проєкті ти **не копіюєш** цей CSS, а перекладаєш його в класи: `d-flex gap-4 p-4`. Свій CSS-файл — лише для того, чого в Bootstrap немає.

---

## 6. Від макета до Django Templates { #to-django }

Макет готовий (свій або з UI-набору). Тепер — найважливіша для backend-розробника частина: перетворити **одну статичну сторінку** на **систему шаблонів**.

### 6.1 Алгоритм: різати на шматки

1. **Що повторюється на кожній сторінці?** `<head>`, підключення CSS/JS, navbar, повідомлення, footer → `templates/base.html`.
2. **Що повторюється на групі сторінок?** sidebar дашборду → `templates/layouts/dashboard.html` (`{% extends "base.html" %}`).
3. **Що повторюється всередині сторінки?** картка, порожній стан, пагінація → `templates/components/*.html` через `{% include %}`.
4. **Що унікальне?** вміст конкретної сторінки → `{% block content %}` у `notes_app/templates/notes_app/note_list.html`.
5. **Де статичні дані?** «Купити молоко» в макеті → `{{ note.title }}`; три однакові картки → одна в `{% for %}`; «Нотаток немає» → `{% empty %}`.
6. **Де посилання і файли?** `href="detail.html"` → `{% url %}`, `src="img/logo.svg"` → `{% static %}`.
7. **Де форми?** ручні `<input>` → `{{ form }}`, `django-bootstrap5` або `{% crispy form %}`; у кожній `POST`-формі `{% csrf_token %}`.

```mermaid
flowchart TD
    subgraph P1["Статичний HTML з макета"]
        direction LR
        H1["head + navbar + footer"]:::step --> H2["sidebar"]:::step --> H3["3 однакові картки<br>«Купити молоко»"]:::warning
    end
    subgraph P2["Розрізали на шаблони"]
        direction LR
        B1["base.html"]:::success --> B2["layouts/dashboard.html"]:::success --> B3["note_list.html<br>block content"]:::success
    end
    subgraph P3["Підставили дані"]
        direction LR
        D1["for note in notes"]:::decision --> D2["include components/<br>картка з note"]:::success --> D3["empty →<br>components/empty_state.html"]:::step
    end
    P1 --> P2 --> P3

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

Структура, яку ти отримуєш (саме так зроблено в Notes Chat App):

```text
templates/
├── base.html                  ← head, navbar, messages, підключення Bootstrap
├── layouts/
│   └── dashboard.html         ← sidebar + {% block content %}
└── components/
    ├── empty_state.html       ← «тут поки порожньо»
    ├── pagination.html
    └── confirm_modal.html
notes_app/templates/notes_app/
├── note_list.html             ← {% extends "layouts/dashboard.html" %}
├── note_detail.html
└── note_form.html
```

### 6.2 Приклад: картка з макета → шаблон

Було — статичний HTML, скопійований з UI-набору або експортований з конструктора:

```html
<div class="row row-cols-1 row-cols-md-3 g-4">
  <div class="col">
    <div class="card h-100 shadow-sm">
      <div class="card-body">
        <h5 class="card-title">Купити молоко</h5>
        <p class="card-text text-muted small">2 л, нежирне</p>
        <a href="note.html" class="btn btn-sm btn-outline-primary">Відкрити</a>
      </div>
    </div>
  </div>
  <!-- ще дві такі самі картки -->
</div>
```

Стало — шаблон з даними з бази (класи Bootstrap **не змінились**, змінились лише дані):

```django
<div class="row row-cols-1 row-cols-md-3 g-4">
  {% for note in notes %}
    <div class="col">
      <div class="card h-100 shadow-sm">
        <div class="card-body">
          <h5 class="card-title">{{ note.title }}</h5>
          <p class="card-text text-muted small">{{ note.content|truncatechars:80 }}</p>
          <a href="{% url 'notes_app:note_detail' note.pk %}" class="btn btn-sm btn-outline-primary">Відкрити</a>
        </div>
      </div>
    </div>
  {% empty %}
    {% include "components/empty_state.html" %}
  {% endfor %}
</div>
```

!!! warning "Перевір імена в своєму проєкті"
    Назви полів (`title`, `content`), URL-імен (`notes_app:note_detail`) і контекстних змінних (`notes`) — з твоїх `models.py`, `urls.py` і view. Відкрий їх і звір, перш ніж вставляти шаблон.

### 6.3 Приклад: таблиця з UI-набору → `{% for %}`

Tabler чи AdminLTE дають гарну таблицю. Django дає список об'єктів. Зшиваємо:

<div class="ui-lab" data-mode="compare" data-preset="table"></div>

```django
<table class="table table-striped table-hover">
  <thead>
    <tr><th>Назва</th><th>Записник</th></tr>
  </thead>
  <tbody>
    {% for note in notes %}
      <tr>
        <td><a href="{% url 'notes_app:note_detail' note.pk %}">{{ note.title }}</a></td>
        <td>{{ note.notebook.title|default:"—" }}</td>
      </tr>
    {% endfor %}
  </tbody>
</table>
```

---

## 7. HTML з конструктора → Django: чек-лист { #export }

Bootstrap Studio, Pinegrow, Windframe, AI-генератори експортують **статичний сайт**: папку з `index.html`, `assets/css`, `assets/js`, `assets/img`. Django так не працює. Перед комітом пройди список:

| # | Що в експорті | Що зробити |
|---|---|---|
| 1 | кілька `*.html` з однаковими `<head>` і navbar | спільне → `base.html`, сторінки → `{% extends %}` |
| 2 | `href="assets/css/style.css"` | файл у `static/css/`, у шаблоні `{% static 'css/style.css' %}` після `{% load static %}` |
| 3 | `href="about.html"` | `{% url 'about' %}` |
| 4 | повторені блоки (картки, рядки таблиці) | один блок у `{% for %}` або `{% include %}` |
| 5 | `<form>` без `method` і без токена | `method="post"` + `{% csrf_token %}`; поля — з Django-форми |
| 6 | вбудовані скрипти аналітики, шрифтів, трекери | прибрати все, чого ти не розумієш |
| 7 | своя копія Bootstrap старої версії | одна версія з CDN у `base.html` (Notes Chat App: Bootstrap 5.3.3) |
| 8 | тексти-заглушки (`Lorem ipsum`) | `{{ ... }}` з контексту або перекладні рядки |
| 9 | `<img>` без `alt` | `alt` для доступності |

```mermaid
flowchart TD
    E["Експорт конструктора<br>index.html + assets/"]:::warning --> Q1{"Є спільні шапка<br>і footer?"}:::decision
    Q1 -- так --> B["base.html<br>+ extends"]:::success
    Q1 -- ні --> Q2
    B --> Q2{"Є шляхи<br>assets/... ?"}:::decision
    Q2 -- так --> S["static/ +<br>{% static %}"]:::success
    Q2 -- ні --> Q3
    S --> Q3{"Є форми?"}:::decision
    Q3 -- так --> F["method=post<br>+ csrf_token + Django form"]:::success
    Q3 -- ні --> R["Готовий шаблон"]:::success
    F --> R

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

---

## 8. Типові помилки { #mistakes }

| Помилка | Чому погано | Як правильно |
|---|---|---|
| Малювати макет «до пікселя» тиждень | backend стоїть, а макет все одно зміниться | wireframe за 20 хв або готовий набір |
| Змішати Bootstrap і Tailwind на одній сторінці | конфлікти класів (`container`, `hidden`), два різні стилі | один фреймворк на проєкт |
| Tailwind через CDN-скрипт у продакшні | скрипт генерує CSS у браузері кожного відвідувача | збірка CSS (Tailwind CLI / `django-tailwind`) |
| Копіювати картку в 5 шаблонів | правка не доходить до копій | `components/*.html` + `{% include %}` |
| Вставити AI-код без перевірки | вигадані класи, форми без CSRF, дані в розмітці | читати кожен рядок, звіряти з документацією |
| Писати власний CSS `padding: 24px` поруч з Bootstrap | два джерела правди | класи утиліт `p-4`; свій CSS — лише для унікального |
| Макет лише для 1440 px | на телефоні все розлазиться | завжди другий фрейм 390 px; перевірка в DevTools |

---

## 9. Практика { #practice }

**Завдання на один вечір:**

1. У Figma (Starter) або Penpot створи два фрейми: `Desktop 1440` і `iPhone 390`, сітка 12 колонок.
2. Намалюй wireframe сторінки списку нотаток: navbar, заголовок з кнопкою «Нова нотатка», сітка карток.
3. Зроби картку компонентом і покажи 3 копії через Auto Layout (Flex Layout у Penpot).
4. Відкрий [Bootstrap Examples](https://getbootstrap.com/docs/5.3/examples/) або [Tabler](https://tabler.io/) і знайди готову розмітку, найближчу до твого макета.
5. Поріж її за алгоритмом [§ 6.1](#to-django): `base.html` → `layouts/` → `components/` → сторінка.
6. Заміни статичні картки на `{% for note in notes %}` … `{% empty %}`.
7. Перевір сторінку в DevTools на 390 px і 1400 px.

**Самоперевірка:**

1. Що в Figma відповідає `row g-4`, а що — `{% include %}`?
2. Чому Tailwind у продакшні не підключають CDN-скриптом?
3. Які три речі обов'язково змінити в HTML, експортованому з конструктора, перш ніж він стане Django-шаблоном?
4. Що безкоштовно дає Penpot порівняно з Figma Starter?

??? success "Відповіді"

    1. `row g-4` — Auto Layout з gap 24 px; `{% include %}` — компонент (Component) з копіями.
    2. CDN-скрипт генерує CSS у браузері кожного відвідувача; для продакшну CSS збирають заздалегідь в один файл.
    3. Шляхи до файлів → `{% static %}`, посилання → `{% url %}`, форми → `method="post"` + `{% csrf_token %}` (а також спільна розмітка → `base.html`).
    4. Відкритий код, можливість розгорнути у себе і вкладку Inspect → Code з CSS і HTML, яка у Figma є лише в платному Dev Mode.

---

## Джерела

- Figma: [Starter plan](https://help.figma.com/hc/en-us/articles/13838684089751-Starter-plan-overview), [Figma for Education](https://www.figma.com/education/), [Auto Layout](https://help.figma.com/hc/en-us/articles/360040451373), [Community](https://www.figma.com/community)
- Penpot: [penpot.app](https://penpot.app/), [Inspect designs](https://help.penpot.app/user-guide/inspect/)
- Bootstrap: [Examples](https://getbootstrap.com/docs/5.3/examples/), [Components](https://getbootstrap.com/docs/5.3/components/buttons/), [Bootswatch](https://bootswatch.com/)
- Tailwind CSS: [документація](https://tailwindcss.com/docs), [Tailwind Play](https://play.tailwindcss.com/)
- Набори: [Tabler](https://tabler.io/), [AdminLTE](https://adminlte.io/), [Flowbite](https://flowbite.com/), [Preline UI](https://preline.co/), [DaisyUI](https://daisyui.com/), [HyperUI](https://www.hyperui.dev/)
- Django: [The Django template language](https://docs.djangoproject.com/en/5.2/ref/templates/language/), [Managing static files](https://docs.djangoproject.com/en/5.2/howto/static-files/)

---

**Далі →** [Claude Design → Django](claude_design_django_full.md) — карта інструментів є; тепер один із них докладно, з промптами, які дають дизайн, що легко стає Django-шаблоном.
