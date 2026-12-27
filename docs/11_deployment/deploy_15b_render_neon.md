---
title: "Деплой Django безкоштовно: Render і PostgreSQL від Neon"
description: "Django-проєкт можна викласти в інтернет без оплати: застосунок працює на Render, а база PostgreSQL – у Neon."
---

# Деплой Django безкоштовно: Render і PostgreSQL від Neon

**Коротко.** Django-проєкт можна викласти в інтернет без оплати: застосунок працює на Render, а база PostgreSQL – у Neon. Потрібні репозиторій на GitHub, адреса бази та кілька змінних середовища. На безкоштовному плані сайт засинає без відвідувачів.

**Що вже є.** Застосунок запускається однією командою через [Docker Compose](deploy_15_docker_compose_full.md). Що додає ця сторінка: **адресу в інтернеті**, яку можна надіслати мамі або другові, без власного сервера й без оплати.

---

## Ноутбук закрили, і сайт зник

Олена дзвонить: «Список покупок не відкривається». Дмитро дивиться на свій ноутбук: він у рюкзаку, вимкнений. Застосунок жив на ньому, тож разом із ним і заснув.

Потрібен комп'ютер, який увімкнений завжди. Орендувати сервер заради одного списку покупок поки що шкода. Є платформи, які запускають контейнер самі: даєш їм репозиторій, а вони збирають образ за `Dockerfile` і видають адресу з HTTPS.

!!! question "Як думаєш: скільки сервісів із docker-compose.yml доведеться нести в хмару?"
    У Compose їх шість: `db`, `redis`, `web`, `nginx`, `celery-worker`, `celery-beat`. Подивись на кожен і спитай: що зламається, якщо його не буде?

??? success "Перевір себе"
    | Сервіс | Навіщо він у Compose | У хмарі для однієї копії |
    |---|---|---|
    | `web` | сам застосунок | **потрібен** |
    | `db` | нотатки, користувачі, чат | **потрібен**, але як окремий сервіс |
    | `nginx` | HTTPS, статика, проксі | HTTPS і проксі дає платформа, статику віддає `asgi.py` |
    | `redis` | передає чат між кількома копіями `web` | копія одна, тож вистачає пам'яті процесу (`InMemoryChannelLayer`) |
    | `celery-worker` | фонові задачі | `CELERY_TASK_ALWAYS_EAGER=1`: задачу виконує сам `web` |
    | `celery-beat` | щохвилини шукає нагадування | без нього не буде запуску за розкладом |

    Лишаються два: **застосунок і база**.

```mermaid
flowchart LR
    U["Олена<br>з телефона"] -->|HTTPS, WebSocket| R["Render<br>контейнер web"]
    R -->|"DATABASE_URL, SSL"| N[("Neon<br>PostgreSQL")]
    G["GitHub<br>репозиторій"] -->|"git push"| R

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    class U,G step;
    class R,N success;
```

### Чому база не там само, де застосунок

Render уміє створити й PostgreSQL. Але його безкоштовна база [зникає через 30 днів](https://render.com/docs/free#30-day-limit) разом із нотатками. Диск контейнера теж не вихід: він [очищується](https://render.com/docs/free#local-files-lost-on-redeploy) за кожного перезапуску. Тому база живе в Neon: його безкоштовний тариф [не має кінцевого терміну](https://neon.com/pricing).

---

## Перша спроба: адреса бази, яка не підійшла

Дмитро створив базу в Neon і вставив її адресу в `DATABASE_URL`. Локально все працювало, а тут застосунок упав ще до старту:

```text
AttributeError: 'NoneType' object has no attribute 'group'
```

Ось дві адреси, стара й нова:

```text
postgres://notes_user:notes_pass@db:5432/notes_db
postgresql://alex:p%40ss@ep-cool-darkness-a1b2c3d4.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
```

А це рядок, який їх розбирав:

```python
re.match(r"postgres://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)", url)
```

🤔 **Як думаєш:** скільки відмінностей між адресами цей вираз не переживе?

??? success "Перевір себе"
    1. Схема `postgresql://`, а не `postgres://`.
    2. Немає порту: `:(\d+)` нічого не знаходить.
    3. Після `?` стоять параметри з'єднання. Навіть якби решта збіглася, вони потрапили б у назву бази.
    4. Знак `@` у паролі записано як `%40`, і його треба розкодувати.

    Вираз не збігся, `re.match` повернув `None`, а `None.group(...)` дав ту саму помилку. Вона нічого не каже про адресу, тому й збиває з пантелику.

Адреса бази – це звичайний URL, а для URL у стандартній бібліотеці є [`urlsplit`](https://docs.python.org/3/library/urllib.parse.html):

```python
>>> from urllib.parse import parse_qsl, unquote, urlsplit
>>> parts = urlsplit(url)
>>> parts.hostname, parts.port, parts.path
('ep-cool-darkness-a1b2c3d4.eu-central-1.aws.neon.tech', None, '/neondb')
>>> unquote(parts.password)
'p@ss'
>>> dict(parse_qsl(parts.query))
{'sslmode': 'require', 'channel_binding': 'require'}
```

Порту немає – беремо 5432, стандартний для PostgreSQL. Параметри передаємо в [`OPTIONS`](https://docs.djangoproject.com/en/5.2/ref/databases/#postgresql-connection-settings): `sslmode=require` означає «лише зашифроване з'єднання», і губити цю вимогу дорогою не можна. Повний код – у [`notes_project/database_url.py`](https://github.com/NikoriakViktor/notes_chat_app/blob/main/notes_project/database_url.py), а тести до нього – у `notes_app/tests/test_deploy.py`.

---

## Крок 1. База в Neon

1. Зареєструйся на [neon.com](https://neon.com/) і створи проєкт. Регіон – **AWS Europe Central 1 (Frankfurt)**: застосунок стоятиме теж у Франкфурті, і запити до бази будуть короткими.
2. Натисни **Connect** і **вимкни** перемикач *Connection pooling*.
3. Скопіюй адресу `postgresql://…`. У ній пароль, тож у репозиторій, чат чи скриншот вона не потрапляє.

??? question "Чому без pooling?"
    Адреса з `-pooler` веде через PgBouncer, який роздає небагато з'єднань багатьом клієнтам. У нас клієнт один. А для міграцій [Neon радить пряму адресу](https://neon.com/docs/guides/django), і наш контейнер запускає `migrate` за кожного старту.

## Крок 2. Застосунок на Render

Усе, що Render має знати, записано у файлі [`render.yaml`](https://github.com/NikoriakViktor/notes_chat_app/blob/main/render.yaml) в корені репозиторію: Docker, безкоштовний тариф, Франкфурт, змінні середовища. Такий файл Render називає [Blueprint](https://render.com/docs/infrastructure-as-code).

=== "Хочу спробувати книжковий застосунок"

    [Розгорнути на Render](https://render.com/deploy?repo=https://github.com/NikoriakViktor/notes_chat_app){ .md-button .md-button--primary }

=== "У мене свій fork"

    1. На [dashboard.render.com](https://dashboard.render.com/) увійди через GitHub.
    2. **New → Blueprint**, вибери свій репозиторій.
    3. Render сам знайде `render.yaml`.

Render запитає одне значення – `DATABASE_URL`. Встав адресу з кроку 1 і натисни **Deploy Blueprint**.

## Крок 3. Дочекайся старту

У журналі (**Logs**) мають з'явитися рядки з `entrypoint.sh`:

```text
[entrypoint] Applying database migrations...
[entrypoint] Collecting static files...
[entrypoint] Seeding demo data with args: --force --reset
[entrypoint] Starting ASGI web server on port 10000...
```

Адреса сервісу стоїть угорі сторінки: `https://<назва>.onrender.com`. Прописувати її в `ALLOWED_HOSTS` не треба: Render передає її у змінній [`RENDER_EXTERNAL_HOSTNAME`](https://render.com/docs/environment-variables), і `settings.py` додає її сам.

## Крок 4. Перевір, що все живе

- [ ] Сторінка входу відкривається через `https://` і показує демо-логіни.
- [ ] `demo_olena` / `demo1234` бачить нотатки й список «Продукти на тиждень».
- [ ] `demo_dmytro` в іншому браузері відкриває чат `demo_сім'я`. Повідомлення Олени з'являється в нього без оновлення сторінки.
- [ ] Реєстрація створює акаунт, у якому вже є кілька записів, а «Нова група» – групу.
- [ ] `/admin/` пускає `demo_admin` лише переглядати.
- [ ] `/api/notes/` після входу показує ті самі нотатки через REST API.

---

## Що змінити для справжніх нотаток

`render.yaml` налаштовано як демо-стенд: паролі відомі всім, а записи демо-персонажів повертаються до початкових за кожного старту. Для себе й родини відкрий на Render **Environment** і зміни:

| Змінна | Значення | Що зміниться |
|---|---|---|
| `SEED_DEMO_DATA` | `0` | демо-дані більше не створюються |
| `SEED_DEMO_RESET` | `0` | ніщо не стирається під час старту |
| `DEMO_LOGIN` | `0` | сторінка входу без підказки |
| `CREATE_SUPERUSER` | `1` | створити адміністратора |
| `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD` | свої | без них буде `admin` / `admin12345` |

!!! danger "Демо-акаунти самі не зникнуть"
    Якщо стенд уже запускався як демо, у базі лишилися `demo_*` з паролем `demo1234`. Видали їх в адмінці або почни з нової бази.

Реєстрація на сайті відкрита для всіх. Чужих нотаток новий користувач не бачить, але акаунт створити може.

## Чого безкоштовний варіант не вміє

- **Спить.** Після 15 хвилин без запитів Render зупиняє контейнер, а перше відкриття потім триває [близько хвилини](https://render.com/docs/free#spinning-down-on-idle).
- **Одна копія.** Для двох копій потрібен Redis: інакше люди в різних процесах не побачать повідомлень одне одного.
- **Немає розкладу.** Без `celery-beat` нічого не запускається за часом. Нагадування з'являться, лише поки сторінка відкрита.
- **Немає листів.** Безкоштовний тариф [закриває порти пошти](https://render.com/docs/free), тож «Забули пароль?» пише листа в журнал, а не в скриньку.

Коли це почне заважати, наступний крок – [свій сервер](../10_linux_and_devops/linux_07_ssh_and_remote_server_full.md) з повним Docker Compose.

## Якщо щось пішло не так

| У журналі або браузері | Причина | Що робити |
|---|---|---|
| `DATABASE_URL не встановлено` | змінну не заповнено | **Environment** → додай `DATABASE_URL` |
| `DATABASE_URL має вигляд postgresql://…` | скопійовано не адресу, а команду `psql '…'` | візьми лише частину від `postgresql://` без лапок |
| `password authentication failed` | пароль змінено або обрізано | скопіюй адресу в Neon ще раз |
| `400 Bad Request` | сайт відкрито з власного домену | додай домен у `DJANGO_ALLOWED_HOSTS` |
| `403 CSRF` після входу | те саме для форм | додай `https://домен` у `CSRF_TRUSTED_ORIGINS` |

!!! note "Що перевірено"
    Цей образ запускали з тими самими змінними, обмеженням 512 МБ і базою, яка приймає лише SSL: старт кілька секунд, близько 80 МБ пам'яті, вхід, групи, чат і адмінка працюють. Кнопки на сайтах Render і Neon описано за їхньою документацією станом на грудень 2026, тож назви могли трохи змінитися.

---

## 🧭 Перевір розуміння

<details markdown="1">
<summary>Чому без Redis чат працює, але лише для однієї копії застосунку?</summary>

`InMemoryChannelLayer` тримає групи чату в пам'яті процесу. Обидва браузери з'єднані з тим самим процесом, тож повідомлення доходить. Друга копія мала б власну пам'ять і нічого не знала б про перше з'єднання.
</details>

<details markdown="1">
<summary>Чому SECRET_KEY генерує Render, а не лежить у render.yaml?</summary>

Файл видно всім, хто бачить репозиторій. Цим ключем Django підписує сесії й посилання на скидання пароля: хто його знає, той може їх підробити.
</details>

<details markdown="1">
<summary>Чому помилка про неправильну адресу бази не показує саму адресу?</summary>

У ній пароль, а помилка потрапляє в журнал, який читають інші люди й сервіси.
</details>

<details markdown="1">
<summary>Що буде з нотаткою, яку Олена написала сьогодні, коли контейнер засне?</summary>

Нотатка в Neon, тож лишиться. Зникне тільки те, що було на диску й у пам'яті контейнера. Виняток – демо-режим: там записи демо-персонажів скидаються навмисно.
</details>

## Документація

- [Render: Blueprint](https://render.com/docs/blueprint-spec) – усі поля `render.yaml`
- [Render: безкоштовні сервіси](https://render.com/docs/free) – обмеження тарифу
- [Neon і Django](https://neon.com/docs/guides/django) – пряма адреса й pooling
- [Django: перевірка перед публікацією](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) – що перевіряє `check --deploy`

---

**Далі →** [DevOps workflow](deploy_16_devops_workflow_full.md) — застосунок має адресу; тепер — як доставляти зміни так, щоб не зламати його для мами.
