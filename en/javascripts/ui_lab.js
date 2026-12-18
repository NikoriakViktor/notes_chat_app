/* Живі приклади для розділу «Від макета до шаблону».
   <div class="ui-lab" data-mode="button"></div>              → конструктор кнопки: Bootstrap / Tailwind, колір, розмір, заокруглення
   <div class="ui-lab" data-mode="compare" data-preset="card"></div> → той самий компонент у Bootstrap і Tailwind поруч
   Обидва фреймворки підключаються зі справжніх CDN у iframe, тож вигляд — справжній. */
(function () {
  "use strict";
  var BS = '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css">';
  var TW = '<script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"><\/script>';
  var EN = (document.documentElement.lang || "").indexOf("en") === 0;
  var T = EN ? {
    fw: "Framework", color: "Colour", size: "Size", round: "Pill shape", sm: "Small", md: "Medium", lg: "Large",
    label: "Save", html: "Generated HTML", copy: "Copy", copied: "Copied", edit: "HTML of the example (editable)",
    apply: "Apply", reset: "Reset", note: "Same data, two frameworks: Bootstrap names a component, Tailwind assembles it from small utilities."
  } : {
    fw: "Фреймворк", color: "Колір", size: "Розмір", round: "Сильне заокруглення", sm: "Малий", md: "Середній", lg: "Великий",
    label: "Зберегти", html: "Згенерований HTML", copy: "Копіювати", copied: "Скопійовано", edit: "HTML прикладу (можна редагувати)",
    apply: "Застосувати", reset: "Скинути", note: "Ті самі дані, два фреймворки: Bootstrap називає компонент, Tailwind збирає його з дрібних утиліт."
  };

  var COLORS = {
    primary: { bs: "primary", tw: "bg-blue-600 hover:bg-blue-700 text-white" },
    success: { bs: "success", tw: "bg-green-600 hover:bg-green-700 text-white" },
    danger: { bs: "danger", tw: "bg-red-600 hover:bg-red-700 text-white" },
    dark: { bs: "dark", tw: "bg-gray-900 hover:bg-gray-800 text-white" },
    outline: { bs: "outline-primary", tw: "border border-blue-600 text-blue-600 hover:bg-blue-50" }
  };
  var SIZES = {
    sm: { bs: " btn-sm", tw: "px-3 py-1 text-sm" },
    md: { bs: "", tw: "px-4 py-2" },
    lg: { bs: " btn-lg", tw: "px-6 py-3 text-lg" }
  };

  var PRESETS = {
    card: {
      bs:
        '<div class="card shadow-sm" style="max-width: 20rem">\n' +
        '  <div class="card-body">\n' +
        '    <h5 class="card-title">Купити молоко</h5>\n' +
        '    <p class="card-text text-muted">2 л, нежирне</p>\n' +
        '    <a href="#" class="btn btn-primary">Відкрити</a>\n' +
        '  </div>\n' +
        '</div>',
      tw:
        '<div class="max-w-xs rounded-lg bg-white shadow p-5">\n' +
        '  <h5 class="text-lg font-semibold">Купити молоко</h5>\n' +
        '  <p class="text-gray-500 mb-4">2 л, нежирне</p>\n' +
        '  <a href="#" class="rounded-md bg-blue-600 px-4 py-2 text-white hover:bg-blue-700">Відкрити</a>\n' +
        '</div>'
    },
    form: {
      bs:
        '<form style="max-width: 22rem">\n' +
        '  <div class="mb-3">\n' +
        '    <label class="form-label" for="e">Email</label>\n' +
        '    <input class="form-control" id="e" type="email" placeholder="you@example.com">\n' +
        '  </div>\n' +
        '  <div class="mb-3">\n' +
        '    <label class="form-label" for="p">Пароль</label>\n' +
        '    <input class="form-control is-invalid" id="p" type="password">\n' +
        '    <div class="invalid-feedback">Мінімум 8 символів</div>\n' +
        '  </div>\n' +
        '  <button class="btn btn-primary w-100">Увійти</button>\n' +
        '</form>',
      tw:
        '<form class="max-w-sm space-y-4">\n' +
        '  <div>\n' +
        '    <label class="block mb-1 text-sm font-medium" for="e">Email</label>\n' +
        '    <input class="w-full rounded-md border border-gray-300 px-3 py-2" id="e" type="email" placeholder="you@example.com">\n' +
        '  </div>\n' +
        '  <div>\n' +
        '    <label class="block mb-1 text-sm font-medium" for="p">Пароль</label>\n' +
        '    <input class="w-full rounded-md border border-red-500 px-3 py-2" id="p" type="password">\n' +
        '    <p class="mt-1 text-sm text-red-600">Мінімум 8 символів</p>\n' +
        '  </div>\n' +
        '  <button class="w-full rounded-md bg-blue-600 py-2 text-white">Увійти</button>\n' +
        '</form>'
    },
    table: {
      bs:
        '<table class="table table-striped table-hover">\n' +
        '  <thead><tr><th>Назва</th><th>Записник</th></tr></thead>\n' +
        '  <tbody>\n' +
        '    <tr><td>Купити молоко</td><td>Дім</td></tr>\n' +
        '    <tr><td>Здати звіт</td><td>Робота</td></tr>\n' +
        '    <tr><td>Прочитати розділ</td><td>Навчання</td></tr>\n' +
        '  </tbody>\n' +
        '</table>',
      tw:
        '<table class="w-full text-left">\n' +
        '  <thead class="border-b"><tr><th class="py-2">Назва</th><th>Записник</th></tr></thead>\n' +
        '  <tbody class="[&>tr:nth-child(odd)]:bg-gray-100">\n' +
        '    <tr class="hover:bg-gray-200"><td class="py-2">Купити молоко</td><td>Дім</td></tr>\n' +
        '    <tr class="hover:bg-gray-200"><td class="py-2">Здати звіт</td><td>Робота</td></tr>\n' +
        '    <tr class="hover:bg-gray-200"><td class="py-2">Прочитати розділ</td><td>Навчання</td></tr>\n' +
        '  </tbody>\n' +
        '</table>'
    }
  };

  function doc(head, body) {
    return '<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' +
      head + '<style>body{padding:16px;margin:0;font-family:system-ui,sans-serif}</style></head><body>' + body + '</body></html>';
  }
  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;"); }
  function autoHeight(frame) {
    function fit() {
      try { frame.style.height = Math.max(80, frame.contentDocument.documentElement.scrollHeight) + "px"; } catch (e) { /* ще вантажиться */ }
    }
    frame.addEventListener("load", function () { fit(); setTimeout(fit, 400); setTimeout(fit, 1200); });
  }
  function opts(map, labels) {
    return Object.keys(map).map(function (k) { return '<option value="' + k + '">' + (labels ? labels[k] : k) + '</option>'; }).join("");
  }

  function buildButton(lab) {
    lab.innerHTML =
      '<div class="ui-lab__bar">' +
        '<label>' + T.fw + ' <select data-k="fw"><option value="bs">Bootstrap 5</option><option value="tw">Tailwind CSS</option></select></label>' +
        '<label>' + T.color + ' <select data-k="color">' + opts(COLORS) + '</select></label>' +
        '<label>' + T.size + ' <select data-k="size">' + opts(SIZES, { sm: T.sm, md: T.md, lg: T.lg }) + '</select></label>' +
        '<label><input type="checkbox" data-k="round"> ' + T.round + '</label>' +
      '</div>' +
      '<div class="ui-lab__view"><iframe title="UI demo" loading="lazy"></iframe></div>' +
      '<div class="ui-lab__code"><b>' + T.html + '</b> <button type="button" class="ui-lab__copy">' + T.copy + '</button><pre><code></code></pre></div>';
    var frame = lab.querySelector("iframe"), code = lab.querySelector("code");
    autoHeight(frame);
    var current = "";
    function get(k) { var el = lab.querySelector('[data-k="' + k + '"]'); return el.type === "checkbox" ? el.checked : el.value; }
    function render() {
      var fw = get("fw"), c = COLORS[get("color")], s = SIZES[get("size")], round = get("round"), cls;
      if (fw === "bs") cls = "btn btn-" + c.bs + s.bs + (round ? " rounded-pill" : "");
      else cls = c.tw + " " + s.tw + " " + (round ? "rounded-full" : "rounded-lg") + " font-medium";
      current = '<button class="' + cls + '">\n    ' + T.label + '\n</button>';
      code.innerHTML = esc(current);
      frame.srcdoc = doc(fw === "bs" ? BS : TW, current);
    }
    Array.prototype.forEach.call(lab.querySelectorAll("[data-k]"), function (el) { el.addEventListener("change", render); });
    lab.querySelector(".ui-lab__copy").addEventListener("click", function (e) {
      if (navigator.clipboard) navigator.clipboard.writeText(current);
      e.target.textContent = T.copied;
      setTimeout(function () { e.target.textContent = T.copy; }, 1200);
    });
    render();
  }

  function buildCompare(lab) {
    var p = PRESETS[lab.getAttribute("data-preset") || "card"] || PRESETS.card;
    function pane(fw, title) {
      return '<div class="ui-lab__pane" data-fw="' + fw + '"><div class="ui-lab__title">' + title + '</div>' +
        '<div class="ui-lab__view"><iframe title="' + title + '" loading="lazy"></iframe></div>' +
        '<details class="ui-lab__edit"><summary>' + T.edit + '</summary><textarea spellcheck="false"></textarea>' +
        '<div><button type="button" class="ui-lab__apply">' + T.apply + '</button> <button type="button" class="ui-lab__reset">' + T.reset + '</button></div></details></div>';
    }
    lab.innerHTML = '<div class="ui-lab__note">' + T.note + '</div><div class="ui-lab__grid">' + pane("bs", "Bootstrap 5") + pane("tw", "Tailwind CSS") + '</div>';
    Array.prototype.forEach.call(lab.querySelectorAll(".ui-lab__pane"), function (el) {
      var fw = el.getAttribute("data-fw"), frame = el.querySelector("iframe"), ta = el.querySelector("textarea");
      autoHeight(frame);
      ta.value = p[fw];
      function render() { frame.srcdoc = doc(fw === "bs" ? BS : TW, ta.value); }
      el.querySelector(".ui-lab__apply").addEventListener("click", render);
      el.querySelector(".ui-lab__reset").addEventListener("click", function () { ta.value = p[fw]; render(); });
      render();
    });
  }

  function init() {
    Array.prototype.forEach.call(document.querySelectorAll(".ui-lab:not([data-ready])"), function (lab) {
      lab.setAttribute("data-ready", "1");
      if (lab.getAttribute("data-mode") === "button") buildButton(lab); else buildCompare(lab);
    });
  }
  if (window.document$ && window.document$.subscribe) window.document$.subscribe(init);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
