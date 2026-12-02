#!/usr/bin/env python3
"""Build the recrawl URL lists for Yandex Webmaster ("Индексирование → Переобход страниц").

Sources (all in the repository, no credentials needed):
  pages_seo.csv                      every page the SEO package touched (url, page_type, action, robots)
  deploy/htaccess/barbax_seo.conf    the 301 rules the package added

Output (recrawl/):
  all_changed_urls.txt   every indexable URL whose content was changed or created (one per line)
  01_priority.txt        home, categories, series, articles, info pages - send first
  02_colours.txt         colour pages of frames
  03_products.txt        product cards
  04_noindex.txt         pages that got noindex (so the robot drops them from search)
  05_redirects.txt       old addresses that now answer 301 (so the robot sees the redirect)
  batch_NN.txt           all_changed_urls.txt split into batches (--batch, default 100)

Usage:
  python3 -I experiments/recrawl/build_lists.py [--batch 100] [--check]
  --check   request every URL on the live site (4 parallel connections, HEAD-like GET without
            following redirects) and write recrawl/check_YYYY-MM-DD.csv with the status codes.
"""
import argparse
import concurrent.futures
import csv
import datetime
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'recrawl')
SITE = 'https://barbax.ru'

# Order inside the priority list: what brings the most demand first.
PRIORITY_TYPES = ['home', 'category', 'series', 'article', 'info', 'service']


def read_pages():
    with open(os.path.join(ROOT, 'pages_seo.csv'), encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def read_redirects():
    """Old paths from the RewriteRule lines of the package (mirror rules have no fixed path)."""
    rules = []
    with open(os.path.join(ROOT, 'deploy', 'htaccess', 'barbax_seo.conf'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'RewriteRule \^(.+?)/\?\$ (\S+) \[R=301', line.strip())
            if m:
                path = m.group(1).replace('\\', '')
                rules.append((SITE + '/' + path, m.group(2)))
    return rules


def split_lists(pages):
    changed = [p for p in pages if p['robots'] == 'index, follow' and not p['action'].startswith('оставить')]
    priority = sorted((p for p in changed if p['page_type'] in PRIORITY_TYPES),
                      key=lambda p: PRIORITY_TYPES.index(p['page_type']))
    colours = [p for p in changed if p['page_type'] == 'colour']
    products = [p for p in changed if p['page_type'] == 'product']
    rest = [p for p in changed if p not in priority and p not in colours and p not in products]
    if rest:
        raise SystemExit('unclassified pages: %s' % [p['url'] for p in rest])
    noindex = [p for p in pages if p['robots'] == 'noindex, follow' and not p['action'].startswith('оставить')]
    return {
        'all': [p['url'] for p in priority + colours + products],
        'priority': [p['url'] for p in priority],
        'colours': [p['url'] for p in colours],
        'products': [p['url'] for p in products],
        'noindex': [p['url'] for p in noindex],
    }


def write(name, urls):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(urls) + '\n')


def status(url):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={'User-Agent': 'barbax-recrawl-check/1.0'})
    try:
        with opener.open(req, timeout=30) as r:
            return r.status, ''
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('Location', '')
    except Exception as e:  # network error: report, do not hide
        return 0, type(e).__name__


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--batch', type=int, default=100)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if re.match(r'(day|batch)_\d+\.txt$', old):
            os.remove(os.path.join(OUT, old))

    lists = split_lists(read_pages())
    redirects = read_redirects()
    assert len(lists['all']) == len(set(lists['all'])), 'duplicate URLs'
    write('all_changed_urls.txt', lists['all'])
    write('01_priority.txt', lists['priority'])
    write('02_colours.txt', lists['colours'])
    write('03_products.txt', lists['products'])
    write('04_noindex.txt', lists['noindex'])
    write('05_redirects.txt', [old for old, _ in redirects])
    batches = [lists['all'][i:i + args.batch] for i in range(0, len(lists['all']), args.batch)]
    for n, chunk in enumerate(batches, 1):
        write('batch_%02d.txt' % n, chunk)
    print('all %d = priority %d + colours %d + products %d; noindex %d; redirects %d; %d batches of <= %d'
          % (len(lists['all']), len(lists['priority']), len(lists['colours']), len(lists['products']),
             len(lists['noindex']), len(redirects), len(batches), args.batch))

    if args.check:
        expected = {u: '200' for u in lists['all'] + lists['noindex']}
        expected.update({old: '301 ' + new for old, new in redirects})
        rows, bad = [], 0
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            for url, (code, loc) in zip(expected, ex.map(status, expected)):
                got = str(code) if code != 301 else '301 ' + loc
                ok = got == expected[url]
                bad += not ok
                rows.append((url, expected[url], got, 'ok' if ok else 'MISMATCH'))
        name = 'check_%s.csv' % datetime.date.today().isoformat()
        with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            w.writerow(['url', 'expected', 'got', 'result'])
            w.writerows(rows)
        print('checked %d URLs, %d mismatches -> recrawl/%s' % (len(rows), bad, name))
        return 1 if bad else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
