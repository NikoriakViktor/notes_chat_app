"""DATABASE_URL → словник для settings.DATABASES.

Локально адреса коротка:   postgres://notes_user:notes_pass@db:5432/notes_db
У хмарі (Neon, Render):    postgresql://user:pass@host/neondb?sslmode=require
Тобто схема буває іншою, порту може не бути, а після "?" стоять параметри з'єднання,
без яких база не пустить. Тому адресу розбирає urlsplit зі стандартної бібліотеки.
"""
from urllib.parse import parse_qsl, unquote, urlsplit


def database_from_url(url):
    parts = urlsplit(url)
    name = unquote(parts.path.lstrip("/"))
    if parts.scheme not in ("postgres", "postgresql") or not parts.hostname or not name:
        # Саму адресу не друкуємо: у ній пароль, а помилка потрапляє в журнал.
        raise ValueError("DATABASE_URL має вигляд postgresql://user:password@host:5432/dbname")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": name,
        # unquote: спецсимволи в паролі в адресі закодовані, p%40ss → p@ss
        "USER": unquote(parts.username or ""),
        "PASSWORD": unquote(parts.password or ""),
        "HOST": parts.hostname,
        "PORT": parts.port or 5432,
        # ?sslmode=require&channel_binding=require → параметри для psycopg
        "OPTIONS": dict(parse_qsl(parts.query)),
        # CONN_MAX_AGE = 0: вимикаємо persistent DB connections.
        # В async-режимі одне з'єднання може бути використане одночасно
        # кількома coroutines, що призводить до race conditions.
        "CONN_MAX_AGE": 0,
    }
