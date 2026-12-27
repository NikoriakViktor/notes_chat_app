---
title: "Django deployment checklist: what to check before launch"
description: "What to check before you launch a Django site: DEBUG, SECRET_KEY, ALLOWED_HOSTS, HTTPS, secure cookies, backups, logs and check --deploy."
---

# Django deployment checklist: what to check before launch

**In short.** Before the launch check that `DEBUG` is off, `SECRET_KEY` is set from outside, the domain is in `ALLOWED_HOSTS`, HTTPS works, the database has backups and the server runs without `--reload`. Start with `python manage.py check --deploy`.

> A production checklist separates what is ready from what is merely desired.

## What you will learn

- the basic mental model of the topic;
- how the topic works in Django;
- where to see it in the final project;
- how to verify that the understanding is not only theoretical.

## Prerequisites

- Be able to open the repository.
- Understand that all paths in the documentation are relative to the `notes_chat_app` root.

## Required before production

- `DEBUG=False`: in `.env`, `DJANGO_DEBUG=0`.
- Real `ALLOWED_HOSTS`: in `.env`, `DJANGO_ALLOWED_HOSTS=your-domain.com,www.your-domain.com` (comma-separated, never `*`).
- `SECRET_KEY` from the environment.
- PostgreSQL with a backup strategy.
- Redis for Channels.
- `collectstatic` and static serving.
- HTTPS and secure cookies: in `.env`, `DJANGO_SECURE=1` (secure cookies + HSTS), `DJANGO_HSTS_SECONDS=3600` at first and `31536000` after checking; `DJANGO_SSL_REDIRECT=1` only if nginx doesn't redirect HTTP → HTTPS.
- `python manage.py check --deploy` without warnings.
- Application server without `--reload`.
- Reverse proxy.
- Logging and monitoring.

## Do not claim production-ready

Until every item above is done and checked, the application is not ready for real users. `docker compose up` by itself starts the development version: Uvicorn runs with `--reload`, and without `SECRET_KEY` in `.env` the development key is used.

## Where to find it in the final project

| File | What to look at |
| --- | --- |
| `notes_project/settings.py` | production-sensitive settings |
| `.env.example` | env template: `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_SECURE`, `DJANGO_HSTS_SECONDS`, `DJANGO_SSL_REDIRECT` |
| `docker-compose.yml` | `x-app-environment`: default values of these variables for the containers |

Documentation: [Deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [`ALLOWED_HOSTS`](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts), [SSL/HTTPS](https://docs.djangoproject.com/en/5.2/topics/security/#ssl-https).

## Practical exercise

Make a list of the environment variables that settings.py is missing.

## Review questions

- What is the input to this process?
- What result is expected?
- Where does an error most often occur?
- Which command or test helps verify the change?

## Mistakes and problems

- `ALLOWED_HOSTS = ['*']` → Django accepts a forged `Host`; the right way: explicit domains in `DJANGO_ALLOWED_HOSTS`.
- `DEBUG=True` on the server → everyone sees the traceback; the right way: `DJANGO_DEBUG=0`.
- `DJANGO_SECURE=1` without HTTPS → login doesn't work (`Secure` cookies are not sent); the right way: turn it on only after SSL is configured.
- `check --deploy` skipped → dangerous settings go unnoticed; the right way: run it before every deployment.

## Next

Next: [Final project](../12_final_project/README.md).
