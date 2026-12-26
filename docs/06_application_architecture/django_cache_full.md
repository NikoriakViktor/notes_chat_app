---
title: "Кешування в Django: Redis, cache_page і скидання кешу"
description: "Як увімкнути кеш у Django: CACHES, Redis, cache_page і скидання після змін. Чому не можна кешувати особисті сторінки й як це перевірити тестами."
---

# Кешування в Django: Redis, cache_page і скидання кешу

**Коротко.** Кеш зберігає готовий результат, щоб не виконувати той самий запит щоразу. У Django його вмикає `CACHES` у налаштуваннях, а на сервері з кількома процесами потрібен Redis. `@cache_page(60)` не став на особисті сторінки: інший користувач може побачити чужі дані.

**Що вже є.** Selectors Дмитра читають нотатки, і на кожному запиті виконується той самий SQL. Поки користувачів троє, це не проблема; тут — як і коли кеш допомагає і як не показати мамі застарілий список покупок.

> **Для кого:** читачі, які вже мають робочий застосунок з selectors і services ([Services та Selectors](services_selectors_full.md)) і бачать, що та сама важка робота повторюється на кожному запиті.
>
> **Головне питання глави:** коли кеш справді допомагає, як його ввімкнути в Django і як не віддавати користувачам застарілі дані.
>
> **Передумови:** [Django ORM](../03_database_and_orm/django_orm_full.md), [Services та Selectors](services_selectors_full.md), [Request Lifecycle](../02_django_core/request_lifecycle.md).
> **Рівень:** Intermediate.
> **Пов'язані глави:** [Redis та Channels](../tutorials/09_deployment/redis.md), [REST API: Django REST Framework](drf_rest_api_full.md).

!!! info "Стан коду"
    У Notes Chat App кеш **не налаштовано**: у `notes_project/settings.py` немає `CACHES`, тому Django використовує типовий `LocMemCache`, і жоден view чи selector його не викликає. Redis у проєкті вже є, але він зайнятий іншим: DB 0 — channel layer Channels, DB 1 — Celery. Код нижче — **окремий мінімальний проєкт** (Django 5.2, SQLite); його тести запущено, вивід — з реального прогону. Як те саме додати в Notes Chat App — у розділі [«Де кеш доречний у Notes Chat App»](#notes-chat-app).

---

## Яку проблему вирішує тема { #problem }

Дашборд показує «у тебе 42 нотатки, 3 закріплені». Щоб отримати ці числа, selector робить два `COUNT(*)` у базі. Користувач відкриває дашборд двадцять разів на день, нотатки змінює двічі. Вісімнадцять разів із двадцяти база рахує те саме і отримує ту саму відповідь.

Поки користувачів десять, цього ніхто не помічає. Коли їх десять тисяч, а запит не два `COUNT`, а звіт із `JOIN` по п'яти таблицях, база стає вузьким місцем.

**Кеш** — це місце, куди кладуть уже обчислену відповідь, щоб наступного разу взяти її звідти, а не рахувати знову. Ціна — дані в кеші можуть **застаріти**: у базі вже 43 нотатки, а кеш ще пам'ятає 42.

> Кешування — це завжди обмін: менше роботи на кожному запиті в обмін на ризик показати стару відповідь. Уся складність кешу — в тому, як цим ризиком керувати.

---

## Ментальна модель { #mental-model }

Кеш — це **словник із терміном придатності**, спільний для всього застосунку:

```text
ключ                    значення                    живе до
"notes:stats:7"    →    {"total": 42, "pinned": 3}  12:05:00
"views.status..."  →    готова HTTP-відповідь        12:01:00
```

Кожне читання — одна з двох ситуацій:

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef decision fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;

    R["selector: get_note_stats(user)"] --> Q{"ключ є в кеші<br>і не прострочений?"}
    Q -- "так (cache hit)" --> H["повернути значення з кешу<br>0 запитів до БД"]
    Q -- "ні (cache miss)" --> DB["порахувати в БД"]
    DB --> S["покласти в кеш на N секунд"]
    S --> RET["повернути значення"]

    class R step
    class Q decision
    class H success
    class DB,S,RET warning
```

Три питання, на які треба відповісти для кожного кешованого значення:

| Питання | Приклад відповіді |
|---|---|
| **Що** кешуємо і який **ключ**? | лічильники нотаток; ключ `notes:stats:<user_id>` — у кожного користувача свої |
| **Скільки** живе значення (TTL)? | 5 хвилин: довше — частіше застарілі числа, коротше — менше користі |
| **Хто і коли** його видаляє? | `services.create_note` після створення нотатки |

---

## Рівні кешування в Django { #levels }

Django дає кеш на чотирьох рівнях — від найгрубішого до найточнішого:

| Рівень | Як | Що кешується | Коли доречно |
|---|---|---|---|
| Увесь сайт | `UpdateCacheMiddleware` + `FetchFromCacheMiddleware` | кожна GET-відповідь | публічний сайт без входу; для застосунку з користувачами майже ніколи |
| Один view | `@cache_page(60)` | готова HTTP-відповідь view | сторінка однакова для всіх: публічний статус, лендинг, RSS |
| Фрагмент шаблону | `{% cache 300 sidebar request.user.pk %}` | шматок HTML | важкий блок на сторінці, яка в цілому персональна |
| Низькорівневий API | `cache.get` / `cache.set` / `cache.get_or_set` | будь-яке Python-значення | результат selector-а, відповідь зовнішнього API, обчислення |

Для застосунку, де кожен користувач бачить свої дані, найкорисніший — **низькорівневий API в selectors**: ти сам обираєш ключ (з `user_id`), час життя і момент видалення.

---

## Налаштування: `CACHES` { #settings }

Кеш вмикається в `settings.py`. Якщо `CACHES` не задано, Django бере `LocMemCache`:

```python
# settings.py — так поводиться Django без CACHES
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "api-demo",
    }
}
```

Основні бекенди:

| Бекенд | Де живуть дані | Спільний для кількох процесів? | Для чого |
|---|---|---|---|
| `locmem.LocMemCache` | пам'ять **одного** процесу | ні | розробка, тести |
| `redis.RedisCache` (вбудований з Django 4.0) | Redis | так | production |
| `memcached.PyMemcacheCache` | Memcached | так | production, якщо вже є Memcached |
| `db.DatabaseCache` | таблиця в БД | так | коли немає ні Redis, ні Memcached |
| `filebased.FileBasedCache` | файли на диску | так, на одному сервері | рідко |
| `dummy.DummyCache` | ніде | — | вимкнути кеш, не змінюючи код |

!!! warning "LocMemCache у production"
    Uvicorn з `--workers 4` — це чотири процеси, і в кожного **свій** `LocMemCache`. Service у процесі 1 видаляє ключ, а процес 3 і далі віддає старе значення. Для кількох процесів потрібен спільний кеш — Redis.

Redis-кеш для проєкту, де Redis уже використовують Channels (DB 0) і Celery (DB 1), — окрема база, щоб `cache.clear()` не знищив черги:

```python
# settings.py — Redis як кеш, окрема DB 2
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": "redis://redis:6379/2",
        "TIMEOUT": 300,               # TTL за замовчуванням, секунд
        "KEY_PREFIX": "notes",        # префікс до кожного ключа
    }
}
```

Вбудованому `RedisCache` потрібен пакет `redis` (у Notes Chat App він уже стоїть як залежність `channels-redis` і `celery[redis]`).

---

## Мінімальний незалежний приклад { #example }

Проєкт `api_project` з одним застосунком `notes`: модель `Note(user, title, is_pinned)`, selector і service, як у Notes Chat App.

### Selector з кешем

```python
# notes/selectors.py
from django.core.cache import cache

from .models import Note

STATS_TIMEOUT = 300  # 5 хвилин


def stats_key(user_id):
    return f"notes:stats:{user_id}"


def get_note_stats(user):
    """Лічильники для дашборду. Перший виклик — запит у БД, далі — кеш."""
    def compute():
        notes = Note.objects.filter(user=user)
        return {"total": notes.count(), "pinned": notes.filter(is_pinned=True).count()}

    return cache.get_or_set(stats_key(user.pk), compute, STATS_TIMEOUT)
```

- `cache.get_or_set(key, default, timeout)` — якщо ключ є, повертає значення; якщо ні — викликає `compute()`, кладе результат у кеш і повертає його.
- Ключ містить `user.pk`: без нього всі користувачі бачили б лічильники того, хто відкрив дашборд першим. Це не лише баг, а й **витік даних**.
- Функція-ключ `stats_key()` винесена окремо, бо той самий ключ потрібен service-у.

### Service видаляє застарілий ключ

```python
# notes/services.py
from django.core.cache import cache

from .models import Note
from .selectors import stats_key


def create_note(*, user, title, is_pinned=False):
    note = Note.objects.create(user=user, title=title, is_pinned=is_pinned)
    cache.delete(stats_key(user.pk))  # дані змінились → старі лічильники більше не правда
    return note
```

Це головне правило: **хто змінює дані, той видаляє кеш, що від них залежить.** Не оновлює, а видаляє — наступне читання саме порахує свіже значення. Тому кеш і живе поруч із selectors/services, а не у views: усі зміни вже проходять через services, отже є одне місце для `cache.delete`.

### Кеш цілої відповіді view

```python
# notes/views.py
from django.http import JsonResponse
from django.views.decorators.cache import cache_page

from .models import Note


@cache_page(60)
def public_status(request):
    """Публічна сторінка, однакова для всіх: кешуємо цілу відповідь на 60 с."""
    return JsonResponse({"notes_total": Note.objects.count()})
```

`@cache_page` будує ключ з URL і заголовків запиту. Видалити його вручну незручно, тож тут покладаємось лише на TTL: 60 секунд сторінка може показувати старе число.

### Тести: доводимо, що кеш працює

```python
# notes/tests.py
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from . import selectors, services


class CacheTests(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user("alice", password="x")
        services.create_note(user=self.alice, title="перша")

    def test_second_call_hits_cache(self):
        with self.assertNumQueries(2):
            selectors.get_note_stats(self.alice)
        with self.assertNumQueries(0):
            self.assertEqual(selectors.get_note_stats(self.alice), {"total": 1, "pinned": 0})

    def test_service_invalidates(self):
        selectors.get_note_stats(self.alice)
        services.create_note(user=self.alice, title="друга", is_pinned=True)
        self.assertEqual(selectors.get_note_stats(self.alice), {"total": 2, "pinned": 1})

    def test_cache_page_serves_stale_response(self):
        first = self.client.get("/status/").json()
        services.create_note(user=self.alice, title="третя")
        second = self.client.get("/status/").json()
        self.assertEqual(first, second)  # 60 с бачимо стару відповідь — це ціна кешу
```

`assertNumQueries(0)` — найпереконливіший доказ: другий виклик selector-а не дійшов до бази. `cache.clear()` у `setUp` — обов'язковий: кеш, на відміну від тестової БД, **не відкочується** між тестами.

```text
$ python manage.py test notes.tests.CacheTests -v 2
test_cache_page_serves_stale_response (notes.tests.CacheTests.test_cache_page_serves_stale_response) ... ok
test_second_call_hits_cache (notes.tests.CacheTests.test_second_call_hits_cache) ... ok
test_service_invalidates (notes.tests.CacheTests.test_service_invalidates) ... ok
```

Ці тести разом із тестами JWT з глави [JWT і токени для API](../07_auth_and_security/jwt_tokens_full.md) — один прогін: `Ran 8 tests ... OK` (Django 5.2.20, DRF 3.18.3, SQLite).

---

## Історія: Тарас бачить кабінет Олени { #story-levels }

Кеш лічильників працює, і Дмитро входить у смак: «А чому б не закешувати одразу весь сайт?» У документації для цього є два готові middleware. Він додає їх у `MIDDLEWARE`, ставить першим той, що читає, останнім той, що пише, бо так звучить логічно. Відкриває сторінку двічі: другого разу view не виконується. Працює!

Увечері пише Тарас:

— Я зайшов у свій кабінет, а там написано «Кабінет: olena». Це я тепер твоя мама?

Щоб зрозуміти, що сталося, Дмитро збирає маленький проєкт (Django 5.2.20, redis-py 8.2.1, Redis 7) і проходить усі рівні кешу по черзі. Виводи нижче — з його запусків.

### Весь сайт: чому «той, що пише» стоїть першим { #middleware-order }

```python
# settings.py — правильний порядок
MIDDLEWARE = [
    "django.middleware.cache.UpdateCacheMiddleware",      # перший: ПИШЕ в кеш
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.cache.FetchFromCacheMiddleware",   # останній: ЧИТАЄ з кешу
]
CACHE_MIDDLEWARE_SECONDS = 300
CACHE_MIDDLEWARE_KEY_PREFIX = "pages"
```

Згадай [життєвий цикл запиту](../02_django_core/request_lifecycle.md): запит іде списком згори вниз, а відповідь повертається знизу вгору. Тому `UpdateCacheMiddleware`, перший у списку, бачить відповідь **останнім** — коли решта middleware вже дописали свої заголовки.

```mermaid
sequenceDiagram
    participant C as Клієнт
    participant U as UpdateCache
    participant S as Session
    participant F as FetchFromCache
    participant V as view
    C->>U: GET /me/ (Олена)
    U->>S: запит
    S->>F: запит
    F->>V: у кеші немає (MISS)
    V-->>F: «Кабінет: olena»
    F-->>S: відповідь
    S-->>U: + Vary: Cookie
    U-->>C: зберегти окремо для цієї cookie і віддати
```

??? question "Подумай: який саме заголовок побачить `UpdateCacheMiddleware`, якщо стоїть першим, і не побачить, якщо стоїть останнім?"
    `Vary: Cookie`. Його дописує `SessionMiddleware`, коли view звертався до сесії. Для кешу це означає: «ця відповідь залежить від cookie, зберігай окрему копію для кожної». Хто пише в кеш раніше за `SessionMiddleware`, той цього не знає і зберігає одну копію на всіх.

Дмитро запускає обидва порядки. Олена відкриває `/me/`, за нею Тарас:

```text
== правильно: Update перший, Fetch останній
  GET /me/ olena
    view виконується
    Кабінет: olena | Vary: Cookie
  GET /me/ taras
    view виконується
    Кабінет: taras | Vary: Cookie

== навпаки: Fetch перший, Update останній
  GET /me/ olena
    view виконується
    Кабінет: olena | Vary: Cookie
  GET /me/ taras
    Кабінет: olena | Vary: None
```

Ось і Тарасове повідомлення: view для нього навіть не виконався. А на публічній сторінці обидва порядки поводились однаково, тому перевірка «відкрив двічі» нічого не показала.

### Одна view: `@cache_page` — звичайний декоратор { #cache-page-decorator }

«Гаразд, тоді лише одну view», — вирішує Дмитро. `@cache_page(60)` — не магія, а той самий декоратор Python:

```python
@cache_page(60)
def public_status(request): ...

# те саме:
public_status = cache_page(60)(public_status)
```

??? question "Подумай: якщо поставити `@login_required` зовні, чи безпечно кешувати під ним персональну сторінку?"
    Ні. `login_required` перевіряє, **чи** ти увійшов, а кеш не знає, **хто** ти. Обидва порядки декораторів дають той самий витік:

    ```text
    == cache_page зовні login_required
       olena
        view виконується
       -> Кабінет: olena
       taras
       -> Кабінет: olena

    == login_required зовні cache_page
       olena
        view виконується
       -> Кабінет: olena
       taras
       -> Кабінет: olena
    ```

    `SessionMiddleware` дописує `Vary: Cookie` вже **після** декоратора, тож `cache_page` його не бачить.

Сказати про cookie можна самому — `@vary_on_cookie` під `@cache_page`:

```python
@login_required
@cache_page(60)
@vary_on_cookie
def me(request): ...
```

```text
== + vary_on_cookie
   olena
    view виконується
   -> Кабінет: olena
   taras
    view виконується
   -> Кабінет: taras
```

Витоку немає. Але сторінку важко очистити вручну, а забутий рядок знову покаже чужі дані. Для персонального краще наступні два рівні.

### Фрагмент шаблону: ключ видно в тегу { #template-fragment }

У кабінеті мами важкий лише блок статистики. Його й кешуємо:

```django
{% load cache %}
<h1>Мій кабінет</h1>

{% cache 300 user_statistics request.user.pk %}
    <p>Кількість нотаток: {{ count }}</p>
{% endcache %}
```

300 — час життя, `user_statistics` — ім'я фрагмента, решта аргументів робить ключ унікальним. Три рендери: користувач 1 з `count=42`, він же з `count=43`, користувач 2 з `count=7`. Перше число — частина поза кешем:

```text
1|42 2|42 3|7
```

Другий рендер показав старі 42, а користувач 2 отримав свої 7. Видалити фрагмент із service можна за тим самим ім'ям:

```python
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key

cache.delete(make_template_fragment_key("user_statistics", [user.pk]))
```

Після видалення той самий шаблон показав `43`.

!!! note "Кеш фрагмента не скасовує запит"
    Якщо view порахувала `count` і передала в шаблон, база вже попрацювала: зекономлено лише рендер. Щоб зекономити й запит, передай лінивий QuerySet або функцію, яку шаблон викличе всередині `{% cache %}`, чи кешуй у selector.

### Дані: Cache-Aside і `on_commit` { #on-commit }

Те, що робить `get_note_stats` [вище](#example), має назву — **Cache-Aside**: спершу спитай кеш, немає — порахуй і поклади. Лишилося одне слабке місце: коли саме видаляти ключ.

??? question "Подумай: service у транзакції змінив нотатку і видалив ключ, але `COMMIT` ще не було. У цю мить кабінет відкриває інший запит. Що потрапить у кеш?"
    Старе значення. Інший запит не бачить незафіксованих змін: він рахує старі числа і кладе їх у щойно спорожнений кеш. Потім відбувається `COMMIT`, а старі числа живуть до кінця TTL.

`transaction.on_commit` відкладає видалення до успішного `COMMIT`:

```python
from django.db import transaction


@transaction.atomic
def create_note(*, user, title, is_pinned=False):
    note = Note.objects.create(user=user, title=title, is_pinned=is_pinned)
    transaction.on_commit(lambda: cache.delete(stats_key(user.pk)))
    return note
```

```text
одразу до commit: None
одразу після commit: None
on_commit до commit: старе
on_commit після commit: None
rollback: старе
```

Останній рядок теж правильний: транзакцію відкочено, дані не змінились, і видаляти нічого. Поза транзакцією `on_commit` виконує функцію одразу.

!!! warning "Тести"
    `TestCase` загортає тест у транзакцію, якої ніколи не фіксує, тож `on_commit` мовчить. Загорни виклик service у `with self.captureOnCommitCallbacks(execute=True):`.

### Сесії теж можуть жити в Redis { #cached-sessions }

Кожен запит користувача, який увійшов, читає його сесію з таблиці `django_session`. Один рядок у `settings.py` прибирає цей `SELECT`:

```python
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
```

`cached_db` пише сесію і в базу, і в кеш, а читає спершу з кешу. Дмитро дивиться, до яких таблиць іде `GET /me/`:

```text
кеш є: ['auth_user']
після cache.clear(): ['django_session', 'auth_user']
ще раз: ['auth_user']
```

Після `cache.clear()` ніхто не вийшов із системи: сесію прочитано з бази і знову покладено в кеш. З `backends.cache` (лише кеш) очищення розлогінило б усіх.

### Один інтерфейс, різні сховища { #cache-abstraction }

Middleware, декоратор, тег і selector звертаються до одного `django.core.cache`, а він — до того бекенда, який названо в `CACHES`:

```mermaid
flowchart TD
    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    M["middleware"] --> API["Django Cache API"]
    D["@cache_page"] --> API
    T["{% cache %}"] --> API
    S["selector, service"] --> API
    API --> R["Redis"]
    API --> MC["Memcached"]
    API --> L["пам'ять процесу"]
    class M,D,T,S step
    class API success
    class R,MC,L step
```

Redis — сховище, Cache API — абстракція, middleware і декоратор — способи її застосувати. Саме тому Дмитро пише код на `LocMemCache`, а на сервері вмикає Redis, не чіпаючи selectors.

| Ідея | Де вона тут |
|---|---|
| Decorator | `cache_page(60)(view)` додає поведінку, не змінюючи view |
| Chain of Responsibility | `FetchFromCacheMiddleware` може відповісти сам і не пустити запит далі |
| Strategy | бекенд обирають у `CACHES`, код той самий |
| Dependency Inversion | selector залежить від `cache`, а не від клієнта Redis |

> **Правило.** Публічне й однакове для всіх — `@cache_page`. Персональне — ключ з `user_id` у selector або фрагмент з `request.user.pk`. Весь сайт — лише `UpdateCache` першим, `FetchFromCache` останнім, і перевіряй **двома різними користувачами**, а не двома оновленнями сторінки.

---

## Де кеш доречний у Notes Chat App { #notes-chat-app }

Кандидати — ті місця, де багато однакових читань і рідкі зміни:

| Місце | Що кешувати | Ключ | Хто видаляє |
|---|---|---|---|
| лічильники на дашборді | словник чисел із selector-а | `notes:stats:<user_id>` | services створення, видалення, архівування, закріплення нотаток |
| список тегів користувача у формах | `list(...values("id", "name"))` | `notes:tags:<user_id>` | services створення й видалення тегів |
| публічна сторінка без входу | уся відповідь | `@cache_page` | лише TTL |

Що **не** кешувати:

- **Повідомлення чату** — вони вже йдуть через WebSocket у реальному часі; кеш лише додав би затримку.
- **Нагадування для toast'ів** (`/reminders/check/`) — Celery змінює `is_sent` без service-ів HTML-частини, тож легко забути видалити ключ, і toast покажеться двічі.
- **Окрему нотатку** — `get_note_detail` уже один запит за первинним ключем; кеш не прискорить, а перевірку доступу ускладнить.

Порядок, щоб додати кеш у проєкт:

1. `CACHES` з `RedisCache` на DB 2 (див. [Налаштування](#settings)); у локальному запуску без `REDIS_URL` — `LocMemCache`, так само як channel layer обирає `InMemoryChannelLayer`.
2. Ключ і `cache.get_or_set` — у selector.
3. `cache.delete` — у **кожному** service, що змінює ці дані.
4. Тест з `assertNumQueries(0)` і тест, що після service-а значення свіже.

---

## Типові помилки { #mistakes }

### 1. Ключ без `user_id`

```python
cache.get_or_set("notes:stats", compute, 300)   # ❌ одне значення на всіх
```

Перший користувач заповнює кеш, решта п'ять хвилин бачать **його** числа. Для персональних даних ключ завжди містить ідентифікатор власника.

### 2. `@cache_page` на персональній сторінці

`@cache_page` на `dashboard` з `@login_required` закешує сторінку першого користувача і покаже її іншим — [доведено запуском](#cache-page-decorator). Персональні сторінки кешують фрагментами з `request.user.pk` у ключі або через низькорівневий API.

### 3. Забули видалити ключ в одному з service-ів

Створення видаляє кеш, а архівування — ні. Лічильник «застрягає» до кінця TTL. Тому ключ будує одна функція (`stats_key`), і пошук по коду `stats_key(` показує всі місця, де вона має бути.

### 4. `LocMemCache` з кількома воркерами

Локально все працює, у Docker з `--workers 4` дані «то свіжі, то старі» — залежно від того, який процес відповів. Див. [попередження вище](#settings).

### 5. Кешують лінивий QuerySet

`cache.set(key, Note.objects.filter(user=user))` серіалізує QuerySet з усіма об'єктами моделі — повільно і крихко при зміні моделі. Кешують прості дані: `list(qs.values(...))`, словники, числа.

### 6. Тести «то падають, то ні»

Кеш не очищується між тестами, як БД. Без `cache.clear()` у `setUp` тест бачить значення, покладене попереднім тестом.

---

## Debugging { #debugging }

```python
>>> from django.core.cache import cache
>>> cache.get("notes:stats:1")          # що зараз у кеші
>>> cache.delete("notes:stats:1")       # видалити один ключ
>>> cache.clear()                        # видалити все в цьому кеші
```

- **Django Debug Toolbar** (у Notes Chat App уже підключений) має панель **Cache**: скільки звернень до кешу, hit чи miss, які ключі.
- `redis-cli -n 2 KEYS 'notes:*'` — подивитись ключі в Redis (лише локально; на production `KEYS` блокує Redis, там — `SCAN`).
- Якщо дані «застарілі» — спочатку `cache.clear()`. Зникла проблема → шукай service, який не видаляє ключ.

---

## Security implications { #security }

- **Ключ визначає, хто побачить значення.** Помилка в ключі — це витік чужих даних, а не просто баг. Персональні значення — лише з `user_id` у ключі.
- **Права перевіряються до кешу, а не замість нього.** Selector спершу обмежує дані користувачем, потім кешує результат саме для нього.
- **Redis без пароля в мережі** — будь-хто, хто до нього дістанеться, прочитає кеш. Redis у Docker Compose не публікує порт назовні — так і має лишатися.

---

## Performance implications { #performance }

- **Спершу виміряй.** Кеш на запит, що займає 2 мс, додає складності без користі. Debug Toolbar показує, які запити справді повільні.
- **Спершу — оптимізація запитів.** N+1 лікують `select_related`/`prefetch_related`, а не кешем ([Індекси](../03_database_and_orm/indexing_deep_full.md), [Django ORM](../03_database_and_orm/django_orm_full.md)).
- **Cache stampede.** Популярний ключ протух — і сто запитів одночасно рахують його в БД. Для більшості навчальних і малих проєктів це не проблема; рішення — довший TTL і фонове оновлення через Celery.

---

## Контрольні питання { #questions }

1. Чим `cache.get_or_set` відрізняється від пари `cache.get` + `cache.set`?
2. Чому ключ лічильників містить `user.pk`? Що станеться без нього?
3. Чому кеш видаляють у service, а не у view?
4. Чому `LocMemCache` не підходить для Uvicorn з кількома воркерами?
5. Коли доречний `@cache_page`, а коли — ні?
6. Навіщо `cache.clear()` у `setUp` тестів?
7. Чому для кешу Notes Chat App варто взяти окрему базу Redis?

??? success "Відповіді"

    1. Те саме за змістом, але в одному виклику: повертає значення, а за його відсутності обчислює, кладе в кеш і повертає. Менше коду й менше шансів забути `set`.
    2. Кеш спільний для всього застосунку. Без `user.pk` у ключі всі користувачі отримали б значення того, хто першим заповнив кеш, — це витік даних.
    3. Усі зміни даних проходять через services, тож там одне місце для видалення. Views бувають різні (HTML, API, адмінка), і кожна могла б забути.
    4. У кожного процесу свій `LocMemCache`: видалення ключа в одному процесі не видаляє його в інших.
    5. Коли відповідь однакова для всіх і застарілість на TTL прийнятна. Ні — для персональних сторінок.
    6. Кеш не відкочується між тестами, як тестова БД; значення з попереднього тесту зламає наступний.
    7. DB 0 зайнята Channels, DB 1 — Celery. `cache.clear()` у спільній базі видалив би черги й групи каналів.

---

## Що читати далі { #next }

- [Services та Selectors](services_selectors_full.md) — де живуть читання й зміни, а отже — кеш і його видалення.
- [Redis та Channels](../tutorials/09_deployment/redis.md) — як Redis уже працює в проєкті.
- [JWT і токени для API](../07_auth_and_security/jwt_tokens_full.md) — друга частина того самого мінімального проєкту.
- Документація: [Django's cache framework](https://docs.djangoproject.com/en/5.2/topics/cache/).

---

**Далі →** [Django Ninja](django_ninja_templates_full.md) — останній розділ частини: альтернатива DRF для API на Django і HTML-відповіді через той самий шар.
