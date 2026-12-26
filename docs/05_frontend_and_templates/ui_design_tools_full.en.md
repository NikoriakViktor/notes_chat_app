---
title: "Figma to Django templates: free UI kits for backend developers"
description: "A backend developer does not have to draw from scratch: take a ready Bootstrap or Tailwind kit or make a quick sketch in Figma or Penpot."
---

# Figma to Django templates: free UI kits for backend developers

**In short.** A backend developer does not have to draw from scratch: take a ready Bootstrap or Tailwind kit or make a quick sketch in Figma or Penpot. Then repeat it in HTML, split it into `base.html` and partials and fill in the data from the view.

**What you already have.** You know the principles of an interface and can build layouts with Bootstrap. Now, how not to start from a blank page: a mockup in Figma or a ready UI kit, and the path from it to a Django template.

> This chapter is for a backend developer who needs a page to **look decent** but does not want to become a frontend designer.
> We do not teach "drawing". We teach **the path**: idea → mockup → ready HTML with Bootstrap or Tailwind → Django Templates with data from the database.
> The live windows below are real Bootstrap 5.3 and Tailwind CSS 4 from a CDN: change the parameters and the HTML and watch the result.

**Practice project:** Notes Chat App — templates `templates/base.html`, `templates/layouts/dashboard.html`, `templates/components/*.html` and the pages in `notes_app/templates/notes_app/`. How these templates are put together — see the [Bootstrap 5](bootstrap_5_full.md) and [Advanced Templates](advanced_templates_full.md) chapters.

**Chapter route:**

| § | Question | What you will understand |
|---|---------|--------------|
| [0](#why) | Why does a backend developer need a mockup? | who is responsible for data, structure and appearance |
| [1](#one-button) | Bootstrap or Tailwind? | one button — two approaches, a live builder |
| [2](#tools-map) | What kinds of tools are there? | 5 categories: from Figma to AI generators |
| [3](#free) | Which of them are free? | a free stack with no payment at all |
| [4](#figma) | How to work in Figma? | frame, Auto Layout, grid, components, handoff to code |
| [5](#penpot) | What about without Figma's limits? | Penpot — an open alternative with a Code tab |
| [6](#to-django) | How does a mockup become a Django template? | the algorithm for cutting it into `base.html`, `include`, `{% for %}` |
| [7](#export) | What to do with a builder export? | checklist "HTML from a builder → Django" |
| [8](#mistakes) | Common mistakes | what not to do |
| [9](#practice) | Practice | a one-evening assignment |

---

## 0. Why a backend developer needs a mockup { #why }

### The problem: "it works, but it's ugly"

The model exists, the view returns `Note.objects.all()`, the form saves data. But the page is a blank sheet in Times New Roman. You open an empty `note_list.html` and don't know **where to start**: what width, where the button goes, which colors.

The naive solution is to write HTML straight away and "tweak" classes until it looks nice. The result:

- every page looks slightly different (12px spacing here, 20px there);
- the card markup is copied into five templates, and a fix in one never reaches the others;
- hours go into "moving the button 4 pixels".

### The solution: decide how it should look first, then code

Designers always do this: first a **mockup** (a picture of the page where it is already decided what goes where), then the code. For a backend developer, the mockup can be:

1. **a ready UI kit** (Tabler, AdminLTE, Bootstrap examples) — someone has already drawn and coded the mockup;
2. **a quick sketch in Figma or Penpot** — 20 minutes of boxes, no beauty;
3. **an AI generator** — text description → draft HTML.

Who does what in the finished application:

```mermaid
flowchart TD
    M["Mockup<br>Figma · Penpot · UI kit"]:::warning --> H["HTML + classes<br>Bootstrap or Tailwind"]:::step
    H --> T["Django Templates<br>base.html · include · block"]:::step
    V["View + ORM<br>which data to show"]:::decision --> T
    T --> B["Browser<br>lays out and paints the page"]:::success

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

!!! tip "The key sentence of this chapter"
    **Django is responsible for data, HTML for structure, Bootstrap or Tailwind for appearance, and the mockup for the "how it should look" decision made before any code.**
    The mockup does not go into the project. What goes into the project is the HTML made from it.

---

## 1. One button — two approaches { #one-button }

A CSS framework is a ready-made CSS file in which classes are already defined. The difference between Bootstrap and Tailwind is **what unit** you hold in your hands.

```html
<!-- bare HTML: the browser draws a gray system button -->
<button>Зберегти</button>

<!-- Bootstrap: one class = a ready component -->
<button class="btn btn-primary">Зберегти</button>

<!-- Tailwind: the button is assembled from small utilities -->
<button class="bg-blue-600 text-white px-4 py-2 rounded-lg">Зберегти</button>
```

- **Bootstrap** is like LEGO with large ready-made pieces: `btn`, `card`, `navbar`, `modal`. Name the piece — get the styling.
- **Tailwind** is LEGO made of small bricks: background color, spacing, rounding — each separately. More freedom, more classes.

Builder: pick a framework, color and size — and watch both the appearance and the HTML change.

<div class="ui-lab" data-mode="button"></div>

The same component in two frameworks side by side. Open "Example HTML" and compare the length of the classes:

<div class="ui-lab" data-mode="compare" data-preset="card"></div>

<div class="ui-lab" data-mode="compare" data-preset="form"></div>

### What to choose for a Django project

| Question | Bootstrap 5 | Tailwind CSS |
|---|---|---|
| How to include it | one `<link>` from a CDN in `base.html` | production needs a build step (Tailwind CLI or `django-tailwind`); the CDN script is for prototypes only |
| Ready components | yes: navbar, card, modal, alert, forms | no; they come from kits (Flowbite, DaisyUI, Preline, HyperUI) |
| Django forms | `django-bootstrap5`, `crispy-bootstrap5` | `crispy-tailwind` or hand-written markup |
| JS behavior (menus, modals) | built-in `bootstrap.bundle.min.js` | your own JS or the kit's library |
| Custom "one-of-a-kind" design | requires overrides | the natural approach |

```mermaid
flowchart TD
    Q1{"Backend is the focus,<br>design just 'tidy enough'?"}:::decision
    Q1 -- yes --> BS["Bootstrap 5<br>+ ready kit (Tabler, AdminLTE)"]:::success
    Q1 -- no --> Q2{"Is there a design mockup<br>with its own style?"}:::decision
    Q2 -- yes --> TW["Tailwind CSS<br>+ build step in the project"]:::success
    Q2 -- no --> Q3{"Ready to set up<br>a CSS build?"}:::decision
    Q3 -- yes --> TWK["Tailwind + DaisyUI / Flowbite"]:::step
    Q3 -- no --> BS

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

Notes Chat App uses Bootstrap 5.3 from a CDN (see `templates/base.html`), so the examples from here on are in Bootstrap; the algorithm is the same for Tailwind.

---

## 2. Tool map { #tools-map }

There are hundreds of tools, but each falls into one of five categories. What matters is understanding the **category**: it tells you what you get as output.

```mermaid
flowchart TD
    G["How to get an interface"]:::warning
    G --> D["Design editors<br>Figma · Penpot"]:::step
    G --> C["Visual builders<br>Bootstrap Studio · Pinegrow · Windframe"]:::step
    G --> K["Ready UI kits<br>Tabler · AdminLTE · Flowbite · DaisyUI"]:::step
    G --> P["Sandboxes<br>CodePen · Codeply · Tailwind Play"]:::step
    G --> A["AI generators<br>Claude Design · Stitch · v0"]:::step
    D --> D1["mockup image<br>you write the code yourself"]:::decision
    C --> C1["HTML + CSS<br>with the mouse"]:::decision
    K --> K1["ready HTML<br>copy and adapt"]:::success
    P --> P1["code experiment<br>instant result"]:::decision
    A --> A1["code draft<br>must be checked"]:::decision

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

### 2.1 Design editors — drawing the mockup

| Tool | Price | What it gives |
|---|---|---|
| [Figma](https://www.figma.com/) | free Starter plan; education plan for verified students and teachers | the professional standard: frames, Auto Layout, components, a community with thousands of free UI kits |
| [Penpot](https://penpot.app/) | free, open source, can be self-hosted | the same range of tasks; the **Inspect → Code** tab shows CSS and HTML at no extra cost |

Details — [§ 4](#figma) and [§ 5](#penpot).

### 2.2 Visual builders — HTML with the mouse

| Tool | Framework | Price | When to use |
|---|---|---|---|
| [Bootstrap Studio](https://bootstrapstudio.io/) | Bootstrap | paid license; included in the [GitHub Student Developer Pack](https://education.github.com/pack) | assemble a page from components and see the HTML tree |
| [Pinegrow](https://pinegrow.com/) | Bootstrap, Tailwind | paid, has a trial period | visually edit **existing** HTML files |
| [bootstrap.build](https://bootstrap.build/) | Bootstrap | free | customize a theme (colors, fonts) and templates |
| [Windframe](https://windframe.dev/) | Tailwind | free to start, advanced features are paid | Tailwind pages from blocks, HTML import |
| [Shuffle](https://shuffle.dev/) | Bootstrap, Tailwind | free to start, full features are paid | pages from ready UI blocks |
| [Windbase](https://windbase.dev/) | Tailwind (+ DaisyUI, Flowbite) | open source | drag-and-drop components, HTML export |
| [GrapesJS](https://grapesjs.com/) | any | open source core | a builder you can **embed in your own Django application** (for example, a landing-page editor for the admin) |

### 2.3 Ready UI kits — the fastest path

Nothing to draw here: the pages are already coded, you copy the HTML and plug in Django data.

| Kit | Framework | License | What's inside |
|---|---|---|---|
| [Bootstrap Examples](https://getbootstrap.com/docs/5.3/examples/) | Bootstrap | MIT | official examples: dashboard, sign-in, checkout, album, blog |
| [Tabler](https://tabler.io/) | Bootstrap 5 | MIT | dashboard, tables, forms, login pages, icons |
| [AdminLTE](https://adminlte.io/) | Bootstrap 5 | MIT | a classic admin panel with a sidebar |
| [Bootswatch](https://bootswatch.com/) | Bootstrap | MIT | free themes: replace one `<link>` — and the whole site looks different |
| [Flowbite](https://flowbite.com/) | Tailwind | MIT (base components) | components and pages, with some paid blocks |
| [Preline UI](https://preline.co/) | Tailwind | free components + paid Pro | modern interfaces with interactivity |
| [DaisyUI](https://daisyui.com/) | Tailwind | MIT | short component classes (`btn`, `card`) on top of Tailwind and ready themes |
| [HyperUI](https://www.hyperui.dev/) | Tailwind | MIT | HTML blocks to copy |

!!! note "Check the license"
    Tool prices and terms change. Before using one in a real project, open its license page: MIT allows commercial use, while "free" in builders often means "free with export limits".

### 2.4 Sandboxes — write code, see the result

- [CodePen](https://codepen.io/pen/) — HTML/CSS/JS in three panes; in the pen settings you include Bootstrap from a CDN;
- [Codeply](https://www.codeply.com/) — a sandbox with ready Bootstrap and Tailwind templates;
- [Tailwind Play](https://play.tailwindcss.com/) — the official Tailwind sandbox with class hints.

A sandbox is the best place to "try out" a component from the documentation before bringing it into a template.

### 2.5 AI generators — a draft from a description

**Claude Design** (in Claude: **Output → Design** or the Artifacts tab → Design template; available on the Free plan too) draws an interface on a canvas from a chat description and exports HTML or hands the design off to Claude Code. How to write prompts so the result drops straight into Django templates and forms is its own chapter, [Claude Design → Django](claude_design_django_full.md).

[Google Stitch](https://stitch.withgoogle.com/), [v0](https://v0.app/) and Figma Make also generate an interface from a text description. v0 targets React and Tailwind, so for Django Templates the result has to be rewritten: remove the JSX, `className` → `class`, components → `{% include %}`.

!!! warning "AI gives a draft, not a template"
    Generated code often has made-up classes, non-existent icons, forms without `{% csrf_token %}` and hard-coded data. Treat it as a mockup: take the structure, check the code line by line.

---

## 3. A free stack { #free }

The whole path from idea to page can be done without paying anything:

| Stage | Free tool | Result |
|---|---|---|
| Page sketch | Figma Starter or Penpot | a frame with boxes: header, sidebar, card grid |
| Design from a description | Claude Design (Free plan) with the "Django contract" | screens and forms ready to move into templates ([chapter](claude_design_django_full.md)) |
| Ready parts | Bootstrap Examples, Tabler, Bootswatch | HTML that already works on any screen |
| Component experiment | CodePen, Codeply, Tailwind Play | a tested piece of HTML |
| Moving into Django | your code editor | `base.html`, `components/*.html`, pages with `{% for %}` |
| Checking on a phone | browser DevTools (device mode) | the page at 390px and 1400px |

---

## 4. Figma for a backend developer { #figma }

Figma is an interface editor in the browser (there is also a desktop app for Windows/macOS). You don't need all of its features. You need five concepts — and each one has a **direct counterpart in code**.

### 4.1 Glossary: Figma → CSS/Bootstrap → Django

| Figma | What it is | In code | In Django |
|---|---|---|---|
| **Frame** (`F`) | a rectangular area — a "screen" or a "box" | `<div>`, `<section>`, `<body>` | a page template or a block |
| **Layout grid** | a column grid over the frame | `container → row → col-*` | `base.html` with a `container` |
| **Auto Layout** (`Shift`+`A`) | elements line up in a row or column with spacing | `display: flex`, `gap`; in Bootstrap `d-flex gap-3`, `row g-3` | — |
| **Component** (`Ctrl`+`Alt`+`K`) | a repeated element: change the original — the copies change | one class or a piece of HTML | `{% include "components/note_card.html" %}` |
| **Variants** | component states: primary/danger, small/large | modifiers `btn-primary`, `btn-sm` | a parameter `{% include ... with level="danger" %}` |
| **Styles / Variables** | saved colors, fonts, spacing | CSS variables; in Bootstrap `--bs-primary` | one file `static/css/theme.css` |
| **Prototype** | clickable transitions between frames | links | `{% url 'notes_app:note_detail' note.pk %}` |

### 4.2 A first mockup in 20 minutes

1. **Account.** Sign up at figma.com — the Starter plan is free. Students and teachers can apply for the education plan (Figma for Education). Starter has limits (number of files in team projects, version history, no Dev Mode), but you won't feel them for a learning mockup.
2. **File.** "New design file". Name the file after the project: `Notes — макет`.
3. **Page frame.** Press `F`, on the right pick the `Desktop` preset (1440 px). Next to it — another `iPhone` frame (390 px): you think about the phone from the start.
4. **Bootstrap grid.** Select the frame → **Layout grid** panel → `+` → type `Columns`, `Count: 12`, `Gutter: 24`, `Margin` to match the `container` width (at 1440 px the Bootstrap container is 1320 px, i.e. 60 px margins). Now the boxes sit on the same 12 columns as `col-*`.
5. **Boxes instead of beauty.** Rectangles (`R`) and text (`T`): header, sidebar, heading, three cards. Gray rectangles are fine. This is a wireframe.
6. **Auto Layout.** Select the three cards → `Shift`+`A`. Now it is a row with equal spacing — the same as `row g-3` in Bootstrap. Change the `gap` to 24 — that's `g-4`.
7. **Card component.** Select one card → `Ctrl`+`Alt`+`K` (on Mac `⌘`+`⌥`+`K`). Make the other cards copies of the component (`Alt` + drag). Now you have one "card", just as there will be one `components/note_card.html`.
8. **A ready UI kit instead of drawing.** Open **Community** in Figma and search for "Bootstrap 5 UI kit" or "Tailwind UI kit". Click "Open in Figma" — the kit is copied into your files, and buttons/forms/navbar are already drawn following the framework's rules.
9. **Prototype.** **Prototype** tab: drag an arrow from a card to the "Note details" frame. The ▶ button shows a clickable model — handy for agreeing on things with the client **before** writing views.

```mermaid
flowchart TD
    subgraph S1["Desktop 1440 frame"]
        direction LR
        F1["Layout grid<br>12 columns, gutter 24"]:::step --> F2["Boxes<br>header · sidebar · cards"]:::step
    end
    subgraph S2["Auto Layout + component"]
        direction LR
        A1["3 cards → Shift+A<br>row with gap 24"]:::warning --> A2["Ctrl+Alt+K<br>'Card' component"]:::step
    end
    subgraph S3["Handoff to code"]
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

### 4.3 How to read a mockup when writing code

Select any element — the right panel shows **size, spacing, color (HEX), font, corner radius**. That is enough to choose classes:

| You see in Figma | You write in Bootstrap |
|---|---|
| width 4 of 12 columns | `col-md-4` |
| Auto Layout, horizontal, gap 16 | `d-flex gap-3` (`gap-3` = 1rem = 16 px) |
| padding 24 on all sides | `p-4` |
| corner radius 8 | `rounded-2` |
| shadow | `shadow-sm` |
| color `#0D6EFD` | `btn-primary`, `text-primary` |
| gray 14 px text | `small text-muted` (or `text-body-secondary`) |

!!! note "Dev Mode is paid"
    **Dev Mode** in Figma (the developer mode with ready CSS snippets and version comparison) is available only on paid plans. On Starter you see the properties in the right panel and translate them into classes by hand — for Bootstrap that is even better, because you write `p-4`, not `padding: 24px`. If you need free "code from the mockup", see [Penpot](#penpot).

### 4.4 Exporting images

Icons and illustrations: select the element → **Export** panel → format `SVG` (icons, logos) or `PNG`/`WebP` (photos, `2x` for sharp screens). Put the files in `static/img/` and include them via `{% static %}`:

```django
{% load static %}
<img src="{% static 'img/logo.svg' %}" alt="Notes" height="32">
```

---

## 5. Penpot — a free alternative { #penpot }

[Penpot](https://penpot.app/) is an open-source interface editor in the browser. It works with the same concepts: **Board** (= frame), **Flex Layout** and **Grid Layout** (= Auto Layout, but directly on CSS flexbox and grid), **Components**.

Why it is useful to a backend developer:

- **free and with no file limits**; can be self-hosted on your own server (Docker);
- the **Inspect → Code** tab shows CSS and HTML/SVG for the selected element — what Figma offers only in paid Dev Mode;
- mockups are stored in open formats, without lock-in to a single service.

The workflow is the same as in [§ 4.2](#figma): Board 1440 → 12-column grid → boxes → Flex Layout → components → Inspect to check the spacing.

!!! tip "CSS from Inspect is a reference, not a ready file"
    Penpot will show `display: flex; gap: 24px; padding: 24px`. In a Bootstrap project you **do not copy** this CSS; you translate it into classes: `d-flex gap-4 p-4`. Your own CSS file is only for what Bootstrap doesn't have.

---

## 6. From mockup to Django Templates { #to-django }

The mockup is ready (your own or from a UI kit). Now comes the most important part for a backend developer: turning **one static page** into **a template system**.

### 6.1 The algorithm: cut it into pieces

1. **What repeats on every page?** `<head>`, CSS/JS includes, navbar, messages, footer → `templates/base.html`.
2. **What repeats on a group of pages?** the dashboard sidebar → `templates/layouts/dashboard.html` (`{% extends "base.html" %}`).
3. **What repeats within a page?** card, empty state, pagination → `templates/components/*.html` via `{% include %}`.
4. **What is unique?** the content of a specific page → `{% block content %}` in `notes_app/templates/notes_app/note_list.html`.
5. **Where is the static data?** «Купити молоко» in the mockup → `{{ note.title }}`; three identical cards → one inside `{% for %}`; «Нотаток немає» → `{% empty %}`.
6. **Where are the links and files?** `href="detail.html"` → `{% url %}`, `src="img/logo.svg"` → `{% static %}`.
7. **Where are the forms?** hand-written `<input>` → `{{ form }}`, `django-bootstrap5` or `{% crispy form %}`; `{% csrf_token %}` in every `POST` form.

```mermaid
flowchart TD
    subgraph P1["Static HTML from the mockup"]
        direction LR
        H1["head + navbar + footer"]:::step --> H2["sidebar"]:::step --> H3["3 identical cards<br>'Buy milk'"]:::warning
    end
    subgraph P2["Cut into templates"]
        direction LR
        B1["base.html"]:::success --> B2["layouts/dashboard.html"]:::success --> B3["note_list.html<br>block content"]:::success
    end
    subgraph P3["Plugged in the data"]
        direction LR
        D1["for note in notes"]:::decision --> D2["include components/<br>card with note"]:::success --> D3["empty →<br>components/empty_state.html"]:::step
    end
    P1 --> P2 --> P3

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

The structure you end up with (this is exactly how Notes Chat App is built):

```text
templates/
├── base.html                  ← head, navbar, messages, Bootstrap includes
├── layouts/
│   └── dashboard.html         ← sidebar + {% block content %}
└── components/
    ├── empty_state.html       ← "nothing here yet"
    ├── pagination.html
    └── confirm_modal.html
notes_app/templates/notes_app/
├── note_list.html             ← {% extends "layouts/dashboard.html" %}
├── note_detail.html
└── note_form.html
```

### 6.2 Example: a card from the mockup → template

Before — static HTML copied from a UI kit or exported from a builder:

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
  <!-- two more identical cards -->
</div>
```

After — a template with data from the database (the Bootstrap classes **did not change**, only the data did):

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

!!! warning "Check the names in your project"
    Field names (`title`, `content`), URL names (`notes_app:note_detail`) and context variables (`notes`) come from your `models.py`, `urls.py` and view. Open them and compare before pasting the template.

### 6.3 Example: a table from a UI kit → `{% for %}`

Tabler or AdminLTE give you a nice table. Django gives you a list of objects. Let's stitch them together:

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

## 7. HTML from a builder → Django: checklist { #export }

Bootstrap Studio, Pinegrow, Windframe and AI generators export a **static site**: a folder with `index.html`, `assets/css`, `assets/js`, `assets/img`. Django doesn't work that way. Go through the list before committing:

| # | What's in the export | What to do |
|---|---|---|
| 1 | several `*.html` files with identical `<head>` and navbar | shared parts → `base.html`, pages → `{% extends %}` |
| 2 | `href="assets/css/style.css"` | the file goes into `static/css/`, in the template `{% static 'css/style.css' %}` after `{% load static %}` |
| 3 | `href="about.html"` | `{% url 'about' %}` |
| 4 | repeated blocks (cards, table rows) | one block inside `{% for %}` or `{% include %}` |
| 5 | `<form>` without `method` and without a token | `method="post"` + `{% csrf_token %}`; fields come from a Django form |
| 6 | embedded analytics scripts, fonts, trackers | remove everything you don't understand |
| 7 | its own copy of an old Bootstrap version | one version from a CDN in `base.html` (Notes Chat App: Bootstrap 5.3.3) |
| 8 | placeholder texts (`Lorem ipsum`) | `{{ ... }}` from the context or translatable strings |
| 9 | `<img>` without `alt` | `alt` for accessibility |

```mermaid
flowchart TD
    E["Builder export<br>index.html + assets/"]:::warning --> Q1{"Shared header<br>and footer?"}:::decision
    Q1 -- yes --> B["base.html<br>+ extends"]:::success
    Q1 -- no --> Q2
    B --> Q2{"Any<br>assets/... paths?"}:::decision
    Q2 -- yes --> S["static/ +<br>{% static %}"]:::success
    Q2 -- no --> Q3
    S --> Q3{"Any forms?"}:::decision
    Q3 -- yes --> F["method=post<br>+ csrf_token + Django form"]:::success
    Q3 -- no --> R["Ready template"]:::success
    F --> R

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef error    fill:#ffebee,stroke:#c62828,stroke-width:3px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
```

---

## 8. Common mistakes { #mistakes }

| Mistake | Why it's bad | The right way |
|---|---|---|
| Spending a week drawing a "pixel-perfect" mockup | the backend stalls, and the mockup will change anyway | a 20-minute wireframe or a ready kit |
| Mixing Bootstrap and Tailwind on one page | class conflicts (`container`, `hidden`), two different styles | one framework per project |
| Tailwind via the CDN script in production | the script generates CSS in every visitor's browser | a CSS build (Tailwind CLI / `django-tailwind`) |
| Copying a card into 5 templates | a fix never reaches the copies | `components/*.html` + `{% include %}` |
| Pasting AI code without checking | made-up classes, forms without CSRF, data in the markup | read every line, compare with the documentation |
| Writing your own CSS `padding: 24px` next to Bootstrap | two sources of truth | utility classes `p-4`; your own CSS only for unique things |
| A mockup only for 1440 px | everything falls apart on a phone | always a second 390 px frame; check in DevTools |

---

## 9. Practice { #practice }

**A one-evening assignment:**

1. In Figma (Starter) or Penpot, create two frames: `Desktop 1440` and `iPhone 390`, with a 12-column grid.
2. Draw a wireframe of the notes list page: navbar, a heading with a "New note" button, a card grid.
3. Make the card a component and show 3 copies using Auto Layout (Flex Layout in Penpot).
4. Open [Bootstrap Examples](https://getbootstrap.com/docs/5.3/examples/) or [Tabler](https://tabler.io/) and find ready markup closest to your mockup.
5. Cut it up following the algorithm in [§ 6.1](#to-django): `base.html` → `layouts/` → `components/` → page.
6. Replace the static cards with `{% for note in notes %}` … `{% empty %}`.
7. Check the page in DevTools at 390 px and 1400 px.

**Self-check:**

1. What in Figma corresponds to `row g-4`, and what to `{% include %}`?
2. Why is Tailwind not included via the CDN script in production?
3. Which three things must be changed in HTML exported from a builder before it becomes a Django template?
4. What does Penpot give for free compared to Figma Starter?

??? success "Answers"

    1. `row g-4` — Auto Layout with a 24 px gap; `{% include %}` — a component (Component) with copies.
    2. The CDN script generates CSS in every visitor's browser; for production, CSS is built ahead of time into one file.
    3. File paths → `{% static %}`, links → `{% url %}`, forms → `method="post"` + `{% csrf_token %}` (and shared markup → `base.html`).
    4. Open source code, the option to self-host, and the Inspect → Code tab with CSS and HTML, which in Figma exists only in paid Dev Mode.

---

## Sources

- Figma: [Starter plan](https://help.figma.com/hc/en-us/articles/13838684089751-Starter-plan-overview), [Figma for Education](https://www.figma.com/education/), [Auto Layout](https://help.figma.com/hc/en-us/articles/360040451373), [Community](https://www.figma.com/community)
- Penpot: [penpot.app](https://penpot.app/), [Inspect designs](https://help.penpot.app/user-guide/inspect/)
- Bootstrap: [Examples](https://getbootstrap.com/docs/5.3/examples/), [Components](https://getbootstrap.com/docs/5.3/components/buttons/), [Bootswatch](https://bootswatch.com/)
- Tailwind CSS: [documentation](https://tailwindcss.com/docs), [Tailwind Play](https://play.tailwindcss.com/)
- Kits: [Tabler](https://tabler.io/), [AdminLTE](https://adminlte.io/), [Flowbite](https://flowbite.com/), [Preline UI](https://preline.co/), [DaisyUI](https://daisyui.com/), [HyperUI](https://www.hyperui.dev/)
- Django: [The Django template language](https://docs.djangoproject.com/en/5.2/ref/templates/language/), [Managing static files](https://docs.djangoproject.com/en/5.2/howto/static-files/)

---

**Next →** [Claude Design → Django](claude_design_django_full.md) — you have the map of tools; now one of them in detail, with prompts that produce a design that easily becomes a Django template.
