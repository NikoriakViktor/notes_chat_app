/* Живі приклади сітки Bootstrap для розділу «Bootstrap 5».
   <div class="bs-lab" data-preset="cards"></div> → справжній Bootstrap 5.3 в iframe,
   повзунок задає ширину iframe, тому media queries (sm/md/lg…) спрацьовують по-справжньому.
   HTML прикладу можна редагувати й одразу бачити результат. */
(function () {
  "use strict";
  var CSS = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css";
  var BPS = [["xs", 0], ["sm", 576], ["md", 768], ["lg", 992], ["xl", 1200], ["xxl", 1400]];
  var CMAX = { xs: 0, sm: 540, md: 720, lg: 960, xl: 1140, xxl: 1320 };
  var EN = (document.documentElement.lang || "").indexOf("en") === 0;
  var T = EN ? {
    width: "Screen width", edit: "HTML of the example (editable)", apply: "Apply", reset: "Reset",
    full: "full width", phone: "phone", tablet: "tablet", laptop: "laptop", desktop: "desktop",
    cont: "container", from: "from", active: "active", nopref: "no prefix"
  } : {
    width: "Ширина екрана", edit: "HTML прикладу (можна редагувати)", apply: "Застосувати", reset: "Скинути",
    full: "на всю ширину", phone: "телефон", tablet: "планшет", laptop: "ноутбук", desktop: "монітор",
    cont: "container", from: "від", active: "діє", nopref: "без префікса"
  };

  var CARD = function (t, s) {
    return '  <div class="col">\n    <div class="card h-100 shadow-sm">\n      <div class="card-body">\n        <h5 class="card-title">' + t + '</h5>\n        <p class="card-text text-muted small">' + s + '</p>\n      </div>\n      <div class="card-footer bg-transparent d-flex justify-content-between align-items-center">\n        <small class="text-muted">5 хв тому</small>\n        <div class="btn-group btn-group-sm">\n          <a class="btn btn-outline-secondary">✎</a><a class="btn btn-outline-danger">🗑</a>\n        </div>\n      </div>\n    </div>\n  </div>\n';
  };
  var PRESETS = {
    ruler:
      '<div class="container guide">\n' +
      '  <div class="row mb-2"><div class="col-12"><div class="box">col-12</div></div></div>\n' +
      '  <div class="row mb-2"><div class="col-6"><div class="box">col-6</div></div><div class="col-6"><div class="box b2">col-6</div></div></div>\n' +
      '  <div class="row mb-2"><div class="col-4"><div class="box">col-4</div></div><div class="col-4"><div class="box b2">col-4</div></div><div class="col-4"><div class="box b3">col-4</div></div></div>\n' +
      '  <div class="row mb-2"><div class="col-8"><div class="box">col-8</div></div><div class="col-4"><div class="box b2">col-4</div></div></div>\n' +
      '  <div class="row mb-2"><div class="col-7"><div class="box">col-7</div></div><div class="col-7"><div class="box b4">col-7 → 7+7 &gt; 12, переїхала вниз</div></div></div>\n' +
      '</div>',
    nest:
      '<div class="container guide">\n' +
      '  <p class="fw-bold mb-1">✅ container → row → col</p>\n' +
      '  <div class="row mb-3"><div class="col-6"><div class="box">Картка 1</div></div><div class="col-6"><div class="box b2">Картка 2</div></div></div>\n' +
      '  <p class="fw-bold mb-1">❌ текст прямо в row</p>\n' +
      '  <div class="row mb-3"><div class="box b4">Без col: вилазить за червону лінію</div></div>\n' +
      '  <p class="fw-bold mb-1">❌ container у container</p>\n' +
      '  <div class="container"><div class="row"><div class="col-6"><div class="box">Зсунуто</div></div><div class="col-6"><div class="box b2">всередину</div></div></div></div>\n' +
      '</div>',
    steps:
      '<div class="container guide">\n' +
      '  <div class="row g-2">\n' +
      '    <div class="col-12 col-sm-6 col-md-4 col-lg-3"><div class="box">A</div></div>\n' +
      '    <div class="col-12 col-sm-6 col-md-4 col-lg-3"><div class="box b2">B</div></div>\n' +
      '    <div class="col-12 col-sm-6 col-md-4 col-lg-3"><div class="box b3">C</div></div>\n' +
      '    <div class="col-12 col-sm-6 col-md-4 col-lg-3"><div class="box b4">D</div></div>\n' +
      '  </div>\n' +
      '</div>',
    cards:
      '<div class="container">\n' +
      '<div class="d-flex justify-content-between align-items-center mb-4">\n  <div><h1 class="h2 mb-1">Мої нотатки</h1><p class="text-muted mb-0">5 нотаток</p></div>\n  <a class="btn btn-primary">+ Нова нотатка</a>\n</div>\n' +
      '<div class="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4">\n' +
      CARD("Купити молоко", "2 л, 2.5%") + CARD("Урок 35: форми", "Повторити ModelForm і PRG") + CARD("Ідеї для проєкту", "Сітка карток, пошук, теги") + CARD("Подзвонити мамі", "") + CARD("Розділ про Bootstrap", "container → row → col") +
      '</div>\n</div>',
    form:
      '<div class="container">\n' +
      '<div class="row justify-content-center">\n  <div class="col-12 col-md-8 col-lg-6">\n    <div class="card shadow-sm">\n      <div class="card-header"><h1 class="h4 mb-0">Нова нотатка</h1></div>\n      <div class="card-body">\n' +
      '        <div class="mb-3">\n          <label class="form-label fw-semibold">Заголовок <span class="text-danger">*</span></label>\n          <input class="form-control" placeholder="Введіть назву нотатки...">\n          <div class="invalid-feedback d-block">Це поле обовʼязкове.</div>\n        </div>\n' +
      '        <div class="mb-3">\n          <label class="form-label fw-semibold">Зміст</label>\n          <textarea class="form-control" rows="4" placeholder="Текст нотатки..."></textarea>\n        </div>\n' +
      '        <div class="d-flex justify-content-between"><a class="btn btn-outline-secondary">Скасувати</a><button class="btn btn-primary">Створити</button></div>\n      </div>\n    </div>\n  </div>\n</div>\n</div>',
    sidebar:
      '<div class="container">\n<div class="row g-4">\n  <aside class="col-12 col-lg-3">\n    <div class="card"><div class="card-body"><h6>Фільтр</h6><input class="form-control form-control-sm" placeholder="Пошук…"></div></div>\n  </aside>\n  <section class="col-12 col-lg-9">\n    <div class="row row-cols-1 row-cols-md-2 g-4">\n' +
      CARD("Купити молоко", "2 л, 2.5%") + CARD("Урок 35: форми", "Повторити ModelForm і PRG") + CARD("Ідеї для проєкту", "Сітка карток, пошук, теги") +
      '    </div>\n  </section>\n</div>\n</div>'
  };
  var DEMO_CSS =
    ".box{background:#cfe2ff;border:1px solid #9ec5fe;border-radius:6px;padding:.6rem .5rem;font:600 14px/1.3 ui-monospace,Consolas,monospace;text-align:center}" +
    ".box.b2{background:#ffe5d0;border-color:#fecba1}.box.b3{background:#d1e7dd;border-color:#a3cfbb}.box.b4{background:#f8d7da;border-color:#f1aeb5}" +
    ".guide{background:linear-gradient(#dc3545,#dc3545) no-repeat calc(var(--bs-gutter-x,1.5rem) * .5) 0/2px 100%}";

  function bpOf(w) { var r = "xs"; BPS.forEach(function (b) { if (w >= b[1]) r = b[0]; }); return r; }

  function build(lab) {
    var preset = lab.getAttribute("data-preset") || "cards";
    var start = parseInt(lab.getAttribute("data-width") || "1100", 10);
    var html0 = PRESETS[preset] || "";
    lab.innerHTML =
      '<div class="bs-lab__bar">' +
        '<label>' + T.width + ' <input type="range" min="320" max="1440" step="10" value="' + start + '"></label>' +
        '<span class="bs-lab__dev">' +
          '<button type="button" data-w="390">📱 390</button><button type="button" data-w="768">📟 768</button>' +
          '<button type="button" data-w="1024">💻 1024</button><button type="button" data-w="1400">🖥️ 1400</button>' +
        '</span>' +
      '</div>' +
      '<div class="bs-lab__scale">' + BPS.map(function (b) { return '<span data-b="' + b[0] + '"><b>' + (b[0] === "xs" ? "—" : b[0]) + '</b>' + T.from + ' ' + b[1] + '</span>'; }).join("") + '</div>' +
      '<div class="bs-lab__info"></div>' +
      '<div class="bs-lab__view"><iframe title="Bootstrap demo" loading="lazy"></iframe></div>' +
      '<details class="bs-lab__code"><summary>' + T.edit + '</summary><textarea spellcheck="false"></textarea>' +
        '<div><button type="button" class="bs-lab__apply">' + T.apply + '</button> <button type="button" class="bs-lab__reset">' + T.reset + '</button></div></details>';
    var range = lab.querySelector("input[type=range]"), frame = lab.querySelector("iframe"),
        view = lab.querySelector(".bs-lab__view"), info = lab.querySelector(".bs-lab__info"),
        ta = lab.querySelector("textarea");
    ta.value = html0;

    function fit() {
      var w = +range.value, avail = view.clientWidth || 700, sc = Math.min(1, avail / w);
      frame.style.width = w + "px";
      frame.style.transform = "scale(" + sc + ")";
      var h = 200;
      try { h = frame.contentDocument.documentElement.scrollHeight; } catch (e) { /* ще вантажиться */ }
      frame.style.height = h + "px";
      view.style.height = Math.ceil(h * sc) + 4 + "px";
      var b = bpOf(w), bi = BPS.map(function (x) { return x[0]; }).indexOf(b);
      Array.prototype.forEach.call(lab.querySelectorAll(".bs-lab__scale span"), function (s, i) {
        s.className = i === bi ? "on" : i < bi ? "past" : "";
      });
      info.innerHTML = "<b>" + w + "px</b> · " + T.active + ": <code>" + (b === "xs" ? T.phone + " (" + T.nopref + ")" : b) + "</code> · " + T.cont + ": " + (CMAX[b] ? CMAX[b] + "px" : T.full);
    }
    function render() {
      frame.srcdoc = '<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' +
        '<link rel="stylesheet" href="' + CSS + '"><style>' + DEMO_CSS + 'body{padding:16px 0}</style></head><body class="bg-light">' + ta.value + '</body></html>';
    }
    frame.addEventListener("load", function () { fit(); setTimeout(fit, 300); });
    range.addEventListener("input", fit);
    Array.prototype.forEach.call(lab.querySelectorAll("[data-w]"), function (b) {
      b.addEventListener("click", function () { range.value = b.getAttribute("data-w"); fit(); });
    });
    lab.querySelector(".bs-lab__apply").addEventListener("click", render);
    lab.querySelector(".bs-lab__reset").addEventListener("click", function () { ta.value = html0; render(); });
    window.addEventListener("resize", fit);
    render();
    fit();
  }

  function init() {
    Array.prototype.forEach.call(document.querySelectorAll(".bs-lab:not([data-ready])"), function (lab) {
      lab.setAttribute("data-ready", "1");
      build(lab);
    });
  }
  if (window.document$ && window.document$.subscribe) window.document$.subscribe(init);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
