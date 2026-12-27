"""Leave a redirect at the address of every page that was merged into another one.

GitHub Pages cannot answer 301, so each old address gets a small page with an instant
meta refresh and a canonical link: Google treats that as a permanent redirect.
Run it last, after the sitemaps and descriptions: redirects belong in neither.

Usage:  python tools/redirects.py site
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

BASE = "https://nikoriak.dev/notes_chat_app/"

# The one-file versions of the tutorial steps were merged into the steps on 2026-12-27.
MOVED = {
    "tutorials/01_first_django_page/": "tutorials/01_hello_django/",
    "tutorials/02_first_model_tutorial/": "tutorials/02_first_model/",
    "tutorials/03_crud/": "tutorials/03_crud_and_architecture/",
    "tutorials/04_templates_bootstrap/": "tutorials/04_templates_and_forms/",
    "tutorials/05_authentication/": "tutorials/05_auth_and_security/",
    "tutorials/06_testing_tutorial/": "tutorials/06_testing/",
    "tutorials/07_async/": "tutorials/07_async_django/",
    "tutorials/08_celery/": "tutorials/08_background_tasks/",
    "tutorials/09_deployment_tutorial/": "tutorials/09_deployment/",
    "tutorials/README_1/": "tutorials/01_hello_django/",
    "tutorials/README_2/": "tutorials/02_first_model/",
    "tutorials/README_3/": "tutorials/03_crud_and_architecture/",
    "tutorials/README_4/": "tutorials/03_crud_and_architecture/cbv/",
    "tutorials/README_5/": "tutorials/04_templates_and_forms/",
    "tutorials/README_6/": "tutorials/05_auth_and_security/",
    "tutorials/README_7/": "tutorials/06_testing/",
    "tutorials/README_8/": "tutorials/07_async_django/",
    "tutorials/README_9/": "tutorials/09_deployment/",
    # Reference pages that repeated the steps.
    "ARCHITECTURE/": "02_django_core/django_mermaid_full/",
    "TROUBLESHOOTING/": "reference/django_errors/",
    "reference/commands/": "tutorials/09_deployment/development_workflow/",
    "reference/deployment_cheatsheet/": "tutorials/09_deployment/production_checklist/",
    "reference/git_cheatsheet/": "00_getting_started/prerequisites/",
    # The labs became tasks with solutions at the end of the steps.
    "labs/": "tutorials/",
    "labs/orm_lab/": "tutorials/03_crud_and_architecture/checkpoint/",
    "labs/forms_lab/": "tutorials/04_templates_and_forms/checkpoint/",
    "labs/testing_lab/": "tutorials/06_testing/checkpoint/",
    "labs/async_lab/": "tutorials/07_async_django/checkpoint/",
}

PAGE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{title}</title>
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={url}">
</head>
<body><p>{title}: <a href="{url}">{url}</a></p></body>
</html>
"""


def write_redirects(site: Path, moved: dict[str, str] = MOVED, base: str = BASE) -> int:
    """Write the redirects in both languages; refuse one that hides a page or leads nowhere."""
    written = 0
    for prefix, lang, title in (("", "uk", "Сторінку перенесено"), ("en/", "en", "This page has moved")):
        for old, new in moved.items():
            source, target = site / prefix / old / "index.html", site / prefix / new / "index.html"
            if source.exists() and 'http-equiv="refresh"' not in source.read_text(encoding="utf-8"):
                raise ValueError(f"A page still exists at the old address: {source}")
            if not target.is_file():
                raise ValueError(f"The redirect leads nowhere: {target}")
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(PAGE.format(lang=lang, title=title, url=escape(base + prefix + new, quote=True)), encoding="utf-8")
            written += 1
    return written


if __name__ == "__main__":
    print(f"redirects: {write_redirects(Path(sys.argv[1] if len(sys.argv) > 1 else 'site'))} old addresses")
