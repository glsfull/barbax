#!/usr/bin/env python3
"""Prints the crawl statistics used in SEO_AUDIT.md (issue #3) from the crawl cache.
Usage: python3 -I audit_stats.py /tmp/barbax_src/audit.jsonl
"""
import collections
import json
import sys

rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()]


def lst(v):
    return v if isinstance(v, list) else []


st = collections.Counter(r['status'] for r in rows)
print('urls', len(rows), 'status', dict(st))
redir = [r for r in rows if r['status'] == 200 and r['final_url'].rstrip('/') != r['url'].rstrip('/')]
print('followed 301 (old addresses that already redirect):', len(redir))
ok = [r for r in rows if r['status'] == 200 and r not in redir]
kinds = collections.Counter(r.get('type') for r in ok)
print('types', dict(kinds))
for k in sorted(kinds, key=lambda x: -kinds[x]):
    rs = [r for r in ok if r.get('type') == k]
    tl = [len(r['title']) for r in rs]
    dl = [len(r['description']) for r in rs]
    h1 = [len(lst(r['h1'])) for r in rs]
    print('%-12s n=%4d canon=%4d noindex=%3d title>70=%4d title<30=%4d desc0=%4d desc>160=%4d h1!=1=%3d '
          'kw=%4d txt0=%4d img=%5d noalt=%3d ld=%s' % (
              k, len(rs), sum(1 for r in rs if r['canonical']), sum(1 for r in rs if 'noindex' in (r['robots'] or '')),
              sum(1 for x in tl if x > 70), sum(1 for x in tl if x < 30), sum(1 for x in dl if x == 0),
              sum(1 for x in dl if x > 160), sum(1 for x in h1 if x != 1), sum(1 for r in rs if r['keywords']),
              sum(1 for r in rs if int(r.get('desc_len') or 0) == 0),
              sum(int(r['img_total'] or 0) for r in rs), sum(int(r['img_no_alt'] or 0) for r in rs),
              dict(collections.Counter(t for r in rs for t in lst(r['jsonld'])))))
t = collections.Counter(r['title'] for r in ok)
d = collections.Counter(r['description'] for r in ok if r['description'])
h = collections.Counter(tuple(lst(r['h1'])) for r in ok)
print('dup titles', sum(v for v in t.values() if v > 1), 'dup desc', sum(v for v in d.values() if v > 1),
      'dup h1', sum(v for v in h.values() if v > 1))
print('multi h1', [(r['url'][17:], len(lst(r['h1']))) for r in ok if len(lst(r['h1'])) > 1][:12])
print('no h1', [r['url'][17:] for r in ok if not lst(r['h1'])])
el = sorted(float(r['elapsed']) for r in ok)
print('elapsed median %.2f p90 %.2f max %.2f' % (el[len(el) // 2], el[int(len(el) * .9)], el[-1]))
print('bad', [(r['url'][17:], r['status']) for r in rows if r['status'] != 200])
print('empty cats', [(r['url'][17:], r['total_products']) for r in ok if r.get('type') == 'category' and str(r.get('total_products')) in ('0', '')])
