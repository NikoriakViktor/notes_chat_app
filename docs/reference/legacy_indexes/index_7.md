# Асинхронний Django: від основ до production

> Серія навчальних документів про Python і Django.
> Тема: асинхронне програмування — від Python asyncio до реальних Django-проєктів.

---

## Для кого цей розділ

Цей розділ для тебе, якщо:

- ти вже знаєш базовий Python (функції, класи, цикли);
- ти почав вивчати Django і розумієш, що таке view, ORM, request/response;
- ти чув слово "async" але ще не до кінця розумієш, навіщо воно і як працює.

Після цього розділу ти розумітимеш не просто синтаксис, а **чому** async існує і **коли** його справді варто використовувати.

---

## Карта розділу

```mermaid
flowchart TD
    A["01 — Sync vs Async<br>Чому існує асинхронність?"] --> B["02 — asyncio<br>Як Python виконує async-код?"]
    B --> C["03 — ASGI<br>Як Django отримує async-підтримку?"]
    C --> D["04 — Django Async Views<br>Як писати async views?"]
    D --> E["05 — Async ORM<br>Чому ORM не стає async автоматично?"]
    E --> F["06 — sync_to_async<br>Як з'єднати sync і async світи?"]
    F --> G["07 — Async HTTP Clients<br>Як правильно робити зовнішні запити?"]
    G --> H["08 — Benchmarking<br>Як об'єктивно порівняти sync і async?"]
    H --> I["09 — Use Cases<br>Коли async справді потрібен?"]

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;

    class A,B,C,D,E,F,G,H step;
    class I success;
```

---

## Таблиця файлів

| № | Файл | Тема | Що читач зрозуміє |
|---|------|------|---------------------|
| 1 | [01_sync_vs_async.md](../../09_async_and_realtime/async_01_sync_vs_async_full.md) | Синхронне vs асинхронне виконання | Навіщо існує async і що таке blocking |
| 2 | [02_asyncio.md](../../09_async_and_realtime/async_02_asyncio_full.md) | Python asyncio | Як coroutine, await і event loop працюють разом |
| 3 | [03_asgi.md](../../09_async_and_realtime/async_03_asgi_full.md) | WSGI та ASGI | Чому Django потребує ASGI для справжнього async |
| 4 | [04_django_async_views.md](../../09_async_and_realtime/async_04_django_async_views_full.md) | Django Async Views | Як писати async def view і коли це корисно |
| 5 | [05_async_orm.md](../../09_async_and_realtime/async_05_async_orm_full.md) | Async ORM | Чому async view не робить ORM автоматично асинхронним |
| 6 | [06_sync_to_async.md](../../09_async_and_realtime/async_06_sync_to_async_full.md) | sync_to_async | Як безпечно з'єднати sync і async код у Django |
| 7 | [07_async_http_clients.md](../../09_async_and_realtime/async_07_async_http_clients_full.md) | Async HTTP Clients | Чому `requests` блокує і як використовувати `httpx` |
| 8 | [08_benchmarking.md](../../09_async_and_realtime/async_08_benchmarking_full.md) | Benchmarking | Як правильно вимірювати performance sync vs async |
| 9 | [09_async_use_cases.md](../../09_async_and_realtime/async_09_async_use_cases_full.md) | Real-world Use Cases | Коли async справді потрібен, а коли ні |

---

## Рекомендований порядок читання

**Читай по порядку** — від `01` до `09`. Кожен наступний документ спирається на попередній.

Якщо хочеш тільки практику Django — пропусти глибокий asyncio і читай:
`01` → `03` → `04` → `05` → `06` → `09`

---

## Що потрібно знати перед початком

- [ ] Базовий синтаксис Python: функції, класи, цикли, словники
- [ ] Що таке Django view (хоча б мінімально)
- [ ] Що таке HTTP request / response
- [ ] Що таке база даних і ORM (на рівні `User.objects.get(id=1)`)

---

## Що вмітимеш після проходження

- [ ] Пояснити різницю між sync і async виконанням
- [ ] Написати async def view у Django
- [ ] Правильно робити async ORM-запити (`aget`, `async for`)
- [ ] Обгорнути sync-код через `sync_to_async`
- [ ] Робити кілька зовнішніх API-запитів паралельно через `httpx` і `gather`
- [ ] Розуміти, коли async дійсно потрібен, а коли це overengineering

---

## Важливе попередження

> **Async ≠ "завжди швидше".**
>
> Асинхронність — це інструмент для конкретних задач. Якщо ти додаєш `async def` скрізь без розуміння — ти не покращуєш код, а додаєш складність.
>
> Цей розділ пояснить, **коли** цей інструмент справді потрібен.
