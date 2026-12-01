#!/usr/bin/env python3
"""Extract the current SEO state of every crawled page.

Usage: python3 -I extract.py <workdir> <out.jsonl>
Reads <workdir>/crawl_index.jsonl + <workdir>/pages/*.html.gz
"""
import gzip, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minidom import parse

def clean(s):
    return ' '.join((s or '').split())

def page_type(url, root, html):
    if root.find('div', id='product') and root.find('input', pred=lambda n: n.attrs.get('name') == 'product_id'):
        return 'product'
    if url.rstrip('/') == 'https://barbax.ru':
        return 'home'
    if 'route=blog' in url or root.find(cls='article-page') or root.find(cls='blog-article'):
        return 'blog'
    if root.find(cls='category-info') or root.find('a', cls='product-thumb__name') and root.find(cls='product-filter'):
        return 'category'
    if root.find('a', cls='product-thumb__name') and len(root.find('ul', cls='breadcrumb').find_all('li') if root.find('ul', cls='breadcrumb') else []) >= 2 and not re.search(r'"@type"\s*:\s*"Article"', html):
        return 'category'
    if re.search(r'"@type"\s*:\s*"Article"', html):
        return 'information'
    return 'other'

def extract(rec, html):
    root = parse(html)
    head = root.find('head') or root
    d = {'url': rec['url'], 'status': rec.get('status'), 'final_url': rec.get('final_url'),
         'elapsed': rec.get('elapsed'), 'size': rec.get('size')}
    t = root.find('title'); d['title'] = clean(t.text()) if t else ''
    metas = {}
    for m in root.find_all('meta'):
        k = (m.attrs.get('name') or m.attrs.get('property') or '').lower()
        if k: metas.setdefault(k, clean(m.attrs.get('content')))
    d['description'] = metas.get('description', '')
    d['keywords'] = metas.get('keywords', '')
    d['robots'] = metas.get('robots', '')
    d['og_title'] = metas.get('og:title', ''); d['og_image'] = metas.get('og:image', '')
    canon = root.find('link', pred=lambda n: n.attrs.get('rel') == 'canonical')
    d['canonical'] = canon.attrs.get('href') if canon else ''
    for lvl in ('h1', 'h2', 'h3'):
        d[lvl] = [clean(n.text()) for n in root.find_all(lvl) if clean(n.text())]
    bc = root.find('ul', cls='breadcrumb')
    d['breadcrumbs'] = [clean(li.text()) or 'Главная' for li in bc.find_all('li')] if bc else []
    lds = []
    for s in root.find_all('script', pred=lambda n: n.attrs.get('type') == 'application/ld+json'):
        raw = s.raw_text()
        types = re.findall(r'"@type"\s*:\s*"([^"]+)"', raw)
        lds.append(types[0] if types else '?')
    d['jsonld'] = lds
    d['microdata'] = sorted({n.attrs.get('itemtype', '').split('/')[-1] for n in root.find_all(pred=lambda n: 'itemtype' in n.attrs)})
    main = root.find('main') or root
    imgs = main.find_all('img')
    d['img_total'] = len(imgs)
    d['img_no_alt'] = sum(1 for i in imgs if not clean(i.attrs.get('alt')))
    d['type'] = page_type(rec['url'], root, html)
    content = root.find(id='content') or main
    d['content_text_len'] = len(content.text())
    links = [a.attrs.get('href', '') for a in content.find_all('a')]
    d['content_internal_links'] = len([l for l in links if 'barbax.ru' in l or (l and not l.startswith(('http', '#', 'javascript', 'tel', 'mailto')))])
    if d['type'] == 'product':
        desc = root.find(id='tab-description')
        d['desc_text'] = desc.text() if desc else ''
        d['desc_len'] = len(d['desc_text'])
        d['desc_h'] = [clean(n.text()) for n in (desc.find_all(pred=lambda n: n.tag in ('h2', 'h3', 'h4')) if desc else [])]
        spec = root.find(id='tab-specification')
        attrs = {}
        if spec:
            for it in spec.find_all(cls='product-data__item'):
                tds = [clean(td.text()) for td in it.find_all('div', cls='product-data__item-div')]
                if len(tds) >= 2 and tds[0]: attrs[tds[0]] = tds[1]
            for tr in spec.find_all('tr'):
                tds = [clean(td.text()) for td in tr.find_all('td')]
                if len(tds) >= 2 and tds[0]: attrs[tds[0]] = tds[1]
        d['attributes'] = attrs
        pr = root.find(cls='product-page__price')
        d['price'] = pr.attrs.get('data-price') if pr else ''
        d['special'] = pr.attrs.get('data-special') if pr else ''
        q = root.find(cls='qty-indicator__text'); d['stock'] = clean(q.text()) if q else ''
        man = root.find(cls='manufacturer'); d['manufacturer'] = clean(man.text()).replace('Производитель:', '').strip() if man else ''
        pd = {}
        for it in root.find_all(cls='product-data__item'):
            txt = clean(it.text())
            if ':' in txt:
                k, v = txt.split(':', 1); pd[k.strip()] = v.strip()
        d['product_data'] = pd
        m = re.search(r'"sku":\s*"([^"]*)"', html); d['sku'] = m.group(1) if m else ''
        m = re.search(r'"model":\s*"([^"]*)"', html); d['model'] = m.group(1) if m else ''
        m = re.search(r'"reviewCount":\s*"(\d+)"', html); d['reviews'] = int(m.group(1)) if m else 0
        main_imgs = root.find(cls='product-page__image-main-carousel')
        d['photos'] = len(main_imgs.find_all('img')) if main_imgs else 0
        d['photo_alts'] = sorted({clean(i.attrs.get('alt')) for i in (main_imgs.find_all('img') if main_imgs else [])})
        m = re.search(r'name="product_id" value="(\d+)"', html); d['product_id'] = m.group(1) if m else ''
        d['has_faq_tab'] = 'Вопрос-ответ' in html
        d['has_manual_tab'] = 'Руководства по эксплуатации' in html
    else:
        cd = root.find(cls='category-info__description') or root.find(cls='category-info')
        d['desc_text'] = cd.text() if cd else ''
        d['desc_len'] = len(d['desc_text'])
        d['desc_h'] = [clean(n.text()) for n in (cd.find_all(pred=lambda n: n.tag in ('h2', 'h3', 'h4')) if cd else [])]
        names = root.find_all('a', cls='product-thumb__name')
        d['listed_products'] = [(clean(a.text()), a.attrs.get('href')) for a in names]
        pag = root.find('ul', cls='pagination')
        d['pagination'] = [a.attrs.get('href') for a in pag.find_all('a')] if pag else []
        m = re.search(r'Показано с \d+ по \d+ из (\d+)', html); d['total_products'] = int(m.group(1)) if m else len(names)
        sub = root.find(cls='category-list') or root.find(cls='subcategory')
        d['subcats'] = [(clean(a.text()), a.attrs.get('href')) for a in sub.find_all('a')] if sub else []
        if d['type'] in ('other', 'information'):
            d['page_text'] = content.text()[:6000]
    return d

def main():
    work, outp = sys.argv[1], sys.argv[2]
    out = open(outp, 'w', encoding='utf-8')
    n = 0
    for line in open(os.path.join(work, 'crawl_index.jsonl'), encoding='utf-8'):
        rec = json.loads(line)
        path = os.path.join(work, 'pages', rec['file'])
        html = gzip.open(path).read().decode('utf-8', 'replace') if os.path.exists(path) else ''
        if rec.get('status') != 200 or 'html' not in (rec.get('ctype') or ''):
            d = {'url': rec['url'], 'status': rec.get('status'), 'type': 'error', 'error': rec.get('error')}
        else:
            d = extract(rec, html)
        out.write(json.dumps(d, ensure_ascii=False) + '\n'); n += 1
    print('pages', n)

if __name__ == '__main__':
    main()
