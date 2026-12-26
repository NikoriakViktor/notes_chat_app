"""
seed_demo_data.py — заповнює БД реалістичними демо-даними.

Використання:
    python manage.py seed_demo_data              # створити (ідемпотентно)
    python manage.py seed_demo_data --reset      # очистити і створити заново
    python manage.py seed_demo_data --force      # дозволити на DEBUG=False

Через Docker:
    docker compose run --rm web python manage.py seed_demo_data
"""
from __future__ import annotations

from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth.models import Group as DjangoGroup, Permission, User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from notes_app.models import (
    ChatMessage,
    GroupOwnership,
    Note,
    Notebook,
    Reminder,
    ShopItem,
    ShoppingList,
    Tag,
    TodoItem,
    TodoList,
    UserProfile,
)
from notes_app import services


DEMO_PASSWORD = "demo1234"
DEMO_USERNAME_PREFIX = "demo_"
DEMO_GROUP_PREFIX = "demo_"

# ── Історія ───────────────────────────────────────────────────────────────────
#
# Дмитро знає Python і вчить Django. Його нотатки були розкидані: папірці,
# «Збережене» в месенджері, три застосунки, а список покупок для мами губився
# в листуванні. Тож він пише свій застосунок. Ним користуються:
#   • Дмитро — нотатки про Django, сімейні документи, подарунки;
#   • Олена, його мама (інше місто) — спільний список покупок, прийом у лікаря;
#   • Тарас, друг Дмитра, мобільний розробник — ідеї і запит «дай мені JSON».

# ── Користувачі ───────────────────────────────────────────────────────────────

USER_DATA = [
    {
        "username": "demo_dmytro",
        "email": "dmytro@demo.example.com",
        "first_name": "Дмитро",
        "last_name": "",
        "display_name": "Дмитро",
        "timezone": "Europe/Kyiv",
        "bio": "Python-розробник, вчу Django. Зібрав тут нотатки, справи й покупки, "
               "які раніше губились у месенджері.",
    },
    {
        "username": "demo_olena",
        "email": "olena@demo.example.com",
        "first_name": "Олена",
        "last_name": "",
        "display_name": "Олена (мама)",
        "timezone": "Europe/Kyiv",
        "bio": "Мама Дмитра, живу в іншому місті. Тут наш спільний список покупок "
               "і нагадування про лікаря.",
    },
    {
        "username": "demo_taras",
        "email": "taras@demo.example.com",
        "first_name": "Тарас",
        "last_name": "",
        "display_name": "Тарас",
        "timezone": "Europe/Kyiv",
        "bio": "Мобільний розробник, друг Дмитра. Записую ідеї для застосунків.",
    },
]

# ── Групи (назва в БД, назва для людей, список username учасників) ────────────
#   Перший учасник — власник групи (GroupOwnership).

GROUP_DATA = [
    ("demo_сім'я",   "Сім'я",   ["demo_dmytro", "demo_olena"]),
    ("demo_команда", "Команда", ["demo_dmytro", "demo_taras"]),
]

FAMILY = "demo_сім'я"
TEAM = "demo_команда"

# ── Теги (name, color) — у кожного свої ──────────────────────────────────────

TAG_DATA = {
    "demo_dmytro": [
        ("django",     "#4dabf7"),
        ("сім'я",      "#ff6b6b"),
        ("ідеї",       "#69db7c"),
        ("важливо",    "#b197fc"),
        ("перечитати", "#ffa94d"),
        ("особисте",   "#ffd43b"),
    ],
    "demo_olena": [
        ("рецепти",  "#ffa94d"),
        ("здоров'я", "#ff6b6b"),
        ("сім'я",    "#ffd43b"),
        ("важливо",  "#b197fc"),
    ],
    "demo_taras": [
        ("ідеї",    "#69db7c"),
        ("mobile",  "#4dabf7"),
        ("api",     "#ffd43b"),
        ("важливо", "#b197fc"),
    ],
}

# ── Записники (title, color, is_default) ─────────────────────────────────────

NOTEBOOK_DATA = {
    "demo_dmytro": [
        ("Вчу Django", "#4A90E2", True),
        ("Сім'я",      "#E24A4A", False),
        ("Особисте",   "#4AE29A", False),
    ],
    "demo_olena": [
        ("Домашнє",  "#E2A44A", True),
        ("Здоров'я", "#E24A4A", False),
    ],
    "demo_taras": [
        ("Ідеї застосунків", "#4AE29A", True),
        ("Робота",           "#4A90E2", False),
    ],
}

# ── Нотатки (title, content, priority, is_pinned, notebook_idx, tag_names, group_slug_or_None)
#   priority: 1=low, 2=medium, 3=high, 4=urgent
#   group_slug=None — особиста нотатка (бачить лише автор).

NOTE_DATA = {
    "demo_dmytro": [
        (
            "Чому я пишу свій застосунок нотаток",
            "Нотатки розкидані: папірці на холодильнику, «Збережене» в месенджері, три застосунки.\n"
            "Список покупок для мами губиться в листуванні, яке ніхто не перечитує.\n"
            "План: одне місце для нотаток, справ і покупок — і заодно вивчити Django.",
            3, True, 0, ["django", "важливо"], None,
        ),
        (
            "Django: шлях запиту",
            "URL → view → шаблон → відповідь.\n"
            "urls.py зіставляє шлях із view, view повертає HttpResponse.\n"
            "Middleware обгортає кожен запит до і після view.",
            2, False, 0, ["django"], None,
        ),
        (
            "ORM: Note, Notebook, Tag",
            "Нотатки мають переживати перезапуск — тому моделі, а не список у пам'яті.\n"
            "Note → Notebook: ForeignKey, on_delete=SET_NULL.\n"
            "Note ↔ Tag: ManyToManyField.\n"
            "select_related — для FK, prefetch_related — для M:N.",
            3, True, 0, ["django", "перечитати"], None,
        ),
        (
            "Групи: спільне з мамою й Тарасом",
            "Кожен бачить лише своє: Q(user=user) | Q(group__in=user_groups).\n"
            "Група «Сім'я» — я і мама: список покупок, нагадування, документи.\n"
            "Група «Команда» — я і Тарас: ідеї, питання до API, чат.",
            2, False, 0, ["django", "ідеї"], None,
        ),
        (
            "Channels: чат групи",
            "Мама дзвонить: «Я вже купила молоко!» — а я вже стою в магазині з молоком.\n"
            "Рішення: чат групи на WebSocket, повідомлення приходить одразу.\n"
            "InMemoryChannelLayer — лише один процес; RedisChannelLayer — для Docker.\n"
            "ORM у consumer — тільки через database_sync_to_async.",
            2, False, 0, ["django"], None,
        ),
        (
            "Рецепт маминого борщу",
            "Буряк, морква, цибуля, капуста, картопля.\n"
            "Буряк тушкувати окремо з ложкою оцту — тоді колір не втече.\n"
            "Часник і зелень — наприкінці, під кришку на 10 хвилин.\n"
            "Мама каже: «Борщ має постояти до вечора».",
            1, True, 1, ["сім'я"], FAMILY,
        ),
        (
            "Документи для мами",
            "Копія паспорта та ІПН — у теці на полиці.\n"
            "Направлення від сімейного лікаря — сфотографувати й надіслати в чат.\n"
            "Страховий поліс: перевірити термін дії до кінця місяця.",
            3, False, 1, ["сім'я", "важливо"], FAMILY,
        ),
        (
            "Подарунки на день народження",
            "Мамі: тонометр на зап'ясток або новий кавник.\n"
            "Тарасові: книга про архітектуру мобільних застосунків.\n"
            "Замовити за тиждень, щоб встигла доставка.",
            2, False, 2, ["сім'я", "ідеї"], None,
        ),
        (
            "Тарас просить JSON",
            "Тарас хоче показувати мої нотатки у своєму мобільному застосунку.\n"
            "Йому потрібен JSON, а не HTML: «Дай мені API».\n"
            "Подивитись Django REST Framework — і, можливо, FastAPI.",
            2, True, 0, ["ідеї", "django"], TEAM,
        ),
        (
            "Плани на вихідні",
            "Поїхати до мами, полагодити кран на кухні.\n"
            "Забрати банки з варенням.\n"
            "Увечері — розділ про тести.",
            1, False, 2, ["особисте"], None,
        ),
    ],
    "demo_olena": [
        (
            "Прийом у лікаря",
            "Кардіолог, поліклініка, кабінет 14.\n"
            "Прийом о 10:00, прийти на 15 хвилин раніше.\n"
            "Взяти: паспорт, направлення, результати аналізів.",
            4, True, 1, ["здоров'я", "важливо"], FAMILY,
        ),
        (
            "Ліки",
            "Вранці — таблетка від тиску після сніданку.\n"
            "Увечері — вітамін D.\n"
            "Коли закінчуються — дописати в спільний список покупок.",
            3, True, 1, ["здоров'я"], None,
        ),
        (
            "Сирники для Дмитра",
            "500 г сиру, 2 яйця, 3 ложки борошна, ложка цукру, дрібка солі.\n"
            "Тісто не має липнути до рук.\n"
            "Смажити на малому вогні під кришкою.",
            1, False, 0, ["рецепти", "сім'я"], FAMILY,
        ),
        (
            "Дні народження",
            "Дмитро — у жовтні, спекти «Наполеон».\n"
            "Тарас, друг Дмитра — у березні, передати банку варення.",
            2, False, 0, ["сім'я"], None,
        ),
        (
            "Комунальні платежі",
            "Світло — до 20 числа.\n"
            "Газ і вода — показники лічильників до 1 числа.\n"
            "Квитанції складати в синю теку.",
            2, False, 0, ["важливо"], None,
        ),
        (
            "Варення на зиму",
            "Абрикосове — 6 банок.\n"
            "Вишневе — 4 банки, дві віддати Дмитрові.\n"
            "Цукру на 1 кг ягід — 700 г.",
            1, False, 0, ["рецепти"], None,
        ),
    ],
    "demo_taras": [
        (
            "Мобільний клієнт для нотаток Дмитра",
            "Список нотаток, фільтр за тегами, push-сповіщення про нагадування.\n"
            "Потрібен API: GET /api/notes/ і JSON.\n"
            "Авторизація — токен, а не сесійна кука.",
            3, True, 0, ["ідеї", "api", "mobile"], TEAM,
        ),
        (
            "Офлайн-режим",
            "Кешувати нотатки локально, синхронізувати, коли з'явиться мережа.\n"
            "Конфлікти: перемагає новіший updated_at.",
            2, False, 0, ["ідеї", "mobile"], None,
        ),
        (
            "Чекліст перед релізом",
            "Іконки для всіх розмірів екрана.\n"
            "Скриншоти для магазину застосунків.\n"
            "Перевірити темну тему.",
            2, False, 1, ["mobile", "важливо"], None,
        ),
        (
            "Питання до API Дмитра",
            "Пагінація: page чи cursor?\n"
            "Дати — в ISO 8601 з часовою зоною.\n"
            "Теги віддавати як id чи як назви?",
            2, False, 0, ["api"], TEAM,
        ),
        (
            "Голосові нотатки для Олени",
            "Мамі Дмитра незручно друкувати на телефоні.\n"
            "Кнопка «записати» → розпізнавання мовлення → нова нотатка.",
            1, False, 0, ["ідеї"], None,
        ),
        (
            "Стендап із замовником",
            "Щопонеділка о 10:00.\n"
            "Показати прогрес по екрану налаштувань.",
            1, False, 1, ["mobile"], None,
        ),
    ],
}

# ── Нагадування (note_idx, days_from_now, hour_kyiv, message, repeat) ─────────
#   Час — за Києвом. Нагадування в минулому (days < 0) створюються вже
#   надісланими (is_sent=True), щоб Celery не надсилав їх повторно.

REMINDER_DATA = {
    "demo_dmytro": [
        (6,  5, 19, "Перевірити термін дії страхового поліса",       "none"),
        (7, 10,  9, "Замовити подарунок мамі",                       "none"),
        (2,  1, 20, "Повторити select_related і prefetch_related",   "weekly"),
        (9, -2, 18, "Подзвонити мамі перед поїздкою",                "none"),
    ],
    "demo_olena": [
        (0,  2,  8, "Прийом у лікаря о 10:00 — взяти паспорт і направлення", "none"),
        (1,  1,  8, "Випити таблетку від тиску",                     "daily"),
        (4,  7, 10, "Передати показники лічильників",                "monthly"),
        (0, -7,  7, "Здати аналізи натщесерце",                      "none"),
    ],
    "demo_taras": [
        (3,  3, 11, "Обговорити з Дмитром формат JSON",              "none"),
        (5,  4,  9, "Стендап із замовником о 10:00",                 "weekly"),
    ],
}

# ── Списки справ (title, description, items, shared_with_usernames) ──────────
#   Перші два пункти кожного списку позначаються виконаними.

TODO_DATA = {
    "demo_dmytro": [
        (
            "Навчальний план Django",
            "Що вивчити, щоб застосунок був готовий для мами й Тараса",
            [
                "Моделі та міграції",
                "Форми й валідація",
                "Групи та доступ",
                "Тести для спільного списку покупок",
                "Чат групи на WebSocket",
            ],
            [],
        ),
        (
            "Справи для мами",
            "Те, що треба зробити для Олени цього місяця",
            [
                "Передати документи для страховки",
                "Налаштувати мамі застосунок на телефоні",
                "Записати маму до кардіолога",
                "Купити тонометр",
            ],
            ["demo_olena"],
        ),
        (
            "API для Тараса",
            "Що потрібно мобільному застосунку Тараса",
            [
                "Список нотаток у JSON",
                "Токен-авторизація",
                "Документація ендпоінтів",
            ],
            ["demo_taras"],
        ),
    ],
    "demo_olena": [
        (
            "Домашні справи",
            "На тиждень",
            [
                "Сплатити комунальні",
                "Полити розсаду",
                "Закрити варення",
                "Подзвонити Дмитрові в неділю",
            ],
            [],
        ),
    ],
    "demo_taras": [
        (
            "Мобільний клієнт нотаток",
            "Застосунок, що показує нотатки Дмитра",
            [
                "Макет екрана списку",
                "Підключити API Дмитра",
                "Push-сповіщення про нагадування",
                "Офлайн-кеш",
            ],
            ["demo_dmytro"],
        ),
    ],
}

# ── Списки покупок (title, store, items: [(name, qty, unit, price)], group_slug) ─
#   Перший товар кожного списку позначається купленим.

SHOPPING_DATA = {
    "demo_olena": [
        (
            "Продукти на тиждень",
            "АТБ",
            [
                ("Молоко",              Decimal("2"),   "л",  Decimal("45.00")),
                ("Хліб",                Decimal("1"),   "шт", Decimal("38.00")),
                ("Сир кисломолочний",   Decimal("0.5"), "кг", Decimal("190.00")),
                ("Яйця",                Decimal("10"),  "шт", Decimal("6.00")),
                ("Гречка",              Decimal("1"),   "кг", Decimal("62.00")),
                ("Буряк",               Decimal("1"),   "кг", Decimal("18.00")),
            ],
            FAMILY,
        ),
    ],
    "demo_dmytro": [
        (
            "Ліки для мами",
            "Аптека",
            [
                ("Таблетки від тиску", Decimal("2"), "шт", Decimal("210.00")),
                ("Вітамін D",          Decimal("1"), "шт", Decimal("280.00")),
                ("Тонометр",           Decimal("1"), "шт", Decimal("1450.00")),
            ],
            FAMILY,
        ),
        (
            "Для дому",
            "Rozetka",
            [
                ("Подовжувач на 5 розеток", Decimal("1"), "шт", Decimal("420.00")),
                ("USB-хаб",                 Decimal("1"), "шт", Decimal("480.00")),
                ("Лампочки E27",            Decimal("4"), "шт", Decimal("55.00")),
            ],
            None,
        ),
    ],
    "demo_taras": [
        (
            "Субота: кодимо разом",
            "Сільпо",
            [
                ("Піца",            Decimal("2"), "шт", Decimal("260.00")),
                ("Сік",             Decimal("2"), "л",  Decimal("70.00")),
                ("Кава в зернах",   Decimal("1"), "кг", Decimal("450.00")),
            ],
            TEAM,
        ),
    ],
}

# ── Повідомлення чату (group_slug → [(author_username, text)]) ────────────────

CHAT_DATA = {
    FAMILY: [
        ("demo_olena",  "Дмитрику, я записалася до кардіолога на четвер, на 10:00."),
        ("demo_dmytro", "Добре, мам. Я додав нагадування — прийде заздалегідь."),
        ("demo_olena",  "А як я його побачу?"),
        ("demo_dmytro", "Воно з'явиться в застосунку, і телефон дзенькне. Нічого натискати не треба."),
        ("demo_olena",  "Я вже купила молоко!"),
        ("demo_dmytro", "Бачу, у списку вже позначено 🙂 Тоді я не купуватиму."),
        ("demo_olena",  "Таблетки від тиску закінчуються."),
        ("demo_dmytro", "Дописав у «Ліки для мами», куплю в аптеці біля роботи."),
        ("demo_olena",  "Рецепт сирників поклала в нотатки, як ти просив."),
        ("demo_dmytro", "Дякую! У неділю спробую."),
    ],
    TEAM: [
        ("demo_taras",  "Глянув твій застосунок нотаток. Виглядає живим!"),
        ("demo_dmytro", "Дякую. Мама вже веде в ньому список покупок 😄"),
        ("demo_taras",  "Серйозно? Вона ж телефон ледве відкриває."),
        ("demo_dmytro", "Відкриває, коли там молоко. Додав чат групи на WebSocket — тепер вона не дзвонить, а пише."),
        ("demo_taras",  "Channels?"),
        ("demo_dmytro", "Так, Django Channels і Redis як channel layer."),
        ("demo_taras",  "У мене ідея: показувати твої нотатки в моєму мобільному застосунку."),
        ("demo_dmytro", "HTML-сторінки тобі там не допоможуть."),
        ("demo_taras",  "Дай мені JSON. GET /api/notes/ — і далі я сам."),
        ("demo_dmytro", "Подивлюсь Django REST Framework. Або взагалі FastAPI."),
        ("demo_taras",  "Мені байдуже на чому, аби дати були в ISO 8601 🙏"),
        ("demo_dmytro", "Записав у нотатку, разом із твоїми «Питаннями до API»."),
        ("demo_taras",  "І авторизація токеном: куки в мобільному — біль."),
        ("demo_dmytro", "Ок, токен. Але спершу тести — не хочу, щоб мамин список зник через мою зміну."),
        ("demo_taras",  "Правильно. Тести на доступ до груп обов'язково."),
        ("demo_dmytro", "Вже пишу: чужий користувач не має бачити сімейні нотатки."),
        ("demo_taras",  "А коли деплой?"),
        ("demo_dmytro", "Коли переїду з ноутбука на сервер. Docker і nginx уже в планах."),
        ("demo_taras",  "Тоді в суботу кодимо разом? Я візьму піцу."),
        ("demo_dmytro", "Домовились! Список покупок на вечір — у групі 👍"),
    ],
}


class Command(BaseCommand):
    help = "Seeds realistic demo data for notes_chat_app (users, notes, todos, chats)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing demo data before seeding.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Allow seeding when DEBUG=False.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError("Demo data seeding is disabled when DEBUG=False. Use --force to override.")

        with transaction.atomic():
            if options["reset"]:
                self.stdout.write(self.style.WARNING("Resetting demo data..."))
                self._reset()

            users = self._create_users()
            if settings.DEMO_LOGIN:
                self._create_demo_admin()
            groups = self._create_groups(users)
            tags = self._create_tags(users)
            notebooks = self._create_notebooks(users)
            notes = self._create_notes(users, notebooks, tags, groups)
            self._create_reminders(users, notes)
            self._create_todo_lists(users)
            self._create_shopping_lists(users, groups)
            self._create_chat_messages(users, groups)
            summary = self._summary(users, groups)

        self.stdout.write(self.style.SUCCESS("Demo data created successfully."))
        self.stdout.write("Login credentials (DEBUG only):")
        for u in USER_DATA:
            self.stdout.write(f"  {u['username']} / {DEMO_PASSWORD}")
        self.stdout.write("")
        for label, count in summary.items():
            self.stdout.write(f"  {label}: {count}")

    # ── Reset ──────────────────────────────────────────────────────────────────

    def _reset(self):
        deleted_users, _ = User.objects.filter(username__startswith=DEMO_USERNAME_PREFIX).delete()
        deleted_groups, _ = DjangoGroup.objects.filter(name__startswith=DEMO_GROUP_PREFIX).delete()
        self.stdout.write(f"  Deleted {deleted_users} users, {deleted_groups} groups and their related data.")

    # ── Users ──────────────────────────────────────────────────────────────────

    def _create_users(self):
        self.stdout.write("Creating demo users...")
        users = {}
        for data in USER_DATA:
            user, _ = User.objects.update_or_create(
                username=data["username"],
                defaults={
                    "email": data["email"],
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "is_active": True,
                    "is_staff": False,
                    "is_superuser": False,
                },
            )
            user.set_password(DEMO_PASSWORD)
            user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    "display_name": data["display_name"],
                    "timezone": data["timezone"],
                    "bio": data["bio"],
                },
            )
            users[data["username"]] = user
        return users

    def _create_demo_admin(self):
        """Гість адмінки на демо-стенді: переглядає, але не змінює. Чужих записів не бачить (admin.py)."""
        user, _ = User.objects.update_or_create(
            username="demo_admin", defaults={"is_staff": True, "is_superuser": False, "is_active": True},
        )
        user.set_password(DEMO_PASSWORD)
        user.save()
        user.user_permissions.set(
            Permission.objects.filter(content_type__app_label="notes_app", codename__startswith="view_")
        )

    # ── Groups ─────────────────────────────────────────────────────────────────

    def _create_groups(self, users):
        self.stdout.write("Creating demo groups...")
        groups = {}
        for slug, display_name, member_usernames in GROUP_DATA:
            group, _ = DjangoGroup.objects.update_or_create(
                name=slug,
                defaults={},
            )
            # Ensure correct members (don't remove extras if already there)
            for username in member_usernames:
                if username in users:
                    group.user_set.add(users[username])
            # Перший учасник зі списку — власник групи.
            owner = users.get(member_usernames[0])
            if owner:
                GroupOwnership.objects.update_or_create(group=group, defaults={"owner": owner})
            groups[slug] = group
        return groups

    # ── Tags ───────────────────────────────────────────────────────────────────

    def _create_tags(self, users):
        self.stdout.write("Creating tags...")
        tags = {}  # {username: {tag_name: Tag}}
        for user in users.values():
            tags[user.username] = {}
            for name, color in TAG_DATA.get(user.username, []):
                tag, _ = Tag.objects.update_or_create(
                    user=user,
                    name=name,
                    defaults={"color": color},
                )
                tags[user.username][name] = tag
        return tags

    # ── Notebooks ──────────────────────────────────────────────────────────────

    def _create_notebooks(self, users):
        self.stdout.write("Creating notebooks...")
        notebooks = {}  # {username: [Notebook, ...]}
        for user in users.values():
            notebooks[user.username] = []
            first = True
            for title, color, is_default in NOTEBOOK_DATA.get(user.username, []):
                if is_default and first:
                    # Ensure only one default
                    Notebook.objects.filter(user=user, is_default=True).update(is_default=False)
                    first = False
                nb, _ = Notebook.objects.update_or_create(
                    user=user,
                    title=title,
                    defaults={"color": color, "is_default": is_default},
                )
                notebooks[user.username].append(nb)
        return notebooks

    # ── Notes ──────────────────────────────────────────────────────────────────

    def _create_notes(self, users, notebooks, tags, groups):
        self.stdout.write("Creating notes...")
        all_notes = {}  # {username: [Note, ...]}
        for user in users.values():
            all_notes[user.username] = []
            user_notebooks = notebooks[user.username]
            user_tags = tags[user.username]

            for idx, (title, content, priority, is_pinned, nb_idx, tag_names, group_slug) in enumerate(
                NOTE_DATA.get(user.username, [])
            ):
                nb = user_notebooks[nb_idx] if nb_idx < len(user_notebooks) else None
                group = groups.get(group_slug) if group_slug else None

                note, _ = Note.objects.update_or_create(
                    user=user,
                    title=title,
                    defaults={
                        "content": content,
                        "priority": priority,
                        "is_pinned": is_pinned,
                        "notebook": nb,
                        "group": group,
                    },
                )
                tag_objs = [user_tags[n] for n in tag_names if n in user_tags]
                note.tags.set(tag_objs)
                all_notes[user.username].append(note)

        return all_notes

    # ── Reminders ──────────────────────────────────────────────────────────────

    def _create_reminders(self, users, all_notes):
        self.stdout.write("Creating reminders...")
        now = timezone.now()
        kyiv = ZoneInfo("Europe/Kyiv")
        today_kyiv = now.astimezone(kyiv).date()
        for user in users.values():
            notes = all_notes[user.username]
            for note_idx, days, hour, message, repeat in REMINDER_DATA.get(user.username, []):
                if note_idx >= len(notes):
                    continue
                note = notes[note_idx]
                day = today_kyiv + timedelta(days=days)
                remind_at = datetime.combine(day, time(hour=hour), tzinfo=kyiv)
                Reminder.objects.update_or_create(
                    note=note,
                    message=message,
                    defaults={
                        "remind_at": remind_at,
                        "repeat_pattern": repeat,
                        # Минулі нагадування — вже надіслані, щоб Celery їх не чіпав.
                        "is_sent": remind_at <= now,
                    },
                )

    # ── Todo Lists ─────────────────────────────────────────────────────────────

    def _create_todo_lists(self, users):
        self.stdout.write("Creating todo lists...")
        user_list = list(users.values())

        for user in user_list:
            for title, description, item_texts, share_usernames in TODO_DATA.get(user.username, []):
                todo, _ = TodoList.objects.update_or_create(
                    user=user,
                    title=title,
                    defaults={"description": description, "is_completed": False},
                )
                # Add items (skip duplicates by text)
                existing_texts = set(todo.items.values_list("text", flat=True))
                for pos, text in enumerate(item_texts, start=1):
                    if text not in existing_texts:
                        TodoItem.objects.create(
                            todo_list=todo,
                            text=text,
                            order_position=pos,
                            is_done=False,
                        )
                # Mark first two items as done to show variety
                done_ids = list(todo.items.order_by("order_position").values_list("id", flat=True)[:2])
                TodoItem.objects.filter(id__in=done_ids).update(is_done=True)

                # Share with specified users
                for username in share_usernames:
                    if username in users:
                        todo.shared_with.add(users[username])

    # ── Shopping Lists ─────────────────────────────────────────────────────────

    def _create_shopping_lists(self, users, groups):
        self.stdout.write("Creating shopping lists...")
        for user in users.values():
            for title, store, items, group_slug in SHOPPING_DATA.get(user.username, []):
                group = groups.get(group_slug) if group_slug else None
                sl, _ = ShoppingList.objects.update_or_create(
                    user=user,
                    title=title,
                    defaults={"store_name": store, "group": group},
                )
                existing_names = set(sl.items.values_list("name", flat=True))
                for name, qty, unit, price in items:
                    if name not in existing_names:
                        ShopItem.objects.create(
                            shopping_list=sl,
                            name=name,
                            quantity=qty,
                            unit=unit,
                            estimated_price=price,
                            is_purchased=False,
                        )
                # Mark first item as purchased to show variety
                first_id = sl.items.order_by("id").values_list("id", flat=True).first()
                if first_id:
                    ShopItem.objects.filter(id=first_id).update(is_purchased=True)

    # ── Chat Messages ──────────────────────────────────────────────────────────

    def _create_chat_messages(self, users, groups):
        self.stdout.write("Creating chat messages...")
        base_time = timezone.now() - timedelta(hours=3)

        for group_slug, messages in CHAT_DATA.items():
            group = groups.get(group_slug)
            if group is None:
                continue
            # Clear existing demo messages for this group to stay idempotent
            ChatMessage.objects.filter(
                group=group,
                content__in=[text for _, text in messages],
            ).delete()

            for offset_minutes, (username, text) in enumerate(messages):
                author = users.get(username)
                if author is None:
                    continue
                msg_time = base_time + timedelta(minutes=offset_minutes * 4)
                ChatMessage.objects.create(
                    group=group,
                    author=author,
                    content=text,
                )
                # Update timestamp directly (auto_now_add prevents normal assignment)
                ChatMessage.objects.filter(
                    group=group, author=author, content=text
                ).order_by("-id").update(timestamp=msg_time)

    # ── Summary ────────────────────────────────────────────────────────────────

    def _summary(self, users, groups):
        user_qs = User.objects.filter(username__startswith=DEMO_USERNAME_PREFIX)
        return {
            "Users":          user_qs.count(),
            "Groups":         DjangoGroup.objects.filter(name__startswith=DEMO_GROUP_PREFIX).count(),
            "Tags":           Tag.objects.filter(user__in=user_qs).count(),
            "Notebooks":      Notebook.objects.filter(user__in=user_qs).count(),
            "Notes":          Note.objects.filter(user__in=user_qs).count(),
            "Reminders":      Reminder.objects.filter(note__user__in=user_qs).count(),
            "Todo lists":     TodoList.objects.filter(user__in=user_qs).count(),
            "Todo items":     TodoItem.objects.filter(todo_list__user__in=user_qs).count(),
            "Shopping lists": ShoppingList.objects.filter(user__in=user_qs).count(),
            "Shop items":     ShopItem.objects.filter(shopping_list__user__in=user_qs).count(),
            "Chat messages":  ChatMessage.objects.filter(group__in=groups.values()).count(),
        }
