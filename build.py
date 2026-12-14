#!/usr/bin/env python3
"""
Avalon Investments: site builder

Splits source.html into clean URL folders:
  index.html          -> avaloninvestments.in/
  research/index.html -> avaloninvestments.in/research
  about/index.html    -> avaloninvestments.in/about
  contact/index.html  -> avaloninvestments.in/contact

It also fills the "Recent coverage" list on the home page. Every report on the
research page that carries a data-date attribute is a candidate. The five with
the latest dates are shown, newest first. Items with the same date keep the
order they have on the research page.
"""

import html
import os
import re

PAGE_CONFIG = {
    'home':     ('index.html',          'Avalon Investments | Independent Equity Research'),
    'research': ('research/index.html', 'Research | Avalon Investments'),
    'about':    ('about/index.html',    'About | Avalon Investments'),
    'contact':  ('contact/index.html',  'Contact | Avalon Investments'),
}

RECENT_COUNT = 5
RECENT_START = '<!-- @@RECENT:START@@ -->'
RECENT_END = '<!-- @@RECENT:END@@ -->'

ARROW = '<svg class="research-arrow" viewBox="0 0 24 24"><path d="M5 12h14M12 5l7 7-7 7"/></svg>'


def extract_page_content(source, page_id):
    start_marker = f'<!-- @@PAGE:{page_id}@@ -->'
    end_marker = f'<!-- @@END:{page_id}@@ -->'
    start = source.index(start_marker) + len(start_marker)
    end = source.index(end_marker)
    return source[start:end].strip()


def recent_items(research_html):
    """Find every tagged report on the research page, newest first."""
    items = []
    for order, tag in enumerate(re.finditer(r'<[a-zA-Z]+\b[^>]*\bdata-date="[^"]*"[^>]*>', research_html)):
        attrs = dict(re.findall(r'\bdata-(date|tag|title|meta|href)="([^"]*)"', tag.group(0)))
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', attrs.get('date', '')):
            print(f"Skipped a report with a missing or badly written date: {attrs.get('title', '?')}")
            continue
        if not all(attrs.get(k) for k in ('tag', 'title', 'meta', 'href')):
            print(f"Skipped a report with missing details: {attrs.get('title', '?')}")
            continue
        items.append((attrs['date'], -order, attrs))
    items.sort(reverse=True)
    return [attrs for _, _, attrs in items]


def recent_list_html(research_html, count=RECENT_COUNT):
    rows = []
    for a in recent_items(research_html)[:count]:
        # Attribute values are already HTML-escaped in source.html, so they are used as they are.
        rows.append(
            f'<a href="{a["href"]}" target="_blank" rel="noopener noreferrer" class="research-item">\n'
            f'<div class="research-item-content">\n'
            f'<span class="research-sector-tag">{a["tag"]}</span>\n'
            f'<div class="research-item-title">{a["title"]}<span>{a["meta"]}</span></div>\n'
            f'</div>\n{ARROW}\n</a>'
        )
    return '\n'.join(rows)


def fill_recent(home_html, research_html):
    if RECENT_START not in home_html or RECENT_END not in home_html:
        return home_html
    rows = recent_list_html(research_html)
    if not rows:
        print('No dated reports found; the home page list was left as it is.')
        return home_html
    before = home_html[:home_html.index(RECENT_START) + len(RECENT_START)]
    after = home_html[home_html.index(RECENT_END):]
    return f'{before}\n{rows}\n{after}'


def main():
    with open('source.html', 'r', encoding='utf-8') as f:
        source = f.read()

    # Internal links use clean URLs
    source = source.replace('href="/research.html"', 'href="/research"')
    source = source.replace('href="/about.html"', 'href="/about"')
    source = source.replace('href="/contact.html"', 'href="/contact"')

    head_block = source[:source.index('<!-- @@PAGE:home@@ -->')]
    tail_block = source[source.rindex('<!-- @@END:contact@@ -->') + len('<!-- @@END:contact@@ -->'):]

    research_html = extract_page_content(source, 'research')

    for page_id, (filepath, title) in PAGE_CONFIG.items():
        page_content = extract_page_content(source, page_id)
        if page_id == 'home':
            page_content = fill_recent(page_content, research_html)

        head = re.sub(r'<title>.*?</title>', f'<title>{html.escape(title)}</title>', head_block)
        page_html = f"""{head}
{page_content}
{tail_block}"""

        folder = os.path.dirname(filepath)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(page_html)
        print(f"Built: {filepath} ({len(page_html):,} chars)")

    print('\nRecent coverage on the home page:')
    for a in recent_items(research_html)[:RECENT_COUNT]:
        print(f"  {a['date']}  {html.unescape(a['title'])}")
    print('\nBuild complete. Clean URLs ready.')


if __name__ == '__main__':
    main()
