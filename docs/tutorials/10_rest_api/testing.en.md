---
title: "Django REST Framework testing: APITestCase, force_authenticate"
description: "APITestCase gives you a client that sends JSON with format='json' and logs in with force_authenticate."
---

# Django REST Framework testing: APITestCase, force_authenticate

**In short.** `APITestCase` gives you a client that sends JSON with `format="json"` and logs in with `force_authenticate`. Check at least three things: the API is closed without login, someone else's notes are not visible, and they cannot be changed.

What you already have: a working notes API. What this page adds: **API tests** — `APITestCase` and a check that other people's notes are out of reach.

## `APITestCase` and two users in a group { #setup }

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

- `APITestCase` is the same `TestCase` with a transaction per test, but `self.client` is an `APIClient`: it supports `format="json"` and `force_authenticate`.
- The data is created **through services**, as in the real application, not through `Note.objects.create`.
- Alice's two notes, a personal one and a group one, give Bob both access cases.

---

## Five tests, five rules { #tests }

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
        """A group member sees the group note, but only the owner may modify it."""
        self.client.force_authenticate(self.bob)
        response = self.client.post(f"/api/notes/{self.shared.pk}/pin/")
        self.assertEqual(response.status_code, 403)
        self.shared.refresh_from_db()
        self.assertFalse(self.shared.is_pinned)
```

| Test | Which rule it protects | What breaks if the test fails |
|---|---|---|
| `test_login_required` | the API is closed without login | anyone reads the notes |
| `test_bob_sees_only_group_notes` | **IDOR**: the list and the direct address are limited by the selector | Bob reads Alice's personal notes |
| `test_create_sets_owner_from_request` | the owner comes from `request.user`, not from the body | notes created "on behalf of" others |
| `test_pin_toggles` | `pin` toggles back and forth | the action breaks the note's state |
| `test_group_member_cannot_pin_others_note` | **reading ≠ modifying**: a group member sees the note, but `pin` gives them `403` | the API bypasses the `note_edit` rule: Bob modifies Alice's note ([why](viewset_and_router.md#pin-owner)) |

`force_authenticate(user)` skips the login: the test checks the API, not the login form. The login itself is checked by the view tests from [Step 6](../06_testing/test_views.md).

!!! tip "Make sure the IDOR test really catches the bug"
    Temporarily replace the selector call in `NoteViewSet.list` with `Note.objects.all()` and run the tests: `test_bob_sees_only_group_notes` must fail. Put the selector back and the test is green again. A test that has never failed proves nothing.

    The same with `test_group_member_cannot_pin_others_note`: remove the `PermissionDenied` lines from `pin` — the test fails with `200 != 403`.

---

## Running { #run }

From the repository root, in Docker (PostgreSQL starts automatically):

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

In CI (`.github/workflows/django-tests.yml`), `notes_app.tests.test_api` is part of both the main test run and the coverage report, so there is nothing to add.

---

## Mistakes and problems

| Mistake | Consequence | The right way |
|---|---|---|
| Testing only "reading" a group note | an action that modifies it (`pin`) can let a non-owner through unnoticed | a separate test for `403` for a group member |
| A test that has never failed | proves nothing | temporarily break the check and make sure the test goes red |

---

**In depth:** [Django Testing](../../08_testing_and_quality/django_testing_full.md), [Testing Cheatsheet](../../reference/testing_cheatsheet.md).

**Next:** [What's next: JWT and cache](jwt_and_cache.md).
