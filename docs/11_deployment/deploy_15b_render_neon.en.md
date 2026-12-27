---
title: "Deploy Django for free: Render and Neon PostgreSQL"
description: "You can put a Django project on the internet without paying: the application runs on Render and the PostgreSQL database on Neon."
---

# Deploy Django for free: Render and Neon PostgreSQL

**In short.** You can put a Django project on the internet without paying: the application runs on Render and the PostgreSQL database on Neon. You need a GitHub repository, the database address and a few environment variables. On the free plan the site falls asleep when nobody visits it.

**What you already have.** The application starts with one command through [Docker Compose](deploy_15_docker_compose_full.md). What this page adds: **an address on the internet** that you can send to your mum or a friend, with no server of your own and nothing to pay.

---

## The laptop was closed, and the site was gone

Olena calls: "The shopping list won't open." Dmytro looks at his laptop: it is in his backpack, switched off. The application lived on it, so it went to sleep together with it.

He needs a computer that is always on. Renting a server for one shopping list feels like too much for now. There are platforms that run the container for you: you give them a repository, they build the image from the `Dockerfile` and return an address with HTTPS.

!!! question "Predict first: how many services from docker-compose.yml have to go to the cloud?"
    Compose has six: `db`, `redis`, `web`, `nginx`, `celery-worker`, `celery-beat`. Look at each one and ask: what breaks without it?

??? success "Check yourself"
    | Service | Why it is in Compose | In the cloud, for one copy |
    |---|---|---|
    | `web` | the application itself | **needed** |
    | `db` | notes, users, chat | **needed**, but as a separate service |
    | `nginx` | HTTPS, static files, proxy | the platform gives HTTPS and the proxy, `asgi.py` serves static files |
    | `redis` | passes chat between several copies of `web` | there is one copy, so process memory is enough (`InMemoryChannelLayer`) |
    | `celery-worker` | background tasks | `CELERY_TASK_ALWAYS_EAGER=1`: `web` runs the task itself |
    | `celery-beat` | looks for reminders every minute | without it nothing runs on a schedule |

    Two remain: **the application and the database**.

```mermaid
flowchart LR
    U["Olena<br>on her phone"] -->|HTTPS, WebSocket| R["Render<br>web container"]
    R -->|"DATABASE_URL, SSL"| N[("Neon<br>PostgreSQL")]
    G["GitHub<br>repository"] -->|"git push"| R

    classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
    classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
    class U,G step;
    class R,N success;
```

### Why the database lives somewhere else

Render can create PostgreSQL too. But its free database [disappears after 30 days](https://render.com/docs/free#30-day-limit), and the notes with it. The container's disk is no way out either: it is [wiped](https://render.com/docs/free#local-files-lost-on-redeploy) on every restart. So the database lives in Neon, whose free plan [has no end date](https://neon.com/pricing).

---

## First attempt: a database address that did not fit

Dmytro created a database in Neon and pasted its address into `DATABASE_URL`. Everything worked locally, but here the application crashed before it even started:

```text
AttributeError: 'NoneType' object has no attribute 'group'
```

Here are the two addresses, the old one and the new one:

```text
postgres://notes_user:notes_pass@db:5432/notes_db
postgresql://alex:p%40ss@ep-cool-darkness-a1b2c3d4.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
```

And this is the line that took them apart:

```python
re.match(r"postgres://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)", url)
```

🤔 **Predict first:** how many differences between the addresses will this expression not survive?

??? success "Check yourself"
    1. The scheme is `postgresql://`, not `postgres://`.
    2. There is no port: `:(\d+)` finds nothing.
    3. Connection parameters follow the `?`. Even if the rest matched, they would end up in the database name.
    4. The `@` in the password is written as `%40` and has to be decoded.

    The expression did not match, `re.match` returned `None`, and `None.group(...)` gave that very error. It says nothing about the address, which is why it is so confusing.

A database address is an ordinary URL, and the standard library has [`urlsplit`](https://docs.python.org/3/library/urllib.parse.html) for URLs:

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

If there is no port, we take 5432, the PostgreSQL default. The parameters go to [`OPTIONS`](https://docs.djangoproject.com/en/5.2/ref/databases/#postgresql-connection-settings): `sslmode=require` means "an encrypted connection only", and that requirement must not get lost on the way. The full code is in [`notes_project/database_url.py`](https://github.com/NikoriakViktor/notes_chat_app/blob/main/notes_project/database_url.py), and its tests are in `notes_app/tests/test_deploy.py`.

---

## Step 1. The database in Neon

1. Sign up at [neon.com](https://neon.com/) and create a project. Choose the region **AWS Europe Central 1 (Frankfurt)**: the application will be in Frankfurt too, so queries will not travel far.
2. Click **Connect** and **turn off** the *Connection pooling* toggle.
3. Copy the `postgresql://…` address. It contains the password, so it must not get into the repository, a chat or a screenshot.

??? question "Why without pooling?"
    The address with `-pooler` goes through PgBouncer, which shares a few connections among many clients. We have one client. And for migrations [Neon recommends the direct address](https://neon.com/docs/guides/django), and our container runs `migrate` on every start.

## Step 2. The application on Render

Everything Render needs to know is in [`render.yaml`](https://github.com/NikoriakViktor/notes_chat_app/blob/main/render.yaml) at the root of the repository: Docker, the free plan, Frankfurt, environment variables. Render calls such a file a [Blueprint](https://render.com/docs/infrastructure-as-code).

=== "I want to try the application from the book"

    [Deploy to Render](https://render.com/deploy?repo=https://github.com/NikoriakViktor/notes_chat_app){ .md-button .md-button--primary }

=== "I have my own fork"

    1. Sign in at [dashboard.render.com](https://dashboard.render.com/) with GitHub.
    2. **New → Blueprint**, choose your repository.
    3. Render finds `render.yaml` by itself.

Render asks for one value, `DATABASE_URL`. Paste the address from step 1 and click **Deploy Blueprint**.

## Step 3. Wait for the start

The log (**Logs**) should show lines from `entrypoint.sh`:

```text
[entrypoint] Applying database migrations...
[entrypoint] Collecting static files...
[entrypoint] Seeding demo data with args: --force --reset
[entrypoint] Starting ASGI web server on port 10000...
```

The service address is at the top of the page: `https://<name>.onrender.com`. You do not have to add it to `ALLOWED_HOSTS`: Render passes it in the [`RENDER_EXTERNAL_HOSTNAME`](https://render.com/docs/environment-variables) variable, and `settings.py` picks it up.

## Step 4. Check that everything is alive

- [ ] The login page opens over `https://` and shows the demo logins.
- [ ] `demo_olena` / `demo1234` sees her notes and the shopping list for the week.
- [ ] `demo_dmytro` opens the family chat in another browser. Olena's message appears there without reloading the page.
- [ ] Registration creates an account that already has a few records, and "Нова група" ("New group") creates a group.
- [ ] `/admin/` lets `demo_admin` look but not change.
- [ ] `/api/notes/` shows the same notes through the REST API after login.

The interface and the demo records are in Ukrainian.

---

## What to change for real notes

`render.yaml` is set up as a demo: everyone knows the passwords, and the records of the demo characters return to their initial state on every start. For yourself and your family, open **Environment** on Render and change:

| Variable | Value | What changes |
|---|---|---|
| `SEED_DEMO_DATA` | `0` | demo data is no longer created |
| `SEED_DEMO_RESET` | `0` | nothing is erased on start |
| `DEMO_LOGIN` | `0` | the login page without the hint |
| `CREATE_SUPERUSER` | `1` | create an administrator |
| `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD` | your own | otherwise it is `admin` / `admin12345` |

!!! danger "Demo accounts do not disappear by themselves"
    If the site has already run as a demo, the database still has `demo_*` users with the password `demo1234`. Delete them in the admin or start with a new database.

Registration is open to everyone. A new user does not see other people's notes, but can create an account.

## What the free option cannot do

- **It sleeps.** After 15 minutes without requests Render stops the container, and the first visit then takes [about a minute](https://render.com/docs/free#spinning-down-on-idle).
- **One copy.** Two copies need Redis: otherwise people in different processes will not see each other's messages.
- **No schedule.** Without `celery-beat` nothing runs at a set time. Reminders appear only while the page is open.
- **No email.** The free plan [blocks mail ports](https://render.com/docs/free), so "Forgot your password?" writes the message to the log, not to an inbox.

When this starts to get in the way, the next step is [your own server](../10_linux_and_devops/linux_07_ssh_and_remote_server_full.md) with the full Docker Compose.

## If something went wrong

| In the log or browser | Cause | What to do |
|---|---|---|
| `DATABASE_URL не встановлено` (not set) | the variable is empty | **Environment** → add `DATABASE_URL` |
| `DATABASE_URL має вигляд postgresql://…` (wrong format) | you copied the `psql '…'` command, not the address | take only the part from `postgresql://`, without quotes |
| `password authentication failed` | the password was changed or cut off | copy the address from Neon again |
| `400 Bad Request` | the site is opened on your own domain | add the domain to `DJANGO_ALLOWED_HOSTS` |
| `403 CSRF` after login | the same, for forms | add `https://domain` to `CSRF_TRUSTED_ORIGINS` |

!!! note "What has been checked"
    This image was run with the same variables, a 512 MB limit and a database that accepts SSL only: it starts in a few seconds, takes about 80 MB of memory, and login, groups, chat and the admin work. The buttons on the Render and Neon sites are described from their documentation as of December 2026, so the names may have changed slightly.

---

## 🧭 Check your understanding

<details markdown="1">
<summary>Why does chat work without Redis, but only for one copy of the application?</summary>

`InMemoryChannelLayer` keeps the chat groups in the memory of the process. Both browsers are connected to the same process, so the message arrives. A second copy would have its own memory and would know nothing about the first connection.
</details>

<details markdown="1">
<summary>Why does Render generate SECRET_KEY instead of keeping it in render.yaml?</summary>

The file is visible to everyone who can see the repository. Django signs sessions and password reset links with this key: whoever knows it can forge them.
</details>

<details markdown="1">
<summary>Why does the error about a wrong database address not show the address?</summary>

It contains the password, and the error goes to a log that other people and services read.
</details>

<details markdown="1">
<summary>What happens to a note Olena wrote today when the container falls asleep?</summary>

The note is in Neon, so it stays. Only what was on the container's disk and in its memory is lost. The exception is demo mode: there the records of the demo characters are reset on purpose.
</details>

## Documentation

- [Render: Blueprint](https://render.com/docs/blueprint-spec) – every field of `render.yaml`
- [Render: free services](https://render.com/docs/free) – the limits of the plan
- [Neon and Django](https://neon.com/docs/guides/django) – the direct address and pooling
- [Django: deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) – what `check --deploy` looks at

---

**Next →** [DevOps workflow](deploy_16_devops_workflow_full.md) — the application has an address; now, how to ship changes without breaking it for mum.
