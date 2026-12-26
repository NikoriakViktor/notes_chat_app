---
title: "View, service, selector у Django за одну сторінку"
description: "Правило просте: selector читає дані, service змінює їх, view координує HTTP. Якщо не знаєш, куди покласти код, спитай, чи змінює він базу."
---

# View, service, selector у Django за одну сторінку

**Коротко.** Правило просте: selector читає дані, service змінює їх, view координує HTTP. Якщо не знаєш, куди покласти код, спитай, чи змінює він базу. Ця сторінка дає правило й завдання, а приклади з кодом є в главі про services і selectors.

> Selector читає дані, service змінює дані, view координує HTTP.

## Що ти вивчиш

- базову ментальну модель теми;
- як тема працює у Django;
- де її побачити у фінальному проєкті;
- як перевірити, що розуміння не лише теоретичне.

## Передумови

- Вміти відкрити репозиторій.
- Розуміти, що всі шляхи в документації відносні до кореня `notes_chat_app`.

## Правило

| Шар | Робить | Не робить |
| --- | --- | --- |
| View | request, permissions, forms, render/redirect | складний ORM |
| Selector | SELECT queries | mutations |
| Service | create/update/delete, transaction | HTML response |

Це робить code testable: service можна тестувати без HTTP, selector можна оптимізувати без зміни template.

## Де це знайти у фінальному проєкті

| Файл | Що подивитися |
| --- | --- |
| `notes_app/selectors.py` | read layer |
| `notes_app/services.py` | write layer |
| `notes_app/tests/test_services.py` | service tests |

## Практичне завдання

Винесіть один повторюваний query у selector і додайте test.

## Контрольні питання

- Що є входом у цей процес?
- Який результат очікується?
- Де найчастіше виникає помилка?
- Яка команда або test допомагає перевірити зміну?

## Далі

Далі: [Auth and security](../07_auth_and_security/README.md).
