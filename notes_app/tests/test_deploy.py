"""Те, що відрізняє хмару від ноутбука: адреса бази і підказка демо-входу."""
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from notes_app.models import Note, ShoppingList
from notes_project.database_url import database_from_url


class DatabaseUrlTests(SimpleTestCase):
    def test_local_address(self):
        db = database_from_url("postgres://notes_user:notes_pass@db:5432/notes_db")
        self.assertEqual(
            (db["USER"], db["PASSWORD"], db["HOST"], db["PORT"], db["NAME"], db["OPTIONS"]),
            ("notes_user", "notes_pass", "db", 5432, "notes_db", {}),
        )

    def test_cloud_address_without_port_and_with_ssl(self):
        db = database_from_url(
            "postgresql://alex:secret@ep-cool.eu-central-1.aws.neon.tech/neondb"
            "?sslmode=require&channel_binding=require"
        )
        self.assertEqual((db["HOST"], db["PORT"], db["NAME"]),
                         ("ep-cool.eu-central-1.aws.neon.tech", 5432, "neondb"))
        self.assertEqual(db["OPTIONS"], {"sslmode": "require", "channel_binding": "require"})

    def test_encoded_password(self):
        self.assertEqual(database_from_url("postgres://u:p%40s%2Fs@h/d")["PASSWORD"], "p@s/s")

    def test_wrong_address_does_not_reveal_the_password(self):
        for url in ("mysql://u:secret@h/d", "postgres://u:secret@h", "secret"):
            with self.subTest(url=url), self.assertRaises(ValueError) as caught:
                database_from_url(url)
            self.assertNotIn("secret", str(caught.exception))


class DemoLoginHintTests(TestCase):
    def test_hidden_by_default(self):
        self.assertNotContains(self.client.get(reverse("login")), "demo_olena")

    @override_settings(DEMO_LOGIN=True)
    def test_shown_on_a_demo_site(self):
        page = self.client.get(reverse("login"))
        for text in ("demo_dmytro", "demo_olena", "demo_taras", "demo1234"):
            self.assertContains(page, text)


class DemoRegistrationTests(TestCase):
    FORM = {"username": "guest", "password1": "Long-pass-2026", "password2": "Long-pass-2026"}

    def test_ordinary_site_starts_empty(self):
        self.client.post(reverse("notes_app:register"), self.FORM)
        self.assertFalse(User.objects.get(username="guest").notes.exists())

    @override_settings(DEMO_LOGIN=True)
    def test_guest_sees_content_and_can_chat_in_an_own_group(self):
        User.objects.create_user("demo_olena")
        page = self.client.post(reverse("notes_app:register"), self.FORM, follow=True)
        self.assertContains(page, "Що тут спробувати")
        guest = User.objects.get(username="guest")
        self.assertEqual((guest.todo_lists.count(), guest.shopping_lists.count()), (1, 1))

        self.client.post(reverse("notes_app:group_create"), {"name": "Моя група"})
        group = guest.groups.get()
        detail = reverse("notes_app:group_detail", args=[group.pk])
        self.client.post(detail, {"action": "add", "username": "demo_olena"})
        self.assertEqual(group.user_set.count(), 2)
        self.assertEqual(self.client.get(reverse("notes_app:group_chat", args=[group.pk])).status_code, 200)


@override_settings(DEMO_LOGIN=True)
class DemoAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_data", "--force", stdout=StringIO())
        cls.stranger = User.objects.create_user("stranger")
        cls.private = Note.objects.create(user=cls.stranger, title="Чужа приватна нотатка")
        ShoppingList.objects.create(user=cls.stranger, title="Чужий список")

    MODELS = ("note", "notebook", "tag", "reminder", "todolist", "shoppinglist", "chatmessage", "groupownership")

    def test_demo_admin_only_views_demo_records(self):
        self.assertTrue(self.client.login(username="demo_admin", password="demo1234"))
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)
        for model in self.MODELS:
            with self.subTest(model=model):
                page = self.client.get(reverse(f"admin:notes_app_{model}_changelist"))
                self.assertEqual(page.status_code, 200)
                self.assertNotContains(page, "stranger")
                self.assertEqual(self.client.get(reverse(f"admin:notes_app_{model}_add")).status_code, 403)
        demo_note = Note.objects.filter(user__username="demo_olena").first()
        self.assertEqual(self.client.get(reverse("admin:notes_app_note_change", args=[demo_note.pk])).status_code, 200)
        # чужу нотатку не відкрити й за прямою адресою, а змінити не можна жодної
        self.assertEqual(self.client.get(reverse("admin:notes_app_note_change", args=[self.private.pk])).status_code, 302)
        self.assertEqual(self.client.post(reverse("admin:notes_app_note_change", args=[demo_note.pk]), {}).status_code, 403)
        for name in ("auth_user", "auth_group"):
            self.assertEqual(self.client.get(reverse(f"admin:{name}_changelist")).status_code, 403)

    def test_superuser_sees_and_edits_everything(self):
        self.client.force_login(User.objects.create_superuser("root"))
        for model in self.MODELS:
            self.assertEqual(self.client.get(reverse(f"admin:notes_app_{model}_changelist")).status_code, 200)
            self.assertEqual(self.client.get(reverse(f"admin:notes_app_{model}_add")).status_code, 200)
        for name in ("auth_user", "auth_group"):
            self.assertEqual(self.client.get(reverse(f"admin:{name}_changelist")).status_code, 200)
            self.assertEqual(self.client.get(reverse(f"admin:{name}_add")).status_code, 200)
        self.assertContains(self.client.get(reverse("admin:notes_app_note_changelist")), "Чужа приватна нотатка")

    @override_settings(DEMO_LOGIN=False)
    def test_ordinary_site_has_no_demo_admin(self):
        call_command("seed_demo_data", "--force", "--reset", stdout=StringIO())
        self.assertFalse(User.objects.filter(username="demo_admin").exists())
