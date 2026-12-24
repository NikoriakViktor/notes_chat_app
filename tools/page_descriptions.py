"""Give every built page its own meta description.

Zensical and MkDocs fall back to the book's site_description on pages that set none, so all
chapters share one snippet in search results. After the build, this script finds those shared
defaults (descriptions repeated on 5+ pages: one per language in a bilingual book) and replaces
them, page by page, with the page's own first real paragraph (about 155 characters, cut at a word).
Pages with their own `description:` front matter and the home pages keep theirs.
og:description and twitter:description get the same text when they repeat a default.

The <title> comes from the menu label, and many sections have an "Overview", a "Checkpoint" or
"Migrations". Pages of one language that share a title get their own heading instead; if the
headings are equal too, the heading of the section is added.

Usage:  python tools/page_descriptions.py site
"""

from __future__ import annotations

import html
import re
import sys
from collections import Counter
from pathlib import Path

LIMIT = 155
META = re.compile(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")([^"]*)(")')
DESC = re.compile(r'<meta name="description" content="([^"]*)"')
ARTICLE = re.compile(r'<article[^>]*>(.*?)</article>', re.S)
PARA = re.compile(r'<(p|blockquote|li)\b[^>]*>(.*?)</\1>', re.S)
SKIP = re.compile(r'colab\.research\.google\.com|Open In Colab|^\s*$')


def text_of(fragment: str) -> str:
    fragment = re.sub(r'<(script|style)\b.*?</\1>', ' ', fragment, flags=re.S)
    fragment = re.sub(r'<[^>]+>', ' ', fragment)
    text = re.sub(r'\s+', ' ', html.unescape(fragment)).strip()
    return re.sub(r'\s+([,.;:!?…)])', r'\1', text).replace('( ', '(')


def shorten(text: str) -> str:
    if len(text) <= LIMIT:
        return text
    cut = text[: LIMIT - 1]
    cut = cut[: cut.rfind(' ')] if ' ' in cut else cut
    return cut.rstrip(' ,;:—-') + '…'


def first_paragraph(page: str) -> str | None:
    match = ARTICLE.search(page)
    body = match.group(1) if match else page
    parts: list[str] = []
    for _, inner in PARA.findall(body):  # a short lead-in ("…:") is joined with what follows
        if SKIP.search(inner):
            continue
        text = text_of(inner)
        if len(text) < 20 and not parts:
            continue
        parts.append(text)
        if sum(map(len, parts)) >= 110:
            break
    return shorten(' '.join(parts)) if parts and sum(map(len, parts)) >= 40 else None


TITLE = re.compile(r'<title>(.*?)</title>', re.S)
SOCIAL_TITLE = re.compile(r'(<meta (?:name|property)="(?:og:title|twitter:title)" content=")([^"]*)(")')
H1 = re.compile(r'<h1\b[^>]*>(.*?)</h1>', re.S)


def heading(page: str) -> str:
    match = H1.search(page)
    return text_of(re.sub(r'<a class="headerlink".*?</a>', '', match.group(1), flags=re.S)) if match else ''


def unique_titles(site: Path) -> int:
    """A title shared by several pages tells neither a reader nor a search engine which page is which."""
    pages = {p: p.read_text(encoding='utf-8') for p in site.rglob('*.html') if p.name != '404.html'}
    shared: dict[tuple[bool, str], list[Path]] = {}
    for path, page in pages.items():
        if (match := TITLE.search(page)) and 'http-equiv="refresh"' not in page:
            shared.setdefault((path.is_relative_to(site / 'en'), match.group(1)), []).append(path)
    changed = 0
    for (english, old), group in shared.items():
        if len(group) < 2:
            continue
        book = old.partition(' - ')[2]                                  # "Overview - Notes Chat App — …"
        own = {path: heading(pages[path]) for path in group}
        # the heading may already be the title of a page outside the group
        others = {t.partition(' - ')[0] for (lang, t), g in shared.items() if lang == english and t != old}
        repeated = Counter(own.values()) + Counter({name: 1 for name in others})
        for path, name in own.items():
            section = pages.get(path.parent.parent / 'index.html')
            if repeated[name] > 1 and section and (above := heading(section)) not in ('', name):
                name = f'{name}: {above}'
            if not name or not book:
                continue
            title = html.escape(f'{name} - ', quote=False) + book
            page = TITLE.sub(lambda m: f'<title>{title}</title>', pages[path], count=1)
            social = title.replace('"', '&quot;')
            page = SOCIAL_TITLE.sub(lambda m: m.group(1) + social + m.group(3), page)
            path.write_text(page, encoding='utf-8')
            changed += 1
    return changed


def main(site: Path) -> None:
    pages = [p for p in site.rglob('*.html') if p.name != '404.html']
    found = {p: DESC.search(p.read_text(encoding='utf-8')) for p in pages}
    counts = Counter(m.group(1) for m in found.values() if m)
    if not counts:
        print('page_descriptions: no meta descriptions found')
        return
    defaults = {text for text, n in counts.items() if n >= 5}
    homes = {site / 'index.html'} | {p for p in site.glob('*/index.html') if p.parent.name in {'en', 'uk'}}
    changed = 0
    for page_path, match in found.items():
        if not match or match.group(1) not in defaults or page_path in homes:
            continue
        page = page_path.read_text(encoding='utf-8')
        own = first_paragraph(page)
        if not own:
            continue
        value = html.escape(own, quote=True)
        new = META.sub(lambda m: m.group(1) + value + m.group(3) if m.group(2) in defaults else m.group(0), page)
        if new != page:
            page_path.write_text(new, encoding='utf-8')
            changed += 1
    print(f'page_descriptions: {changed} of {len(pages)} pages got their own description')


if __name__ == '__main__':
    root = Path(sys.argv[1] if len(sys.argv) > 1 else 'site')
    main(root)
    print(f'page_descriptions: {unique_titles(root)} pages got a title of their own')
