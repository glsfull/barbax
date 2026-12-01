#!/usr/bin/env python3
"""Polite crawler for barbax.ru: fetches every sitemap URL plus internal links
discovered on the pages, stores gzipped HTML outside the repo.

Usage: python3 -I crawl.py <workdir> [delay_seconds]
<workdir> must contain all_urls.txt (one URL per line).
Output: <workdir>/pages/<sha1>.html.gz and <workdir>/crawl_index.jsonl
"""
import gzip, hashlib, json, os, re, sys, time, urllib.request, urllib.error
from html.parser import HTMLParser
from urllib.parse import urljoin, urldefrag, urlparse

WORK = sys.argv[1]
DELAY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
UA = 'Mozilla/5.0 (compatible; SEO-audit-bot/1.0)'
HOST = 'barbax.ru'
SKIP = re.compile(r'(\.(jpg|jpeg|png|gif|webp|svg|pdf|zip|css|js|ico|woff2?|ttf|xml|txt|doc|docx|xls|xlsx)$)|'
                  r'route=(account|checkout|common|product/compare|product/search|affiliate|information/contact/)|'
                  r'[?&](sort|order|limit|filter|tag|search|tracking|page)=|/image/|/catalog/view/|/index\.php\?route=extension/', re.I)

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links = []; self.base = None
    def handle_starttag(self, tag, attrs):
        if tag == 'base' and self.base is None:  # honour <base href> like a browser does
            self.base = dict(attrs).get('href')
        if tag == 'a':
            for k, v in attrs:
                if k == 'href' and v: self.links.append(v)

def norm(base, href):
    href = href.strip().replace('&amp;', '&')
    if href.startswith(('mailto:', 'tel:', 'javascript:', '#', 'viber:', 'whatsapp:', 'tg:')):
        return None
    u = urldefrag(urljoin(base, href))[0]
    p = urlparse(u)
    if p.netloc not in (HOST, 'www.' + HOST) or SKIP.search(u):
        return None
    return u

def main():
    os.makedirs(os.path.join(WORK, 'pages'), exist_ok=True)
    idx_path = os.path.join(WORK, 'crawl_index.jsonl')
    done = set()
    if os.path.exists(idx_path):
        for line in open(idx_path, encoding='utf-8'):
            done.add(json.loads(line)['url'])
    queue = [l.strip().replace('&amp;', '&') for l in open(os.path.join(WORK, 'all_urls.txt'), encoding='utf-8') if l.strip()]
    for extra in ('https://barbax.ru/', 'https://barbax.ru/contacts', 'https://barbax.ru/specials',
                  'https://barbax.ru/manufacturers-ru', 'https://barbax.ru/index.php?route=blog/latest'):
        queue.append(extra)
    seen = set(queue) | done
    out = open(idx_path, 'a', encoding='utf-8')
    i = 0
    while queue:
        url = queue.pop(0)
        if url in done:
            continue
        i += 1
        rec = {'url': url}
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ru'})
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                rec.update(status=r.status, final_url=r.geturl(), ctype=r.headers.get('Content-Type'),
                           x_robots=r.headers.get('X-Robots-Tag'), last_modified=r.headers.get('Last-Modified'),
                           encoding=r.headers.get('Content-Encoding'), elapsed=round(time.time() - t0, 3), size=len(body))
        except urllib.error.HTTPError as e:
            body = e.read() if hasattr(e, 'read') else b''
            rec.update(status=e.code, final_url=url, size=len(body), error=str(e))
        except Exception as e:  # network errors
            body = b''
            rec.update(status=0, error=repr(e))
        h = hashlib.sha1(url.encode()).hexdigest()
        rec['file'] = h + '.html.gz'
        with gzip.open(os.path.join(WORK, 'pages', rec['file']), 'wb') as f:
            f.write(body)
        if body and 'html' in (rec.get('ctype') or ''):
            p = Links()
            try:
                p.feed(body.decode('utf-8', 'replace'))
            except Exception:
                pass
            for href in p.links:
                u = norm(p.base or rec.get('final_url') or url, href)
                if u and u not in seen:
                    seen.add(u); queue.append(u)
        out.write(json.dumps(rec, ensure_ascii=False) + '\n'); out.flush()
        done.add(url)
        if i % 50 == 0:
            print(f'{i} fetched, queue {len(queue)}', flush=True)
        time.sleep(DELAY)
    print('done', i)

if __name__ == '__main__':
    main()
