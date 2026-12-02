#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Removes audit-time wording from the published texts (applied to the generated files; the generators
gen_texts.py / build_doc.py / content_other.py were changed the same way, so a rebuild gives the same result).

  * products:   "Цена на момент аудита — 308 ₽, есть в наличии. " is dropped from the description: the product page
                already shows the live price and stock (the theme + Product/Offer JSON-LD), a frozen price goes stale;
  * categories: "На момент аудита (01.12.2026) в серии" -> "В серии", "На момент аудита в разделе N поз.:" ->
                "В разделе N поз.:", "На 01.12.2026 здесь N товаров" -> "В разделе N товаров";
  * the internal note "Важно: на момент аудита в этой категории не было товаров ... (см. технический раздел)." was
    published as customer-facing text of one category; it is removed.

Updates deploy/sql/02_categories.sql, 03_products.sql, SEO_PAGES_DESCRIPTIONS.md and text_len in pages_seo.csv.
Idempotent. Usage: python3 -I experiments/seo_audit/fix_dated_text.py [REPO]
"""
import csv
import io
import os
import re
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRICE = r'Цена на момент аудита — [\d   ]+ ₽(?:, [^.<&\n]+)?\. '
RULES = [
    (re.compile(PRICE), ''),
    (re.compile(r'На момент аудита \(\d{2}\.\d{2}\.\d{4}\) в серии'), 'В серии'),
    (re.compile(r'На момент аудита в разделе (\d+) поз\.:'), r'В разделе \1 поз.:'),
    (re.compile(r'На \d{2}\.\d{2}\.\d{4} здесь (\d+)'), r'В разделе \1'),
    # the internal note: as an escaped HTML paragraph in SQL and as a plain paragraph in Markdown
    (re.compile(r'&lt;p&gt;Важно: на момент аудита в этой категории не было товаров\..*?&lt;/p&gt;(?:\\n)?'), ''),
    (re.compile(r'<p>Важно: на момент аудита в этой категории не было товаров\..*?</p>\n?'), ''),
    (re.compile(r'\n?Важно: на момент аудита в этой категории не было товаров\.[^\n]*\n?'), '\n'),
]


def fix(text):
    for rx, rep in RULES:
        text = rx.sub(rep, text)
    return text


def plain_len_delta(old, new):
    """Change of the plain-text length (like pages_seo.plain_len) between two SQL blocks of one page."""
    def plen(block):
        m = re.search(r"d\.description = '((?:[^'\\]|\\.|'')*)'", block)
        if not m:
            return None
        h = m.group(1).replace('\\n', '\n').replace("\\'", "'").replace("''", "'")
        h = h.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&amp;', '&')
        return len(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)).strip())
    a, b = plen(old), plen(new)
    return None if a is None or b is None else b - a


def fix_sql(path):
    text = open(path, encoding='utf-8').read()
    parts = re.split(r'(?m)^(?=-- https?://)', text)
    deltas, out = {}, []
    for p in parts:
        q = fix(p)
        if q != p:
            url = p.split('\n', 1)[0][3:].strip()
            d = plain_len_delta(p, q)
            if d:
                deltas[url] = deltas.get(url, 0) + d
        out.append(q)
    new = ''.join(out)
    if new != text:
        open(path, 'w', encoding='utf-8').write(new)
    return deltas


def main():
    deltas = {}
    for name in ('02_categories.sql', '03_products.sql'):
        d = fix_sql(os.path.join(REPO, 'deploy', 'sql', name))
        print('%s: %d page(s) changed' % (name, len(d)))
        deltas.update(d)
    md = os.path.join(REPO, 'SEO_PAGES_DESCRIPTIONS.md')
    t = open(md, encoding='utf-8').read()
    n = fix(t)
    if n != t:
        open(md, 'w', encoding='utf-8').write(n)
    print('SEO_PAGES_DESCRIPTIONS.md: %d -> %d bytes' % (len(t.encode()), len(n.encode())))
    csv_path = os.path.join(REPO, 'pages_seo.csv')
    raw = open(csv_path, encoding='utf-8', newline='').read()
    rows = list(csv.DictReader(io.StringIO(raw)))
    fields = list(rows[0].keys())
    changed = 0
    for r in rows:
        if r['url'] in deltas and r['text_len']:
            r['text_len'] = str(int(r['text_len']) + deltas[r['url']])
            changed += 1
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator='\r\n' if '\r\n' in raw[:5000] else '\n')
    w.writeheader()
    w.writerows(rows)
    if buf.getvalue() != raw:
        open(csv_path, 'w', encoding='utf-8', newline='').write(buf.getvalue())
    print('pages_seo.csv: text_len updated for %d row(s)' % changed)


if __name__ == '__main__':
    main()
