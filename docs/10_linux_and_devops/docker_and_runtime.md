---
title: "Docker у проєкті Django: Dockerfile, Compose, entrypoint"
description: "Notes Chat App збирає один образ із Dockerfile, а docker-compose.yml запускає з нього сайт і Celery поруч із PostgreSQL, Redis та Nginx."
---

# Docker у проєкті Django: Dockerfile, Compose, entrypoint

**Коротко.** Notes Chat App збирає один образ із `Dockerfile`, а `docker-compose.yml` запускає з нього сайт і Celery поруч із PostgreSQL, Redis та Nginx. Що саме виконати під час старту контейнера, вирішує `entrypoint.sh`.

Що вже є: Linux-інструменти, щоб запустити застосунок на сервері вручну. Що додає ця сторінка: **Docker як опис runtime** — коротка ментальна модель і де вона в Notes Chat App.

> Docker описує runtime, але runtime має відповідати реальній структурі репозиторію.

## Що ти вивчиш

- базову ментальну модель теми;
- як тема працює у Django;
- де її побачити у фінальному проєкті;
- як перевірити, що розуміння не лише теоретичне.

## Передумови

- Вміти відкрити репозиторій.
- Розуміти, що всі шляхи в документації відносні до кореня `notes_chat_app`.

## Поточний статус

`docker-compose.yml` описує сервіси db (PostgreSQL), redis, web (Uvicorn, порт 8001), nginx, celery-worker, celery-beat, а також selenium/selenium-tests (profile `test`) і ngrok (profile `tunnel`). `Dockerfile` збирає один image з кореня проєкту (`context: .`, `COPY . .`), і цей image використовують web, celery-worker, celery-beat та selenium-tests.

## Environment

`DATABASE_URL` обов'язковий: Django підключається до PostgreSQL, а без цієї змінної `settings.py` кидає Exception. `REDIS_URL` перемикає Channels на Redis.

## Де це знайти у фінальному проєкті

| Файл | Що подивитися |
| --- | --- |
| `Dockerfile` | image build |
| `docker-compose.yml` | service graph |
| `entrypoint.sh` | runtime command |

## Практичне завдання

Зробіть plan виправлення Docker без зміни application code.

## Контрольні питання

- Що є входом у цей процес?
- Який результат очікується?
- Де найчастіше виникає помилка?
- Яка команда або test допомагає перевірити зміну?

## Далі

**Далі →** [Docker: повний посібник](docker_guide.md) — велика довідкова глава. Якщо Docker для тебе новий, можна спершу пройти [Огляд Deployment](../11_deployment/README.md) і [Docker основи](../11_deployment/deploy_14_docker_basics_full.md), а посібник читати як довідник, коли знадобиться.
