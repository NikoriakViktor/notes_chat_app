---
title: "Практика з Django: завдання трьох рівнів на реальному коді"
description: "Три рівні завдань на готовому застосунку: додати поле до моделі, зробити архів нотаток із сервісом і тестом, підготувати Docker до production."
---

# Практика з Django: завдання трьох рівнів на реальному коді

**Коротко.** Три рівні завдань на готовому застосунку: додати поле до моделі, зробити архів нотаток із сервісом і тестом, підготувати Docker до production. Кожне має кроки й ознаки, за якими видно, що все вийшло.

Що вже є: увесь застосунок, його архітектура й тести. Що додає ця сторінка: **завдання трьох рівнів** — змінити застосунок самому.

Практичні завдання до Notes Chat App — трьох рівнів складності.

---

## Рівень 1 — Мінімальне

Додайте нове поле до моделі `Note`, створіть і застосуйте migration, покажіть поле у detail template.

**Кроки:**

1. Додайте поле у `notes_app/models.py` (наприклад, `color = models.CharField(max_length=7, default='#808080', blank=True)`).
2. Створіть migration: `docker compose run --rm web python manage.py makemigrations`.
3. Застосуйте: `docker compose run --rm web python manage.py migrate`.
4. Покажіть поле у `templates/notes_app/note_detail.html`.

**Готово, якщо:**

- migration файл існує у `notes_app/migrations/`.
- `manage.py check` проходить без помилок.
- template відображає поле без помилок.
- Існуючі тести проходять: `docker compose run --rm web python manage.py test notes_app.tests.test_models -v 2`.

---

## Рівень 2 — Основне

Додайте archive/unarchive flow через service, view, URL і тест.

**Кроки:**

1. `Note` вже має поле `is_archived` — використайте його.
2. Додайте функцію у `notes_app/services.py` (аналог `toggle_pin`).
3. Додайте selector у `notes_app/selectors.py` для отримання архівованих нотаток.
4. Додайте view у `notes_app/views.py`.
5. Додайте URL у `notes_app/urls.py`.
6. Додайте тест у `notes_app/tests/test_services.py` або `test_views.py`.

**Готово, якщо:**

- Бізнес-логіка у `services.py` (не у view).
- Read query у `selectors.py`.
- Access rules протестовані (неможливість архівувати чужу нотатку).
- Всі існуючі тести проходять.

---

## Рівень 3 — Advanced

Відновіть async HTTP demo або підготуйте Docker до production.

### Варіант A: Async HTTP demo

Поточний стан: `async_views.py`, `async_selectors.py`, `async_services.py` відсутні у working tree.

Реалізуйте async view для списку нотаток:

- Використайте `async def note_list_async(request)`.
- ORM wrap через `database_sync_to_async`.
- Зареєструйте URL.
- Напишіть тест.

### Варіант B: Production Docker

1. `settings.py` без `SECRET_KEY` мовчки бере ключ для розробки. Зробіть так, щоб із `DJANGO_DEBUG=0` і без `SECRET_KEY` застосунок не запускався.
2. Задайте `DJANGO_ALLOWED_HOSTS` і `DJANGO_SECURE=1` та запустіть `python manage.py check --deploy`.
3. Напишіть тест: з `DJANGO_DEBUG=0` сторінка помилки 500 не показує traceback.
4. Вимкніть `--reload`: `UVICORN_RELOAD=0`.
5. Задокументуйте всі зміни.

**Готово, якщо (обидва варіанти):**

- Команда задокументована.
- Тести / checks проходять, або blocker чесно описаний.
- Існуючі features не ламаються.

---

**Далі →** [Маршрут нотаток на FastAPI](https://nikoriak.dev/news_hub/notes_tutorial/) — історія продовжується. Тарас отримав свій JSON, а Дмитро помітив, що більша частина нового коду — серіалізатори й перевірка вхідних даних, а шаблони й форми Тарасові не потрібні. Він пробує фреймворк, створений саме для API: ті самі нотатки, Pydantic-схеми замість серіалізаторів і SQLAlchemy замість Django ORM (книга News Hub).

Коротші задачі з розв'язками – у кінці кроків [3](../tutorials/03_crud_and_architecture/checkpoint.md#tasks), [4](../tutorials/04_templates_and_forms/checkpoint.md#tasks), [6](../tutorials/06_testing/checkpoint.md#try-yourself) і [7](../tutorials/07_async_django/checkpoint.md#tasks) туторіалу.
