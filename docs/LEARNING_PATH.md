---
title: "Як вивчити Django з нуля: план із десяти кроків"
description: "Вчи Django в такому порядку: HTTP, шлях запиту, моделі й ORM, форми та шаблони, архітектура, вхід і права, тести, async, сервер."
---

# Як вивчити Django з нуля: план із десяти кроків

**Коротко.** Вчи Django в такому порядку: HTTP, шлях запиту, моделі й ORM, форми та шаблони, архітектура, вхід і права, тести, async, сервер. Після кожного кроку є завдання для перевірки: зробив його – іди далі. Десятий крок збирає все в одному застосунку.

Цей маршрут веде від базової web-моделі до фінального Django-проєкту. Читайте розділи послідовно, якщо ви початківець. Кожен крок — момент історії Дмитра, який пояснює, навіщо з'являється ця частина застосунку. Якщо вам потрібен лише проєкт, переходьте до `12_final_project`.

## 1. Internet і HTTP

Історія: перш ніж писати Django, Дмитро хоче зрозуміти, що відбувається між браузером і сервером.

Почніть з [web foundations](01_web_foundations/README.md). Мета - зрозуміти, що browser не викликає Python напряму. Він надсилає HTTP request до server.

Контроль: поясніть різницю між URL, DNS, IP, TCP port і HTTP path.

## 2. Django architecture

Історія: перша сторінка `/notes/` — і шлях запиту до функції Дмитра.

Перейдіть до [Django core](02_django_core/README.md). Мета - побачити Django як конвеєр: middleware -> URL dispatcher -> view -> template/response.

Контроль: знайдіть route `/notes/` у `notes_app/urls.py`.

## 3. Database і ORM

Історія: нотатки мають переживати перезапуск сервера.

Читайте [database and ORM](03_database_and_orm/README.md). Мета - зрозуміти, чому `models.py` є схемою домену, а migrations є історією зміни БД.

Контроль: поясніть зв'язки `Note`, `Notebook`, `Tag`, `Reminder`.

## 4. Forms і templates

Історія: нотатки має бути зручно додавати з телефона, і форма не пропускає сміття.

Читайте [forms](04_forms_and_validation/README.md) і [frontend/templates](05_frontend_and_templates/README.md). Мета - зрозуміти trust boundary: browser input не можна довіряти, server має validate.

Контроль: знайдіть `NoteForm.__init__` і поясніть, чому він приймає `user`.

## 5. Application architecture

Історія: з'явилися справи й список покупок, views розпухли.

Читайте [services/selectors](06_application_architecture/README.md). Мета - відділити HTTP, читання даних і зміну даних.

Контроль: назвіть один selector і один service з поточного проєкту.

## 6. Auth і security

Історія: застосунком користуються мама Олена й друг Тарас; кожен бачить своє, спільне — через групу.

Читайте [auth and security](07_auth_and_security/README.md). Мета - відрізняти authentication від authorization і не допустити IDOR.

Контроль: поясніть, чому `@login_required` не достатній для `note_detail`.

## 7. Testing і CI

Історія: мамин список покупок не має зникнути через зміну Дмитра.

Читайте [testing](08_testing_and_quality/README.md). Мета - вміти перевірити model, service, form, view, consumer і E2E flow.

Контроль: запустіть один test module після встановлення dependencies.

## 8. Async і WebSocket

Історія: «я вже купила молоко» має з'являтися в чаті одразу.

Читайте [async and realtime](09_async_and_realtime/README.md). Мета - зрозуміти, чому chat використовує ASGI і Consumer.

Контроль: намалюйте flow від `group_chat.js` до `GroupChatConsumer`.

## 9. Linux, Docker, deployment

Історія: застосунок має працювати не лише на ноутбуці Дмитра.

Читайте [Linux and DevOps](10_linux_and_devops/README.md) і [deployment](11_deployment/README.md). Мета - відрізнити GitHub, CI, server і production runtime.

Контроль: поясніть, чому `DEBUG=True` не можна залишати на server.

## 10. Final project

Історія: Тарас просить JSON для свого мобільного застосунку — REST API і міст у книгу FastAPI.

Читайте [final project](12_final_project/README.md). Мета - зібрати всі концепції в одному реальному codebase.

Контроль: відкрийте [feature map](12_final_project/feature_map.md) і перевірте кожну feature у коді.
