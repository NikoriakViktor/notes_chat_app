---
title: "Деплой Django: чек-лист налаштувань для production"
description: "Перед публікацією Django-сайту вимкни DEBUG, передай SECRET_KEY через змінну середовища, впиши домен у ALLOWED_HOSTS і ввімкни HTTPS."
---

# Деплой Django: чек-лист налаштувань для production

**Коротко.** Перед публікацією Django-сайту вимкни `DEBUG`, передай `SECRET_KEY` через змінну середовища, впиши домен у `ALLOWED_HOSTS` і ввімкни HTTPS. Команда `python manage.py check --deploy` підкаже, що пропущено.

**Де ми в історії.** Дмитро переносить застосунок на сервер: тепер мама відкриває список покупок з телефона будь-коли, а Тарас пише в чат групи навіть уночі. У цьому розділі — як саме стек Notes Chat App запускається з production-налаштуваннями і що перевірити, перш ніж давати посилання рідним.

Deployment — це запуск application stack на сервері з production settings. Notes Chat App розгортається через Docker Compose з Uvicorn (ASGI) + Nginx + PostgreSQL + Redis + Celery.

Цей розділ є частиною [Частини X. Linux, DevOps і Deployment](../10_linux_and_devops/README.md).

---

## Розділи

| Документ | Що вивчимо |
|----------|-----------|
| [Django на Linux](deploy_11_django_on_linux_full.md) | virtualenv, gunicorn як systemd service |
| [Nginx + Gunicorn/Uvicorn](deploy_12_nginx_gunicorn_uvicorn_full.md) | `proxy_pass`, SSL termination, WebSocket upgrade, static |
| [Логи та моніторинг](deploy_13_logs_monitoring_debugging_full.md) | `LOGGING` в Django, `journalctl`, `docker logs`, Sentry |
| [Docker основи](deploy_14_docker_basics_full.md) | layers, registry, multi-stage build, `ENTRYPOINT` vs `CMD` |
| [Docker Compose](deploy_15_docker_compose_full.md) | сервіси, volumes, networks, `depends_on`, health checks |
| [Безкоштовно у хмару](deploy_15b_render_neon.md) | Render і Neon: адреса з HTTPS без власного сервера |
| [DevOps workflow](deploy_16_devops_workflow_full.md) | CI/CD, blue-green deploy, rollback стратегія |
| [Kubernetes огляд](deploy_17_kubernetes_overview_full.md) | Pod, Deployment, Service, Ingress — концептуально |
| [Roadmap](deploy_18_roadmap_next_steps_full.md) | що вивчати далі: k8s, Terraform, observability, SRE |

---

## Production Checklist для Notes Chat App

```bash
# Перевір перед деплоєм:
docker compose exec web python manage.py check --deploy
```

| Параметр | Dev | Production |
|----------|-----|-----------|
| `DEBUG` | `True` | **`False`** |
| `SECRET_KEY` | у settings.py | з env, мінімум 50 символів |
| `DATABASE_URL` | PG з docker compose (обов'язковий, SQLite не підтримується) | PG з env, відсутність → Exception |
| `ALLOWED_HOSTS` | `localhost`, `127.0.0.1` | конкретні домени |
| Static files | Django dev server | Nginx `/static/` → volume |
| `SESSION_COOKIE_SECURE` | False | **True** (HTTPS) |
| `CSRF_COOKIE_SECURE` | False | **True** |
| `DebugExceptionMiddleware` | активний | вимкнений (працює лише з `DEBUG`) |
| Logs | console | файл / Sentry |

---

## Де це у Notes Chat App

| Файл | Призначення |
|------|-------------|
| `docker-compose.yml` | повний стек: db, redis, web, nginx, celery-worker, celery-beat, selenium, selenium-tests, ngrok |
| `Dockerfile` | `FROM python:3.12-slim`, COPY, pip install, EXPOSE 8001 |
| `entrypoint.sh` | migrate → collectstatic → seed_demo_data → uvicorn (БД і Redis чекає `depends_on: service_healthy`) |
| `nginx/nginx.conf` | proxy_pass :8001, WS upgrade, `/static/` alias |
| `.github/workflows/` | CI: тести перед merge |
| `notes_project/settings.py` | `os.environ.get("SECRET_KEY", ...)`, `DATABASE_URL` parsing |

**Далі →** [Django на Linux](deploy_11_django_on_linux_full.md) — почнемо з найпростішого: Django на чистому Linux-сервері, без Docker.

Фінальний архітектурний розбір — [Notes Chat App Deep Dive](../12_final_project/README.md).
