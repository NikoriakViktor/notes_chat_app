---
title: "Вхід, сесія і права доступу Django за одну сторінку"
description: "Після входу Django записує сесію, браузер зберігає cookie, а middleware ставить request.user. Далі view має вибрати лише дозволені записи."
---

# Вхід, сесія і права доступу Django за одну сторінку

**Коротко.** Після входу Django записує сесію, браузер зберігає cookie, а middleware ставить `request.user`. Далі view має вибрати лише дозволені записи. Самого `pk` в адресі замало: перевір власника або групу, інакше можна відкрити чужу нотатку.

> Authentication відповідає на питання хто ти, authorization - що тобі дозволено.

## Що ти вивчиш

- базову ментальну модель теми;
- як тема працює у Django;
- де її побачити у фінальному проєкті;
- як перевірити, що розуміння не лише теоретичне.

## Передумови

- Вміти відкрити репозиторій.
- Розуміти, що всі шляхи в документації відносні до кореня `notes_chat_app`.

## Flow

```mermaid
flowchart TD
Login --> Session --> Cookie --> AuthenticationMiddleware --> request_user
request_user --> ScopedQueryset --> ObjectPermission

classDef step     fill:#eceff1,stroke:#546e7a,stroke-width:1px,color:#1a1a1a;
classDef success  fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1a1a1a;
classDef warning  fill:#fff8e1,stroke:#e65100,stroke-width:2px,color:#1a1a1a;
class Login,Session,Cookie,AuthenticationMiddleware step;
class ObjectPermission success;
class request_user,ScopedQueryset warning;
```

## IDOR

Не можна брати object лише за `pk`. Треба scope: owner, shared user або group membership.

## У проєкті

- Notes видно owner або members group.
- Редагувати чужу group note не дозволено.
- Chat consumer перевіряє membership при connect.

## Де це знайти у фінальному проєкті

| Файл | Що подивитися |
| --- | --- |
| `notes_app/views.py` | owner/group checks |
| `notes_app/selectors.py` | scoped querysets |
| `notes_app/consumers.py` | membership check |

## Практичне завдання

Напишіть test, який доводить, що user не бачить чужий object.

## Контрольні питання

- Що є входом у цей процес?
- Який результат очікується?
- Де найчастіше виникає помилка?
- Яка команда або test допомагає перевірити зміну?

## Далі

Далі: [Testing and quality](../08_testing_and_quality/README.md).
