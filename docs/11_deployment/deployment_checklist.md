# Deployment Checklist

> Production checklist відділяє готове від бажаного.

## Що студент вивчить

- базову ментальну модель теми;
- як тема працює у Django;
- де її побачити у фінальному проєкті;
- як перевірити, що розуміння не лише теоретичне.

## Передумови

- Вміти відкрити репозиторій.
- Розуміти, що всі шляхи в документації відносні до кореня `notes_chat_app`.

## Потрібно перед production

- `DEBUG=False` — у `.env`: `DJANGO_DEBUG=0`.
- Real `ALLOWED_HOSTS` — у `.env`: `DJANGO_ALLOWED_HOSTS=your-domain.com,www.your-domain.com` (через кому, ніколи `*`).
- `SECRET_KEY` з environment.
- PostgreSQL з backup strategy.
- Redis для Channels.
- `collectstatic` і static serving.
- HTTPS і secure cookies — у `.env`: `DJANGO_SECURE=1` (secure cookies + HSTS), `DJANGO_HSTS_SECONDS=3600` на старті, після перевірки — `31536000`; `DJANGO_SSL_REDIRECT=1` лише якщо redirect HTTP → HTTPS не робить nginx.
- `python manage.py check --deploy` без попереджень.
- Application server без `--reload`.
- Reverse proxy.
- Logging і monitoring.

## Не стверджуйте production-ready

Поки Docker mismatch і hardcoded settings не виправлені, deployment docs мають бути checklist, а не гарантія готового server.

## Де це знайти у фінальному проєкті

| Файл | Що подивитися |
| --- | --- |
| `notes_project/settings.py` | production-sensitive settings |
| `.env.example` | env template: `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_SECURE`, `DJANGO_HSTS_SECONDS`, `DJANGO_SSL_REDIRECT` |
| `docker-compose.yml` | `x-app-environment`: значення за замовчуванням цих змінних для контейнерів |

Документація: [Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [SSL/HTTPS](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https).

## Практичне завдання

Складіть список environment variables, яких не вистачає settings.py.

## Контрольні питання

- Що є входом у цей процес?
- Який результат очікується?
- Де найчастіше виникає помилка?
- Яка команда або test допомагає перевірити зміну?

## Помилки та проблеми

- `ALLOWED_HOSTS = ['*']` → Django приймає підроблений `Host`; як правильно: явні домени в `DJANGO_ALLOWED_HOSTS`.
- `DEBUG=True` на сервері → traceback бачать усі; як правильно: `DJANGO_DEBUG=0`.
- `DJANGO_SECURE=1` без HTTPS → не працює вхід (cookie `Secure` не надсилаються); як правильно: вмикати лише після налаштування SSL.
- Пропущено `check --deploy` → незамічені небезпечні налаштування; як правильно: запускати перед кожним деплоєм.

## Далі

Далі: [Final project](../12_final_project/README.md).
