# -*- coding: utf-8 -*-
"""Row-level change log for SEO_CHANGELOG.md: page/table/field -> before -> after -> why.

Usage:
    python3 -I experiments/seo_audit/changelog.py [repo_root]

"Before" is taken from data/pages_audit.csv (the crawl of the live site), "after" from pages_seo.csv
(what deploy/sql/02-06 and the barbax_seo events write). Writes data/seo_changelog_pages.csv
(semicolon-separated, UTF-8 with BOM for Excel) and prints counts per table and field.
"""
import collections
import csv
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

WHY = {
    'title': 'Title 60–70 символов, уникальный, ключ в начале, бренд в конце (Яндекс: «Как правильно написать title»)',
    'description': 'Description 150–160 символов, уникальный, с ценой/наличием/доставкой по России (Яндекс: «Как правильно составить description»)',
    'h1': 'Один уникальный H1 с основным ключом страницы (keywords_core.csv)',
    'text': 'Уникальный текст без переспама (Яндекс: «Использование SEO-текстов», «Малополезный контент»)',
    'canonical': 'Канонический адрес на себя, параметры и пагинация не создают дублей (Яндекс: «Канонический адрес страницы»)',
    'robots': 'Служебные страницы не в индексе, ссылки с них учитываются (Яндекс: «Метатеги»)',
    'redirect': 'Дубль главной по брендовому запросу → 301 (Яндекс: «Обработка редиректов», «Дублирование страниц»)',
    'new': 'Новая статья под информационный кластер из keywords_core.csv (план блога)',
}


def read(path, delimiter):
    with open(path, encoding='utf-8-sig') as f:
        return {r['url'].rstrip('/'): r for r in csv.DictReader(f, delimiter=delimiter)}


def norm(v):
    return ' '.join((v or '').split())


def main():
    before = read(os.path.join(ROOT, 'data', 'pages_audit.csv'), ';')
    after = read(os.path.join(ROOT, 'pages_seo.csv'), ',')
    out, stats = [], collections.Counter()
    for url, a in after.items():
        b = before.get(url, {})
        url = a['url']
        table = a['db_entity']
        if a['action'].startswith('оставить'):
            stats[(table, 'unchanged')] += 1  # OCFilter pages: the package does not touch them (they stay noindex)
            continue
        if a['action'].startswith('301'):
            out.append([url, table, 'redirect', '200', a['action'], WHY['redirect']])
            stats[(table, 'redirect')] += 1
            continue
        if a['action'] == 'новая статья':
            out.append([url, table, 'new', '404 (страницы нет)', f"{a['title']} / текст {a['text_len']} симв., FAQ {a['faq_count']}", WHY['new']])
            stats[(table, 'new')] += 1
            continue
        pairs = [('title', b.get('current_title'), a['title']),
                 ('description', b.get('current_description'), a['description']),
                 ('h1', b.get('current_h1'), a['h1']),
                 ('canonical', b.get('canonical'), a['canonical']),
                 ('robots', b.get('robots'), a['robots'])]
        if int(a['text_len'] or 0):
            pairs.append(('text', f"{b.get('text_len') or 0} симв.", f"{a['text_len']} симв., FAQ {a['faq_count']}"))
        for field, old, new in pairs:
            old, new = norm(old), norm(new)
            if not new or old == new or (field == 'canonical' and old.rstrip('/') == new.rstrip('/')):
                continue
            if field == 'robots' and old in ('', 'index, follow') and new == 'index, follow':
                continue  # no meta robots means index, follow
            why = WHY[field] if table != 'event' else 'Служебный список из одного производителя: в индексе не нужен, ссылки на товары учитываются'
            out.append([url, table, field, old or '—', new, why])
            stats[(table, field)] += 1
    path = os.path.join(ROOT, 'data', 'seo_changelog_pages.csv')
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['url', 'таблица/механизм', 'поле', 'было', 'стало', 'зачем'])
        w.writerows(out)
    for (table, field), n in sorted(stats.items()):
        print(f'{table}\t{field}\t{n}')
    print('rows', len(out), '->', path)


if __name__ == '__main__':
    main()
