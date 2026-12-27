---
title: "Тести Django REST API: APITestCase і force_authenticate"
description: "APITestCase дає клієнта, який надсилає JSON через format='json' і входить через force_authenticate."
---

# Тести Django REST API: APITestCase і force_authenticate

**Коротко.** `APITestCase` дає клієнта, який надсилає JSON через `format="json"` і входить через `force_authenticate`. Перевір щонайменше три речі: без входу API закрите, чужих нотаток не видно, а змінити чужу нотатку не можна.

Що вже є: робоче API нотаток. Що додає ця сторінка: **тести API** — `APITestCase` і перевірка, що чужі нотатки недоступні.

## `APITestCase` і дві групи користувачів { #setup }

```python
# notes_app/tests/test_api.py
from django.contrib.auth.models import Group, User
from rest_framework.test import APITestCase

from notes_app import services


class NoteApiTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass-alice")
        self.bob = User.objects.create_user("bob", password="pass-bob")
        self.family = Group.objects.create(name="Сім'я")
        self.alice.groups.add(self.family)
        self.bob.groups.add(self.family)
        self.private = services.create_note(user=self.alice, title="Особиста нотатка Аліси")
        self.shared = services.create_note(user=self.alice, title="Список покупок", group=self.family)
```

- `APITestCase` — той самий `TestCase` з транзакцією на тест, але `self.client` — це `APIClient`: уміє `format="json"` і `force_authenticate`.
- Дані створюються **через services**, як у справжньому застосунку, а не через `Note.objects.create`.
- Дві нотатки Аліси — особиста і групова — дають обидва випадки доступу для Боба.

---

## П'ять тестів — п'ять правил { #tests }

```python
    def test_login_required(self):
        self.assertEqual(self.client.get("/api/notes/").status_code, 403)

    def test_bob_sees_only_group_notes(self):
        self.client.force_authenticate(self.bob)
        titles = [n["title"] for n in self.client.get("/api/notes/").data]
        self.assertEqual(titles, ["Список покупок"])
        self.assertEqual(self.client.get(f"/api/notes/{self.private.pk}/").status_code, 404)

    def test_create_sets_owner_from_request(self):
        self.client.force_authenticate(self.bob)
        response = self.client.post("/api/notes/", {"title": "Нотатка Боба", "priority": 4}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["priority_label"], "🔴 Терміново")
        self.assertEqual(services.Note.objects.get(pk=response.data["id"]).user, self.bob)

    def test_pin_toggles(self):
        self.client.force_authenticate(self.alice)
        first = self.client.post(f"/api/notes/{self.private.pk}/pin/").data["is_pinned"]
        second = self.client.post(f"/api/notes/{self.private.pk}/pin/").data["is_pinned"]
        self.assertEqual((first, second), (True, False))

    def test_group_member_cannot_pin_others_note(self):
        """Учасник групи бачить групову нотатку, але змінювати її може лише власник."""
        self.client.force_authenticate(self.bob)
        response = self.client.post(f"/api/notes/{self.shared.pk}/pin/")
        self.assertEqual(response.status_code, 403)
        self.shared.refresh_from_db()
        self.assertFalse(self.shared.is_pinned)
```

| Тест | Яке правило захищає | Що зламається, якщо тест упаде |
|---|---|---|
| `test_login_required` | API без входу закрите | будь-хто читає нотатки |
| `test_bob_sees_only_group_notes` | **IDOR**: список і пряма адреса обмежені selector-ом | Боб читає особисті нотатки Аліси |
| `test_create_sets_owner_from_request` | власник — з `request.user`, не з тіла | нотатки «від імені» інших |
| `test_pin_toggles` | `pin` перемикає туди й назад | дія ламає стан нотатки |
| `test_group_member_cannot_pin_others_note` | **читати ≠ змінювати**: учасник групи бачить нотатку, але `pin` для нього — `403` | API обходить правило `note_edit`: Боб змінює нотатку Аліси ([чому](viewset_and_router.md#pin-owner)) |

`force_authenticate(user)` пропускає вхід: тест перевіряє API, а не форму логіну. Як працює сам вхід, перевіряють тести views з [Кроку 6](../06_testing/test_views.md).

!!! tip "Переконайся, що IDOR-тест справді ловить помилку"
    Тимчасово заміни в `NoteViewSet.list` виклик selector-а на `Note.objects.all()` і запусти тести: `test_bob_sees_only_group_notes` має впасти. Поверни selector — тест знову зелений. Тест, який ніколи не падав, нічого не доводить.

    Те саме з `test_group_member_cannot_pin_others_note`: прибери в `pin` рядки з `PermissionDenied` — тест упаде з `200 != 403`.

---

## Запуск { #run }

З кореня репозиторію, у Docker (PostgreSQL піднімається автоматично):

```text
$ docker compose run --rm web python manage.py test notes_app.tests.test_api -v 2
...
System check identified no issues (0 silenced).
test_bob_sees_only_group_notes (notes_app.tests.test_api.NoteApiTests.test_bob_sees_only_group_notes) ... ok
test_create_sets_owner_from_request (notes_app.tests.test_api.NoteApiTests.test_create_sets_owner_from_request) ... ok
test_group_member_cannot_pin_others_note (notes_app.tests.test_api.NoteApiTests.test_group_member_cannot_pin_others_note)
Учасник групи бачить групову нотатку, але змінювати її може лише власник. ... ok
test_login_required (notes_app.tests.test_api.NoteApiTests.test_login_required) ... ok
test_pin_toggles (notes_app.tests.test_api.NoteApiTests.test_pin_toggles) ... ok

----------------------------------------------------------------------
Ran 5 tests in 1.292s

OK
Destroying test database for alias 'default' ('test_notes_db')...
```

У CI (`.github/workflows/django-tests.yml`) `notes_app.tests.test_api` входить і в основний прогін тестів, і в звіт покриття — нічого додавати не треба.

---

## Помилки та проблеми

| Помилка | Наслідок | Як правильно |
|---|---|---|
| Тестувати лише «читання» групової нотатки | дія, що змінює її (`pin`), може пропускати не-власника непомітно | окремий тест на `403` для учасника групи |
| Тест, який ніколи не падав | нічого не доводить | тимчасово зламати перевірку й переконатися, що тест червоний |

---

**Поглиблено:** [Django Testing](../../08_testing_and_quality/django_testing_full.md), [Testing Cheatsheet](../../reference/testing_cheatsheet.md).

**Далі:** [Що далі: JWT і кеш](jwt_and_cache.md).
