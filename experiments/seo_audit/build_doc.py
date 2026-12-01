# -*- coding: utf-8 -*-
"""Build SEO_PAGES_DESCRIPTIONS.md (+ CSV exports) for barbax.ru from the crawl and the content modules.

Usage:
    python3 -I build_doc.py /tmp/barbax_src/audit.jsonl /path/to/repo_root

Inputs (all produced by crawl.py / extract.py, kept outside the repository):
    audit.jsonl            one JSON record per crawled URL
    sitemap/robots copies  sm_*.xml, robots.txt in the same directory as audit.jsonl
Outputs:
    <repo>/SEO_PAGES_DESCRIPTIONS.md
    <repo>/data/semantic_core.csv, meta_import.csv, pages_audit.csv
    <audit dir>/pages.json  (new texts per page, consumed by test_quality.py)
"""
import collections
import csv
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import content_frames as CF  # noqa: E402
import content_main as CM  # noqa: E402
import content_other as CO  # noqa: E402
import content_tech as CT  # noqa: E402
import gen_texts as GT  # noqa: E402
import semantics as SEM  # noqa: E402

B = 'https://barbax.ru'
DEBUG = os.environ.get('BUILD_DEBUG') == '1'
TIER_RANGE = {'ВЧ': 'ВЧ (> 5 000)', 'СЧ': 'СЧ (500–5 000)', 'НЧ': 'НЧ (50–500)', 'мНЧ': 'мНЧ (< 50)'}
AUDIT_DATE = '01.12.2026'


def log(*a):
    if DEBUG:
        print(*a, file=sys.stderr)


def path_of(u):
    p = urlparse(u).path
    return p or '/'


def fill(s, **kw):
    for k, v in kw.items():
        s = s.replace('{' + k + '}', str(v))
    return s


def trim(s, n):
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) <= n:
        return s
    cut = s[:n + 1].rsplit(' ', 1)[0].rstrip(',;:—- ')
    return cut


def esc(s):
    return (s or '').replace('|', '\\|').replace('\n', ' ')


def plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def to_float(x):
    try:
        return float(str(x).replace(' ', '').replace(',', '.'))
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ load crawl
AUDIT, ROOT = sys.argv[1], sys.argv[2]
SRC = os.path.dirname(os.path.abspath(AUDIT))
recs = [json.loads(line) for line in open(AUDIT, encoding='utf-8')]
by_url = {r['url']: r for r in recs}

live = {}
artifacts = []
for r in recs:
    if r.get('status') != 200 or r.get('final_url') != r['url']:
        continue
    u = urlparse(r['url'])
    if 'index.php' in u.path or u.query:
        artifacts.append(r)
        continue
    live[path_of(r['url'])] = r
log('live', len(live), 'artifacts', len(artifacts))

errors_404 = [r for r in recs if r.get('status') == 404 and 'index.php' not in r['url']
              and not re.search(r'/(about_us|delivery)$', r['url'])]
# crawler artifacts: relative links resolved without <base href> (fixed later in crawl.py) — they contain a category
# path glued to a product slug; keep only addresses that are linked as absolute paths on the site
REAL_404 = ['/rozetki_i_vyklyuchateli/vyklyuchateli_werkel', '/Viklucatel-werkel', '/vyklyuchatel-werkel',
            '/vyklyuchatel-werkel/sensornyy-vyklyuchatel-werkel',
            '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-wi-fi-modulem',
            '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniemplususb',
            '/rozetki-werkel-kupit/tip-mehanizma/dvojnaja-rozetka-s-zazemleniem',
            '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniem-i-usb',
            '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniem-vlagozaschitnaja',
            '/ramki/snabb', '/ramki/antik', '/2023-03-31_21-07-57']
R_V = '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel'
R_R = '/rozetki_i_vyklyuchateli/rozetki_werkel'
REDIRECT_TARGET = {
    '/rozetki_i_vyklyuchateli/vyklyuchateli_werkel': R_V,
    '/Viklucatel-werkel': R_V,
    '/vyklyuchatel-werkel': R_V,
    '/vyklyuchatel-werkel/sensornyy-vyklyuchatel-werkel': R_V + '/sensornyj_vyklyuchatel_werkel',
    '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-wi-fi-modulem': R_R + '/tip-izdelija/wi-fi-rozetka',
    '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniemplususb': R_R + '/tip-izdelija/rozetka-usb-tip-apluss/rozetka-s-zazemleniem-shtorkami-i-usb',
    '/rozetki-werkel-kupit/tip-mehanizma/dvojnaja-rozetka-s-zazemleniem': R_R + '/tip-izdelija/rozetka-dvojnaja-s-zazemleniem',
    '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniem-i-usb': R_R + '/tip-izdelija/rozetka-usb-tip-apluss/rozetka-s-zazemleniem-shtorkami-i-usb',
    '/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniem-vlagozaschitnaja': R_R,
    '/ramki/snabb': '/ramki_werkel/ramki_snabb',
    '/ramki/antik': '/ramki_werkel/ramki_antik',
    '/2023-03-31_21-07-57': '/',
}
crawled_404 = {path_of(r['url']) for r in errors_404}
missing_404 = [p for p in REAL_404 if p not in crawled_404]
assert not missing_404, missing_404
for p, t in REDIRECT_TARGET.items():
    assert t == '/' or t in live, (p, t)

# sitemaps and robots
sm_stats = []
for fn in sorted(os.listdir(SRC)):
    if fn.startswith('sm_') and fn.endswith('.xml'):
        x = open(os.path.join(SRC, fn), encoding='utf-8', errors='replace').read()
        locs = re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', x)
        lm = sorted(re.findall(r'<lastmod>\s*([0-9-]{10})', x))
        sm_stats.append((fn, len(locs), len(set(locs)), lm[0] if lm else '', lm[-1] if lm else ''))
log(sm_stats)
SM_TOTAL = max(s[1] for s in sm_stats)
SM_UNIQUE = max(s[2] for s in sm_stats)
LMS = [s[3] for s in sm_stats if s[3]] + [s[4] for s in sm_stats if s[4]]

# ------------------------------------------------------------------ products
products = {p: r for p, r in live.items() if r.get('type') == 'product'}
cats = {p: r for p, r in live.items() if r.get('type') == 'category'}
FILTER = sorted(p for p in cats if '/tip-izdelija/' in p)
CODE_RE = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9\-\.]*)\s*/\s*')


def clean_name(name):
    name = name or ''
    m = CODE_RE.match(name)
    code = ''
    if m and re.search(r'\d', m.group(1)):
        code = m.group(1)
        name = name[m.end():]
    name = re.sub(r'\bwerkel\b', 'Werkel', name, flags=re.I)
    name = name.replace('kА', 'кА').replace(' kA', ' кА')
    name = re.sub(r'\s+', ' ', name).strip()
    with_brand = name
    if 'werkel' not in name.lower():
        i = name.find(' (')
        with_brand = name[:i] + ' Werkel' + name[i:] if i > 0 else name + ' Werkel'
    return code, name, with_brand


SERIES_NAMES = sorted(((s[1], s[0]) for s in CF.SERIES), key=lambda t: -len(t[0]))
SERIES_WHERE = {s[1]: s[5] for s in CF.SERIES}
SERIES_MAT = {s[1]: s[2] for s in CF.SERIES}


def series_of(name):
    low = name.lower()
    for s, path in SERIES_NAMES:
        if re.search(r'(?<![a-z])' + re.escape(s.lower()) + r'(?![a-z])', low):
            return s, path
    return None, None


# product -> listing categories
listing = collections.defaultdict(set)
for p, r in cats.items():
    if p.startswith('/werkel-official') or p in FILTER:
        continue
    for n, h in r.get('listed_products') or []:
        listing[path_of(h)].add(p)

NK = CO.NK
AV = CO.AV
RV = '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel'
RS = '/rozetki_i_vyklyuchateli'
GROUP_PATH = {
    'thermo': '/termoregulyatory_werkel', 'rcbo': AV + '/differencialnye_avtomaty',
    'rcd': AV + '/ustrojstva_zashchitnogo_otklyucheniya', 'breaker': AV, 'clamp': AV + '/klemmniki',
    'cable': '/kabel_retro', 'isolator': NK + '/aksessuary_dlya_nakladnogo_montazha', 'box': RS + '/montazhnye_korobki_werkel',
    'plug': RS + '/vyvod_kabelya_werkel/zaglushki_vyklyuchatelej_i_rozetok_werkel', 'cable_out': RS + '/vyvod_kabelya_werkel',
    'motion': RS + '/datchiki_dvizheniya_werkel', 'blind': RS + '/upravlenie_zhalyuzi_werkel', 'dimmer': RV + '/dimmer',
    'card': RV + '/kartochnye_vyklyuchateli_werkel', 'sensor': RV + '/sensornyj_vyklyuchatel_werkel',
    'cross': RV + '/perekrestnye_vyklyuchateli', 'pass': RV + '/prohodnye_vyklyuchateli_werkel',
    'key': RS + '/nakladki_i_klavishi_werkel', 'led': '/led_podsvetka', 'extension': '/udliniteli-werkel',
    'data': RS + '/rozetki_werkel', 'socket': RS + '/rozetki_werkel', 'switch': RV, 'frame': '/ramki_werkel', 'other': RS,
}


def parent_of(ppath, name, group, series_path):
    cands = [c for c in listing.get(ppath, ()) if c in cats]
    if cands:
        return max(cands, key=lambda c: (c.count('/'), len(c)))
    low = name.lower()
    if ('ретро' in low or 'накладн' in low) and group in ('socket', 'data'):
        return NK + '/rozetki_nakladnogo_montazha_werkel'
    if ('ретро' in low or 'накладн' in low) and group in ('switch', 'pass', 'cross'):
        return NK + '/vyklyuchateli_nakladnogo_montazha_werkel'
    if 'накладного монтажа' in low and group == 'box':
        return NK + '/aksessuary_dlya_nakladnogo_montazha'
    if group == 'switch':
        if 'трехклавиш' in low or 'трёхклавиш' in low:
            return RV + '/tryohklavishnyj_vyklyuchatel_werkel'
        if 'двухклавиш' in low:
            return RV + '/dvuhklavishnye_vyklyuchateli_werkel'
        if 'одноклавиш' in low:
            return RV + '/odnoklavishnye_vyklyuchateli_werkel'
    if group == 'frame' and series_path:
        return series_path
    return GROUP_PATH.get(group, RS)


# ------------------------------------------------------------------ content registry
PAGES = collections.OrderedDict()  # path -> dict(kind, title, desc, h1, text, faq, links, quick, ...)


def add(path, kind, d):
    d = dict(d)
    d['kind'] = kind
    PAGES[path] = d


add('/', 'home', CM.P['/'])
for p, d in CM.P.items():
    if p != '/':
        add(p, 'category', d)

# series facts
def product_rec(url_or_path):
    return products.get(path_of(url_or_path))


def facts_for(paths):
    items = {}
    for cp in paths:
        r = cats.get(cp)
        if not r:
            continue
        for n, h in r.get('listed_products') or []:
            pr = product_rec(h)
            if pr:
                items[path_of(h)] = pr
    return items


def price_of(r):
    sp = to_float(r.get('special'))
    pr = to_float(r.get('price'))
    return sp if sp else pr


def posts_phrase(posts):
    posts = sorted(posts)
    if not posts:
        return ''
    if len(posts) == 1:
        n = posts[0]
        return f'на {n} {plural(n, "пост", "поста", "постов")}'
    return f'на {posts[0]}–{posts[-1]} {plural(posts[-1], "пост", "поста", "постов")}'


SERIES_FACTS = {}
for path, d in CF.P.items():
    if 'series' not in d:
        add(path, 'category', d)
        continue
    name = d['series']
    sub = [c for c in cats if c.startswith(path + '/')]
    items = facts_for([path] + sub)
    colours = collections.Counter((r.get('attributes') or {}).get('Цвет изделия', '').replace(';', '/') for r in items.values())
    colours.pop('', None)
    posts = set()
    for r in items.values():
        try:
            posts.add(int((r.get('attributes') or {}).get('Количество постов')))
        except (TypeError, ValueError):
            pass
    mats = collections.Counter((r.get('attributes') or {}).get('Материал изделия', '').replace(';', ', ') for r in items.values())
    mats.pop('', None)
    prices = [price_of(r) for r in items.values() if price_of(r)]
    n = len(items)
    total = int(cats[path].get('total_products') or n) if path in cats else n
    cl = ', '.join(sorted(colours))
    fact = (f'На момент аудита ({AUDIT_DATE}) в серии {name} {total} {plural(total, "позиция", "позиции", "позиций")}: '
            f'рамки {posts_phrase(posts)} в {len(colours)} {plural(len(colours), "цвете", "цветах", "цветах")} — {cl}. ')
    if mats:
        fact += f'Материал по карточкам товаров — {", ".join(m for m, _ in mats.most_common(2))}. '
    if prices:
        fact += f'Цены — от {GT.fmt_price(min(prices))} до {GT.fmt_price(max(prices))}. '
    fact += 'Каждый цвет вынесен в отдельный подраздел, чтобы было проще собрать комплект в одном оттенке.'
    SERIES_FACTS[name] = dict(total=total, colours=len(colours), posts=posts_phrase(posts), pmin=min(prices) if prices else None)
    dd = dict(d)
    dd['text'] = d['text'].replace('{FACTS}', fact)
    pmin = f' от {GT.fmt_price(min(prices))}' if prices else ''
    cands = [f'Рамки Werkel {name} ({d["material"]}): {len(colours)} {plural(len(colours), "цвет", "цвета", "цветов")}, {posts_phrase(posts)}, цены{pmin}. Доставка по всей России.',
             f'Рамки Werkel {name}: {len(colours)} {plural(len(colours), "цвет", "цвета", "цветов")}, {posts_phrase(posts)}, цены{pmin}. Доставка по всей России.',
             f'Рамки Werkel {name}: {posts_phrase(posts)}, цены{pmin}. Доставка по всей России.']
    dd['desc'] = next(c for c in cands + [trim(cands[-1], 160)] if len(c) <= 160)
    add(path, 'series', dd)


def colour_siblings(parent, path):
    out = []
    for c in sorted(cats):
        if c.startswith(parent + '/') and c != path and c.count('/') == path.count('/'):
            h = (cats[c].get('h1') or [''])[0]
            out.append(re.sub(r'^' + re.escape(SERIES_PATHS[parent]) + r'\s+', '', h, flags=re.I).strip() or h)
    return out


def extend_colour_text(text, path, parent, series, colour, posts, items):
    """Add data-driven sections so colour subcategories reach the 1500-character category minimum."""
    others = colour_siblings(parent, path)
    sec = []
    if others:
        intro = GT.pick([
            f'Кроме оттенка «{colour}», серия {series} представлена в цветах: {", ".join(others)}.',
            f'В той же серии {series} есть и другие цвета — {", ".join(others)}.',
            f'Если «{colour}» не подходит к отделке, посмотрите другие варианты {series}: {", ".join(others)}.'], path, 'o')
        tip = GT.pick([
            'Форма и размеры рамок во всех оттенках одинаковые, поэтому в разных комнатах можно выбрать разные цвета, а дизайн останется единым.',
            'Геометрия рамки от цвета не зависит: кухню можно оформить в одном оттенке, спальню в другом, и при этом все блоки будут выглядеть как одна коллекция.',
            'Все цвета серии совпадают по размерам, так что при смене отделки рамку можно заменить, не трогая механизмы и подрозетники.'], path, 't')
        sec.append(f'## Другие цвета серии {series}\n{intro} {tip}')
    ps = sorted(posts)
    if ps:
        lo, hi = ps[0], ps[-1]
        names = {1: 'одиночный выключатель или розетка', 2: 'выключатель света и розетка у входа', 3: 'блок у кровати: выключатель, розетка и USB',
                 4: 'кухонный фартук или рабочий стол', 5: 'гостиная с ТВ-зоной: силовые, ТВ и интернет-розетки'}
        lines = [f'- {n} {plural(n, "пост", "поста", "постов")} — {names.get(n, "крупный блок механизмов")}' for n in ps]
        head = GT.pick([
            f'В разделе есть рамки {series} «{colour}» на {lo}–{hi} {plural(hi, "пост", "поста", "постов")}. Типичные сценарии:',
            f'Число постов в рамках этого цвета — от {lo} до {hi}. Чтобы не ошибиться, ориентируйтесь на назначение блока:',
            f'Подбирайте рамку {colour} по количеству механизмов в одном месте ({lo}–{hi} {plural(hi, "пост", "поста", "постов")}):'], path, 'p') if lo != hi else \
            f'Рамки {series} «{colour}» в разделе — на {lo} {plural(lo, "пост", "поста", "постов")}:'
        tail = GT.pick([
            'Количество постов должно совпадать с числом механизмов: пустое окно рамки закрывают заглушкой Werkel, а на будущее можно сразу заложить один запасной пост.',
            'Если механизмов меньше, чем постов, свободное место закрывают заглушкой — она есть в каталоге в тех же цветах, так что блок не будет выглядеть недоделанным.',
            'Считайте посты заранее, на этапе разметки подрозетников: переделать штробы после чистовой отделки сложнее, чем сразу заложить нужное количество.'], path, 'q')
        sec.append('## Сколько постов выбрать\n' + head + '\n' + '\n'.join(lines) + '\n' + tail)
    out = text.rstrip() + '\n\n' + '\n\n'.join(sec)
    if len(re.sub(r'\s+', ' ', re.sub(r'^(#+|-) ', '', out, flags=re.M)).strip()) < 1500:
        out += ('\n\n## Уход за рамкой\nПротирайте рамку мягкой сухой салфеткой, без абразивов и растворителей: '
                'так покрытие дольше сохранит цвет и фактуру.')
    return out

# colour subcategories
SERIES_PATHS = {s[0]: s[1] for s in CF.SERIES}
colour_pages = []
for path in sorted(cats):
    parent = path.rsplit('/', 1)[0]
    if parent not in SERIES_PATHS:
        continue
    series = SERIES_PATHS[parent]
    r = cats[path]
    h1 = (r.get('h1') or [''])[0]
    items = [product_rec(h) for n, h in r.get('listed_products') or [] if product_rec(h)]
    if h1.lower().startswith(series.lower() + ' '):
        colour = h1[len(series) + 1:].strip()
    else:
        cc = collections.Counter((x.get('attributes') or {}).get('Цвет изделия', '') for x in items)
        colour = cc.most_common(1)[0][0] if cc else h1
    colour = colour.replace(';', '/')
    posts = set()
    for x in items:
        try:
            posts.add(int((x.get('attributes') or {}).get('Количество постов')))
        except (TypeError, ValueError):
            pass
    prices = [price_of(x) for x in items if price_of(x)]
    total = int(r.get('total_products') or len(items))
    mat = SERIES_MAT.get(series, '')
    plist = [dict(name=clean_name(x.get('h1', [''])[0] if x.get('h1') else '')[2], price=price_of(x)) for x in items]
    facts = {}
    with_posts = []
    for x in items:
        try:
            with_posts.append((int((x.get('attributes') or {}).get('Количество постов')), price_of(x), x))
        except (TypeError, ValueError):
            pass
    with_posts = [w for w in with_posts if w[1]]
    if with_posts:
        lo = min(with_posts, key=lambda w: (w[0], w[1]))
        hi = max(with_posts, key=lambda w: (w[0], w[1]))
        facts['min_item'] = (f'{lo[0]} {plural(lo[0], "пост", "поста", "постов")}', lo[1])
        facts['max_item'] = (f'{hi[0]} {plural(hi[0], "пост", "поста", "постов")}', hi[1])
        a1 = lo[2].get('attributes') or {}
        if lo[0] == 1 and all(a1.get(f'{n}, мм') for n in ('Длина', 'Ширина', 'Высота')):
            facts['dims'] = f'{a1["Длина, мм"]} × {a1["Ширина, мм"]} × {a1["Высота, мм"]} мм (длина × ширина × высота)'
    text = GT.colour_subcat_text(series, colour, mat, plist, total, SERIES_WHERE.get(series, ''), facts)
    if len(re.sub(r'\s+', ' ', re.sub(r'^(#+|-) ', '', text, flags=re.M)).strip()) < 1500:
        text = extend_colour_text(text, path, parent, series, colour, posts, items)
    pp = posts_phrase(posts)
    tcands = [f'Рамки Werkel {series} {colour} {pp} | Barbax', f'Рамки Werkel {series} {colour} {pp}',
              f'Рамки Werkel {series} {colour} | Barbax', f'Рамки Werkel {series} {colour}']
    title = next(t for t in tcands if len(t) <= 70)
    pmin = f', от {GT.fmt_price(min(prices))}' if prices else ''
    dc = [f'Рамки Werkel {series} цвета «{colour}» ({mat}) {pp}: {total} {plural(total, "модель", "модели", "моделей")}{pmin}. Доставка по России, бесплатно от 15 000 ₽.',
          f'Рамки Werkel {series} цвета «{colour}» {pp}: {total} {plural(total, "модель", "модели", "моделей")}{pmin}. Доставка по всей России.',
          f'Рамки Werkel {series} «{colour}» {pp}{pmin}. Доставка по всей России.']
    desc = next((c for c in dc if len(c) <= 160), trim(dc[-1], 160))
    siblings = [c for c in sorted(cats) if c.startswith(parent + '/') and c != path][:3]
    faq = [(f'Какие механизмы подходят к рамкам {series} {colour}?',
            f'Любые механизмы Werkel с посадочным размером 58 × 58 мм. {GT.color_note(colour)[1]}'),
           (f'Можно ли заказать рамки {series} цвета «{colour}» с доставкой в другой город?',
            'Да, отправляем по всей России транспортной компанией; от 15 000 ₽ при 100 % предоплате доставка до терминала бесплатная.')]
    links = [(f'Все рамки {series}', parent), ('Рамки Werkel', '/ramki_werkel'), ('Розетки Werkel', R_R), ('Выключатели Werkel', RV)]
    links += [(f'{series} — другой цвет: {(cats[s].get("h1") or [s])[0]}', s) for s in siblings]
    add(path, 'colour', dict(title=title, desc=desc, h1=f'Рамки Werkel {series} {colour}', text=text, faq=faq, links=links,
                             series=series, colour=colour, items=items))
    colour_pages.append(path)

for p, d in CO.P.items():
    add(p, 'category', d)

# service / technical pages
FILTER_NAMES = {
    'rozetka-dvojnaja-s-zazemleniem': ('Двойные розетки Werkel с заземлением', 'двойная розетка werkel'),
    'rozetka-trojnaja': ('Тройные розетки Werkel', 'тройная розетка werkel'),
    'rozetka-s-zazemleniem-shtorkami-i-usb': ('Розетки Werkel с USB', 'розетка werkel с usb'),
    'wi-fi-rozetka': ('Wi-Fi розетки Werkel', 'умная розетка werkel wi-fi'),
    'rozetka-akusticheskaja': ('Акустические розетки Werkel', 'акустическая розетка werkel'),
    'rozetka-hdmi': ('Розетки HDMI Werkel', 'розетка hdmi werkel'),
    'rozetka-tv-okonechnaja': ('ТВ-розетки Werkel', 'тв розетка werkel'),
}
for p in FILTER:
    nm, key = FILTER_NAMES[p.rsplit('/', 1)[1]]
    n = int(cats[p].get('total_products') or 0)
    add(p, 'filter', dict(
        title=f'{nm} — {n} {plural(n, "модель", "модели", "моделей")}, цены | Barbax',
        desc=f'{nm}: {n} {plural(n, "модель", "модели", "моделей")} в разных цветах, подходят ко всем рамкам Werkel. Доставка по всей России.',
        h1=nm, text=None, faq=[], links=[('Розетки Werkel', R_R)],
        note=('Страница фильтра. Сейчас `noindex,nofollow`. Рекомендация: `noindex,follow` (вес передаётся товарам), не добавлять в sitemap. '
              f'Запрос «{key}» закреплён за разделом «Розетки Werkel» (см. карту ключей), поэтому открывать фильтр для индексации нужно только '
              'вместе с переносом этого ключа на фильтр и уникальным текстом 1 500+ знаков — иначе возникнет каннибализация. '
              'Title/Description/H1 ниже — заготовка на этот случай.')))

SERVICE = {
    '/werkel': dict(title='Werkel — розетки и выключатели | Barbax', desc='—', h1='Werkel',
                    note='Дублирует главную по интенту «werkel» (title «werkel», пустой description, тот же ассортимент). '
                         'Рекомендация: 301 на `/` (если страница не нужна в меню) или `noindex,follow` + исключить из sitemap.'),
    '/werkel-official': dict(title='Все товары Werkel | Barbax', desc='—', h1='Все товары Werkel',
                             note='Страница производителя (вывод всех 1 089 товаров), title «Werkel официальный сайт представителя», H1 «Веркель». '
                                  'Дублирует главную и раздел каталога; слово «официальный» без договора дилера вводит в заблуждение. '
                                  'Рекомендация: `noindex,follow`, исключить из sitemap, убрать «официальный» из title (если нет подтверждающего документа).'),
    '/manufacturers-ru': dict(title='Производители — Barbax', desc='—', h1='Производители',
                              note='Список производителей из одного бренда — малополезная страница. Рекомендация: `noindex,follow` или 301 на `/werkel-official`→`/`; '
                                   'закрыть маршрут `product/manufacturer` в robots.txt (см. 6.4).'),
    '/specials': dict(title='Акции и скидки на розетки и выключатели Werkel | Barbax',
                      desc='Товары Werkel со скидкой: рамки, розетки, выключатели. Актуальные акции интернет-магазина Barbax, доставка по всей России.',
                      h1='Акции на продукцию Werkel',
                      note='Индексировать можно, если на странице постоянно есть товары со скидкой; если акций нет — `noindex,follow`, чтобы не держать в индексе пустую страницу. '
                           'Текст — 2–3 предложения об условиях акций (сроки, как применяется скидка), без ключевого переспама.'),
}
for p, d in SERVICE.items():
    if p in live:
        add(p, 'service', dict(d, text=None, faq=[], links=[('Главная', '/'), ('Каталог розеток и выключателей', RS)]))

for p, d in CO.INFO.items():
    add(p, 'info', d)

missing = [p for p in PAGES if p not in live]
assert not missing, missing


PRODUCT_EXTRA = {
    'key': ['Лицевая панель продаётся отдельно: перед заказом проверьте, что её тип (USB, RJ-45, RJ-11, HDMI или силовая розетка) совпадает с тем, что стоит в подрозетнике, а цвет — с рамкой и соседними изделиями в блоке.',
            'Это лицевая часть устройства, поэтому её подбирают по двум признакам: что установлено под ней и какого цвета рамка. Если меняете только дизайн, электрику в стене трогать не придётся.'],
    'cable': ['Как рассчитать длину: измерьте трассу от распределительной коробки до каждой точки и добавьте 10–15 % на повороты и подключение. Для розеточных линий обычно берут сечение 2,5 мм², для освещения — 1,5 мм².',
              'Перед покупкой посчитайте метраж по плану: длина трассы по стене плюс запас на спуски к розеткам и выключателям. Цвет оплётки подбирают под изоляторы и корпуса ретро-розеток.'],
    'isolator': ['Количество изоляторов считают по трассе: на прямых участках их ставят примерно через 50–80 см, дополнительно — у каждого поворота и перед розетками, выключателями и коробками.',
                 'Чтобы не докупать мелочи, рассчитайте комплект сразу: изоляторы по длине трассы, втулки для прохода через стены и винты по числу изоляторов. Цвет фурнитуры подбирают под кабель.'],
    'cable_out': ['Втулки ставят там, где ретро-кабель проходит сквозь стену или перегородку: они защищают оплётку от истирания и закрывают отверстие. Цвет выбирают под кабель и изоляторы.',
                  'Посчитайте проходы через стены и перекрытия на плане трассы — на каждый понадобится втулка; для двух сторон стены берут комплект из двух штук.'],
    'led': ['Перед заказом уточните в характеристиках способ монтажа и напряжение питания; подсветку обычно размещают на высоте 20–40 см от пола вдоль лестниц и коридоров, чтобы свет не слепил.',
            'Подсветку используют как ночной ориентир в коридоре, детской или на лестнице. Цвет корпуса подбирают в тон рамкам и розеткам комнаты.'],
}
GENERIC_EXTRA = ['Перед заказом сверьте цвет и серию с остальными изделиями комплекта: если сомневаетесь в совместимости, напишите менеджеру артикул — проверим по каталогу Werkel.',
                 'Если собираете комплект из нескольких позиций, проверьте цвет и количество по списку — менеджер Barbax поможет с подбором по артикулу.']


def product_extra(pp, group, h1):
    low = h1.lower()
    if group not in PRODUCT_EXTRA:
        group = 'isolator' if ('изолятор' in low or 'винт' in low) else ('cable_out' if 'втулк' in low else group)
    return GT.pick(PRODUCT_EXTRA.get(group, GENERIC_EXTRA), pp, 'x')

# products
prod_info = {}
for pp, r in sorted(products.items()):
    raw = (r.get('h1') or [r.get('title', '')])[0]
    code, plain, h1 = clean_name(raw)
    a = r.get('attributes') or {}
    g = GT.product_group(plain, a.get('Тип изделия'))
    series, spath = series_of(plain) if g == 'frame' else (None, None)
    parent = parent_of(pp, plain, g, spath)
    assert parent in PAGES or parent in cats, (pp, parent)
    prod_info[pp] = dict(code=code, plain=plain, h1=h1, group=g, series=series, parent=parent)

# siblings by parent
children = collections.defaultdict(list)
for pp, d in prod_info.items():
    children[d['parent']].append(pp)

seen_titles = collections.Counter()
for pp, d in prod_info.items():
    r = products[pp]
    a = r.get('attributes') or {}
    h1 = d['h1']
    short = re.sub(r' для розеток и выключателей', '', h1)
    cands = [f'{h1} — купить в Barbax', f'{h1} — купить', h1, f'{short} — купить', short]
    title = next((t for t in cands if len(t) <= 70), trim(short, 70))
    seen_titles[title] += 1
    d['title'] = title
    price = price_of(r)
    stock = (r.get('stock') or '').strip()
    st = 'в наличии' if 'есть' in stock.lower() or 'налич' in stock.lower() and 'нет' not in stock.lower() else (stock.lower() or 'под заказ')
    spec = []
    if a.get('Материал изделия'):
        spec.append(a['Материал изделия'].replace(';', ', '))
    if a.get('Цвет изделия'):
        spec.append(a['Цвет изделия'].replace(';', '/'))
    if a.get('Номинальный ток, А') and d['group'] not in ('frame',):
        spec.append(a['Номинальный ток, А'] + ' А')
    if a.get('Степень пылевлагозащиты'):
        spec.append(a['Степень пылевлагозащиты'])
    wr = a.get('Гарантийный срок, мес.')
    art = f' ({d["code"]})' if d['code'] else ''
    ptxt = f'Цена {GT.fmt_price(price)}, {st}. ' if price else ''
    tail = 'Доставка по всей России' + (f', гарантия {wr} мес.' if wr else '.')
    variants = [
        f'{h1}{art}: {", ".join(spec)}. {ptxt}{tail}' if spec else f'{h1}{art}. {ptxt}{tail}',
        f'{h1}: {", ".join(spec)}. {ptxt}{tail}' if spec else f'{h1}. {ptxt}{tail}',
        f'{h1}. {ptxt}Доставка по всей России.',
        f'{short}. {ptxt}Доставка по России.',
    ]
    d['desc'] = next((v for v in variants if len(v) <= 160), trim(variants[-1], 160))
    parent_name = PAGES[d['parent']]['h1'] if d['parent'] in PAGES else ''
    p_for_text = dict(clean_name=h1, url=r['url'], sku=d['code'] or r.get('model', ''), attributes=a,
                      price=price, stock=stock)
    text, _ = GT.product_text(p_for_text, d['series'], parent_name)
    if len(text) < 500:
        text = text.rstrip() + ' ' + product_extra(pp, d['group'], h1)
    d['text'] = text
    d['faq'] = GT.GROUP[d['group']]['faq']
    sib = [s for s in children[d['parent']] if s != pp]
    k = sum(map(ord, pp)) % max(1, len(sib)) if sib else 0
    sib = (sib[k:] + sib[:k])[:3]
    d['links'] = [(PAGES[d['parent']]['h1'] if d['parent'] in PAGES else d['parent'], d['parent'])] + \
                 [(prod_info[s]['h1'], s) for s in sib]
    if d['group'] == 'frame':
        d['links'] += [('Розетки Werkel', R_R), ('Выключатели Werkel', RV)]
    elif d['group'] in ('socket', 'switch', 'pass', 'cross', 'sensor', 'dimmer', 'data', 'key') and 'ретро' not in h1.lower():
        d['links'] += [('Рамки Werkel', '/ramki_werkel')]
    photos = int(r.get('photos') or 1)
    d['alts'] = [f'{h1} — вид спереди'] + [f'{h1} — фото {i}' for i in range(2, photos + 1)]

dup_titles = [t for t, c in seen_titles.items() if c > 1]
for pp, d in prod_info.items():
    if d['title'] in dup_titles:
        suffix = f' {d["code"] or products[pp].get("model", "")}'
        d['title'] = trim(d['title'].replace(' — купить в Barbax', '').replace(' — купить', ''), 70 - len(suffix)) + suffix
# second pass: different URLs with the same code (e.g. W1185001 twice) -> add the model / product id
for field, lim in (('title', 70), ('desc', 160)):
    cnt = collections.Counter(d[field] for d in prod_info.values())
    groups = collections.defaultdict(list)
    for pp, d in sorted(prod_info.items()):
        if cnt[d[field]] > 1:
            groups[d[field]].append(pp)
    for val, pps in groups.items():
        for i, pp in enumerate(pps):
            r = products[pp]
            model = r.get('model') or r.get('product_id') or str(i + 1)
            if field == 'title':
                tag = f' ({model})'
                prod_info[pp]['title'] = trim(val, lim - len(tag)) + tag
            else:
                tag = f' Код {model}.'
                prod_info[pp]['desc'] = trim(val, lim - len(tag)) + tag
    left = [v for v, n in collections.Counter(d[field] for d in prod_info.values()).items() if n > 1]
    log('dup product', field, 'after 2nd pass', len(left), left[:3])
log('dup product titles fixed', len(dup_titles))

# ------------------------------------------------------------------ assortment sections for short category texts
def plen(text):
    t = re.sub(r'^(#+|-) ', '', text or '', flags=re.M)
    return len(t.replace('\n', ' ').strip())


def cat_products(path):
    items = {}
    r = cats.get(path) or {}
    for n, h in r.get('listed_products') or []:
        if path_of(h) in products:
            items[path_of(h)] = products[path_of(h)]
    for pp, d in prod_info.items():
        if d['parent'] == path or d['parent'].startswith(path + '/'):
            items[pp] = products[pp]
    return items


def assortment_section(path, d):
    r = cats[path]
    items = cat_products(path)
    if not items:
        return ''
    total = max(int(r.get('total_products') or 0), len(items))
    prices = sorted((price_of(x), pp) for pp, x in items.items() if price_of(x))
    colours = collections.Counter()
    types = collections.Counter()
    for x in items.values():
        a = x.get('attributes') or {}
        for c in (a.get('Цвет изделия') or '').split(';'):
            if c.strip():
                colours[c.strip().lower()] += 1
        if a.get('Тип изделия'):
            types[a['Тип изделия'].strip().lower()] += 1
    head = GT.pick(['Ассортимент и цены', 'Что есть в наличии и сколько стоит', 'Модели и цены в разделе'], path, 'h')
    L = [f'## {head}']
    s1 = f'На {AUDIT_DATE} здесь {total} {plural(total, "товар", "товара", "товаров")}'
    subs = [x for x in (r.get('subcats') or []) if path_of(x[1]) in cats]
    if subs:
        s1 += f' и {len(subs)} {plural(len(subs), "подраздел", "подраздела", "подразделов")}: ' + ', '.join(x[0] for x in subs[:8]) + ('…' if len(subs) > 8 else '')
    s1 += '.'
    if prices:
        s1 += f' Цены — от {GT.fmt_price(prices[0][0])} до {GT.fmt_price(prices[-1][0])}.'
    if len(colours) > 1:
        s1 += f' Доступные цвета: {", ".join(c for c, _ in colours.most_common(12))}.'
    if len(types) > 1:
        s1 += ' Типы: ' + ', '.join(t for t, _ in types.most_common(4)) + '.'
    L.append(s1)
    if prices:
        L.append(GT.pick(['Несколько моделей для ориентира:', 'Примеры позиций из каталога:', 'Ориентиры по цене:'], path, 'e'))
        picks = [prices[0], prices[len(prices) // 2], prices[-1]]
        seen = set()
        for pr, pp in picks:
            if pp in seen:
                continue
            seen.add(pp)
            L.append(f'- {prod_info[pp]["h1"] if pp in prod_info else pp} — {GT.fmt_price(pr)}')
    L.append(GT.pick([
        'Цены и наличие в карточках обновляются при каждом поступлении; если нужной позиции нет, оформите предзаказ или позвоните — предложим замену того же цвета.',
        'Наличие указано в карточке каждого товара. Если позиции нет на складе, мы подберём аналог с тем же посадочным размером и цветом.',
        'Актуальная цена и остаток — в карточке товара; при заказе нескольких позиций проверьте, что все механизмы и рамки одного цвета.'], path, 'f')
        + ' Сомневаетесь в совместимости — напишите на Info@barbax.ru или позвоните +7 (495) 532-30-66, сверим по артикулам.')
    return '\n'.join(L)


def colour_list_section(path, d):
    subs = sorted(c for c in cats if c.startswith(path + '/') and c.count('/') == path.count('/') + 1)
    if not subs:
        return ''
    L = [f'## Цвета серии {d.get("series", "")}'.rstrip(), 'Каждый оттенок вынесен в отдельный подраздел (число моделей и минимальная цена):']
    for c in subs:
        it = [x for x in cat_products(c).values()]
        pr = [price_of(x) for x in it if price_of(x)]
        nm = PAGES[c].get('colour') if c in PAGES and PAGES[c].get('colour') else (cats[c].get('h1') or [c])[0]
        L.append(f'- {nm} — {len(it)} {plural(len(it), "модель", "модели", "моделей")}' + (f', от {GT.fmt_price(min(pr))}' if pr else ''))
    return '\n'.join(L)


EXTENDED = []
for path, d in PAGES.items():
    if d['kind'] not in ('category', 'series') or path not in cats or plen(d.get('text')) >= 1500:
        continue
    add_secs = []
    if d['kind'] == 'series':
        add_secs.append(colour_list_section(path, d))
    if plen(d['text'] + '\n'.join(add_secs)) < 1500 or d['kind'] == 'category':
        add_secs.append(assortment_section(path, d))
    add_secs = [x for x in add_secs if x]
    if add_secs:
        # insert before the final "Доставка" section if present, else append
        t = d['text'].rstrip()
        m = re.search(r'\n## (Доставка[^\n]*)\n', t)
        if m:
            d['text'] = t[:m.start()] + '\n\n' + '\n\n'.join(add_secs) + '\n' + t[m.start():]
        else:
            d['text'] = t + '\n\n' + '\n\n'.join(add_secs)
        EXTENDED.append(path)
log('extended', len(EXTENDED))

# empty retro-switch category: products exist one level up, they are just not attached to it
RETRO_SW = NK + '/vyklyuchateli_nakladnogo_montazha_werkel/vyklyuchatel_retro_werkel'
if RETRO_SW in PAGES and int(cats[RETRO_SW].get('total_products') or 0) == 0:
    rs = sorted(((price_of(products[pp]), pp) for pp, d in prod_info.items()
                 if 'ретро' in d['h1'].lower() and 'выключат' in d['h1'].lower() and price_of(products[pp])), key=lambda x: x[0])
    d = PAGES[RETRO_SW]
    sec = ['## Модели ретро-выключателей Werkel',
           f'В каталоге Barbax {len(rs)} {plural(len(rs), "позиция", "позиции", "позиций")} для ретро-проводки этого типа — '
           'поворотные переключатели на одну и две линии, сменные ручки и крепёж:']
    sec += [f'- {prod_info[pp]["h1"]} — {GT.fmt_price(pr)}' for pr, pp in rs[:8]]
    d['text'] = d['text'].rstrip() + '\n\n' + '\n'.join(sec)
    d['note'] = (f'Раздел пуст (0 товаров), хотя {len(rs)} ретро-выключателей и аксессуаров к ним лежат в родительском разделе. '
                 'Привяжите эти товары к подкатегории (Каталог → Товары → вкладка «Связи»). Пока раздел пуст — `noindex,follow` '
                 'и скрыть из меню, иначе Яндекс может счесть страницу малополезной.')

# ------------------------------------------------------------------ semantic core
rows = SEM.rows()
with open(os.path.join(ROOT, 'keywords_core.csv'), encoding='utf-8') as _f:
    WS_KEYS = sum(1 for _ in csv.DictReader(_f))
keys_by_path = collections.defaultdict(list)
for row in rows:
    keys_by_path[path_of(row['url'].split(' ')[0])].append(row)
# new articles are information pages with a root slug (deploy/sql/05_articles.sql), not existing pages yet
ARTICLE_PATHS = {path_of(r['url'].split(' ')[0]) for r in rows if r['cluster'].startswith('Статья')}
for row in rows:
    tp = path_of(row['url'].split(' ')[0])
    assert tp in PAGES or tp in ARTICLE_PATHS, tp


def product_keys(pp):
    d = prod_info[pp]
    a = products[pp].get('attributes') or {}
    ks = [re.sub(r'[()]', '', d['h1']).lower().replace('  ', ' ')]
    t, c = a.get('Тип изделия'), a.get('Цвет изделия')
    if t:
        ks.append((f'{t} werkel' + (f' {c.replace(";", " ")}' if c else '')).lower())
    if d['code']:
        ks.append(f'werkel {d["code"].lower()}')
    ks.append(ks[0] + ' купить')
    return list(dict.fromkeys(ks))


# ------------------------------------------------------------------ problem detection
title_count = collections.Counter((r.get('title') or '').strip() for r in live.values())
desc_count = collections.Counter((r.get('description') or '').strip() for r in live.values() if r.get('description'))


CODE_URLS = collections.defaultdict(list)
for _pp, _d in prod_info.items():
    if _d['code']:
        CODE_URLS[_d['code']].append(_pp)


def problems(path, r, kind):
    out = []
    if kind == 'product' and path in prod_info and len(CODE_URLS.get(prod_info[path]['code'], [])) > 1:
        code = prod_info[path]['code']
        others = [x for x in CODE_URLS[code] if x != path]
        col = lambda x: ((products[x].get('attributes') or {}).get('Цвет изделия') or '').strip().lower()
        same = [x for x in others if col(x) == col(path)]
        if same:
            out.append(f'артикул {code} и цвет совпадают с карточкой {", ".join("https://barbax.ru" + x for x in same)} — '
                       'сверить: если это один товар, оставить одну карточку, со второй 301; если разные — исправить артикул/название')
        else:
            out.append(f'артикул {code} общий для {len(others) + 1} цветов — в Product JSON-LD и YML-фиде дать уникальный sku '
                       f'(код модели {products[path].get("model") or "—"}), иначе Яндекс Товары может склеить предложения')
    t = (r.get('title') or '').strip()
    ds = (r.get('description') or '').strip()
    h1 = r.get('h1') or []
    if not t:
        out.append('title пустой')
    else:
        if len(t) > 70:
            out.append(f'title длиннее 70 символов ({len(t)})')
        if len(t) < 25 and kind != 'info':
            out.append(f'title слишком короткий ({len(t)}), без коммерческих слов')
        if title_count[t] > 1:
            out.append(f'title дублируется ещё на {title_count[t] - 1} стр.')
        if 'werkelexpress' in t.lower():
            out.append('в title «Werkelexpress» — чужой бренд/опечатка')
        if re.search(r'успей|акци|-в наличии|официальн', t.lower()):
            out.append('кликбейт/недоказуемые обещания в title («успей», «официальный», «-в наличии»)')
        if 'москв' in t.lower() and kind in ('product', 'category', 'colour', 'series'):
            out.append('в title привязка к Москве, а продажи по всей России')
    if not ds:
        out.append('description пустой')
    else:
        if len(ds) > 160:
            out.append(f'description длиннее 160 символов ({len(ds)})')
        if desc_count[ds] > 1:
            out.append(f'description дублируется ещё на {desc_count[ds] - 1} стр.')
        if not re.search(r'[.!?…»)]$', ds):
            out.append('description обрезан на полуслове')
        if re.search(r'\bWerke\b', ds):
            out.append('опечатка «Werke» в description')
        if 'москв' in ds.lower() and kind in ('product', 'category', 'colour', 'series'):
            out.append('description обещает доставку «по Москве», хотя магазин доставляет по всей России')
    if r.get('keywords'):
        out.append('заполнен meta keywords (не используется поисковиками, раскрывает ключи конкурентам)')
    if not h1:
        out.append('нет H1')
    elif len(h1) > 1:
        out.append(f'несколько H1 ({len(h1)})')
    else:
        if CODE_RE.match(h1[0]) and re.search(r'\d', CODE_RE.match(h1[0]).group(1)):
            out.append('H1 начинается с артикула («W…/ …») — неудобно читать, артикул лучше вынести в характеристики')
        if re.search(r'\bwerkel\b', h1[0]):
            out.append('«werkel» со строчной буквы в H1')
        if h1[0].strip().lower() == t.lower():
            out.append('H1 совпадает с title — упущена возможность расширить семантику')
    if kind in ('category', 'colour', 'series', 'home', 'filter') and not r.get('canonical'):
        out.append('нет rel=canonical')
    if r.get('canonical') and r['canonical'].rstrip('/') != r['url'].rstrip('/'):
        out.append(f'canonical указывает на другой адрес ({r["canonical"]})')
    if 'nofollow' in (r.get('robots') or ''):
        out.append(f'meta robots «{r["robots"]}» — nofollow обрывает передачу веса товарам')
    dl = int(r.get('desc_len') or 0)
    if kind in ('category', 'colour', 'series', 'home'):
        if dl == 0:
            out.append('нет SEO-текста')
        elif dl < 1500:
            out.append(f'SEO-текст короткий ({dl} симв.)')
    if kind == 'product':
        if dl < 300:
            out.append(f'описание товара короткое ({dl} симв.)')
        if 'идеальн' in (r.get('desc_text') or '').lower():
            out.append('шаблонное описание («идеальное сочетание…») — низкая полезность')
        if int(r.get('reviews') or 0) == 0:
            out.append('нет отзывов')
        if 'Product' not in (r.get('jsonld') or []):
            out.append('нет разметки Product')
    if int(r.get('img_no_alt') or 0):
        out.append(f'{r["img_no_alt"]} изображений без alt')
    if kind in ('category', 'colour') and str(r.get('total_products')) == '0':
        out.append('в разделе 0 товаров')
    return out


# ------------------------------------------------------------------ rendering helpers
def render_text(text):
    out = []
    for line in (text or '').split('\n'):
        if line.startswith('### '):
            out.append(f'*[H3] {line[4:].strip()}*')
        elif line.startswith('## '):
            out.append(f'**[H2] {line[3:].strip()}**')
        else:
            out.append(line)
        out.append('') if line.startswith('#') else None
    s = '\n'.join(out)
    return re.sub(r'\n{3,}', '\n\n', s).strip()


def heads(text):
    hs = []
    for line in (text or '').split('\n'):
        if line.startswith('## '):
            hs.append(['H2', line[3:].strip()])
        elif line.startswith('### '):
            hs.append(['H3', line[4:].strip()])
    return hs


def plain_len(text):
    t = re.sub(r'^#+ ', '', text or '', flags=re.M)
    t = re.sub(r'^- ', '', t, flags=re.M)
    return len(t.replace('\n', ' ').strip())


def ld(obj):
    return '```json\n' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '\n```'


def ld_pretty(obj):
    return '```json\n' + json.dumps(obj, ensure_ascii=False, indent=1) + '\n```'


def crumb_name(p):
    if p == '/':
        return 'Главная'
    d = PAGES.get(p)
    nm = d['h1'] if d else (cats[p].get('h1') or [p])[0]
    nm = re.sub(r' для розеток и выключателей', '', nm)
    nm = re.sub(r'^Каталог ', '', nm)
    return nm


def chain(path):
    parts = [p for p in path.split('/') if p]
    out = [('/', 'Главная')]
    acc = ''
    for x in parts:
        acc += '/' + x
        if acc in PAGES or acc in cats:
            out.append((acc, crumb_name(acc)))
    return out


def breadcrumb_ld(items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': B + (p if p != '/' else '/')}
                                for i, (p, n) in enumerate(items)]}


def faq_ld(faq):
    return {'@context': 'https://schema.org', '@type': 'FAQPage',
            'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}


def collection_ld(path, d, r):
    items = []
    for i, (n, h) in enumerate((r.get('listed_products') or [])[:10]):
        pp = path_of(h)
        nm = prod_info[pp]['h1'] if pp in prod_info else n
        items.append({'@type': 'ListItem', 'position': i + 1, 'url': h, 'name': nm})
    obj = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': d['h1'], 'url': B + path,
           'description': d.get('desc') or '', 'isPartOf': {'@type': 'WebSite', 'name': 'Barbax', 'url': B + '/'}}
    if items:
        obj['mainEntity'] = {'@type': 'ItemList', 'numberOfItems': int(r.get('total_products') or len(items)),
                             'itemListElement': items}
    return obj


ORG = {'@context': 'https://schema.org', '@type': 'OnlineStore', '@id': B + '/#organization', 'name': 'Barbax',
       'url': B + '/', 'logo': B + '/image/catalog/icons/logo-barbaxx-192x192.png', 'telephone': '+7-495-532-30-66',
       'email': 'Info@barbax.ru',
       'address': {'@type': 'PostalAddress', 'addressCountry': 'RU', 'addressLocality': 'Москва', 'streetAddress': 'ул. Люблинская, 141'},
       'areaServed': {'@type': 'Country', 'name': 'Россия'},
       'brand': {'@type': 'Brand', 'name': 'Werkel'},
       'hasMerchantReturnPolicy': {'@type': 'MerchantReturnPolicy', 'applicableCountry': 'RU',
                                   'returnPolicyCategory': 'https://schema.org/MerchantReturnFiniteReturnWindow',
                                   'merchantReturnDays': 7, 'returnMethod': 'https://schema.org/ReturnByMail'}}
WEBSITE = {'@context': 'https://schema.org', '@type': 'WebSite', '@id': B + '/#website', 'name': 'Barbax', 'url': B + '/',
           'inLanguage': 'ru', 'publisher': {'@id': B + '/#organization'},
           'potentialAction': {'@type': 'SearchAction',
                               'target': B + '/index.php?route=product/search&search={search_term_string}',
                               'query-input': 'required name=search_term_string'}}
STORE = {'@context': 'https://schema.org', '@type': 'Store', 'name': 'Barbax — пункт выдачи', 'url': B + '/',
         'telephone': '+7-495-532-30-66', 'parentOrganization': {'@id': B + '/#organization'},
         'address': {'@type': 'PostalAddress', 'addressCountry': 'RU', 'addressLocality': 'Москва', 'streetAddress': 'ул. Люблинская, 141'},
         'openingHours': '[Заполнить: например, Mo-Fr 10:00-19:00]'}


def current_block(path, r, kind):
    L = []
    L.append(f'- Статус: {r.get("status")}; тип по шаблону: {r.get("type")}')
    L.append(f'- Title ({len(r.get("title") or "")}): «{esc(r.get("title"))}»')
    L.append(f'- Description ({len(r.get("description") or "")}): «{esc(r.get("description")) or "—"}»')
    if r.get('keywords'):
        L.append(f'- Keywords: «{esc(trim(r.get("keywords"), 150))}»')
    L.append(f'- H1: {"; ".join(r.get("h1") or []) or "—"}')
    h2 = [x for x in (r.get('h2') or []) if x.strip()]
    h3 = [x for x in (r.get('h3') or []) if x.strip()]
    if kind != 'product':
        L.append(f'- H2: {esc("; ".join(h2[:8])) or "—"}{" …" if len(h2) > 8 else ""}; H3: {esc("; ".join(h3[:6])) or "—"}{" …" if len(h3) > 6 else ""}')
    dl = int(r.get('desc_len') or 0)
    L.append(f'- Текст: {dl} симв.' + (f' — «{esc(trim(r.get("desc_text") or "", 140))}…»' if dl else ''))
    L.append(f'- Canonical: {r.get("canonical") or "нет"}; robots: {r.get("robots") or "не задан (index, follow)"}')
    L.append(f'- Микроразметка: JSON-LD {", ".join(r.get("jsonld") or []) or "нет"}; microdata {", ".join(r.get("microdata") or []) or "нет"}')
    L.append(f'- Изображения: {r.get("img_total")} шт., без alt — {r.get("img_no_alt")}')
    if kind in ('category', 'colour', 'series', 'filter'):
        L.append(f'- Товаров в разделе: {r.get("total_products") or 0}; подразделов: {len(r.get("subcats") or [])}')
    if kind == 'product':
        L.append(f'- Цена: {GT.fmt_price(price_of(r)) or "—"}; наличие: {r.get("stock") or "—"}; фото: {r.get("photos")}; отзывов: {r.get("reviews")}')
    return L


def page_block(path, d, level='###'):
    r = live[path]
    kind = d['kind']
    url = B + path
    L = [f'{level} {d["h1"]}', '', f'**URL:** {url}', '']
    L.append('**Текущее состояние**')
    L += current_block(path, r, kind)
    ks = keys_by_path.get(path, [])
    L.append('- Ключи (целевые): ' + ('; '.join(f'{k["keyword"]} ({k["tier"]})' for k in ks) if ks else
                                       'отдельных ключей из ядра нет — страница поддерживает ключи родительского раздела'))
    pr = problems(path, r, kind)
    L.append('- Проблемы: ' + ('; '.join(pr) if pr else 'критичных нет'))
    L.append('')
    if d.get('note'):
        L += ['**Рекомендация**', '', d['note'], '']
    L.append('**Новые мета-теги**')
    L.append(f'- Title ({len(d["title"])}): {d["title"]}')
    if d.get('desc') and d['desc'] != '—':
        L.append(f'- Description ({len(d["desc"])}): {d["desc"]}')
    L.append(f'- H1: {d["h1"]}')
    hs = heads(d.get('text'))
    if hs:
        L.append('- Структура: ' + ' → '.join(f'{h}: {t}' for h, t in hs))
    L.append('')
    if d.get('text'):
        L.append(f'**SEO-текст** ({plain_len(d["text"])} симв.)')
        L.append('')
        L.append(render_text(d['text']))
        L.append('')
    if d.get('faq'):
        L.append('**FAQ**')
        L += [f'- **{q}** {a}' for q, a in d['faq']]
        L.append('')
    # technical
    L.append('**Технические настройки**')
    noindex = kind in ('filter',) or path in ('/werkel', '/werkel-official', '/manufacturers-ru')
    L.append(f'- Canonical: {url}' + (' (self); на страницах пагинации `?page=N` — self-canonical на свою страницу' if kind in ('category', 'series', 'colour') else ''))
    L.append(f'- Robots: {"noindex, follow" if noindex else "index, follow"}' + ('; не включать в sitemap' if noindex else '; включить в sitemap'))
    L.append(f'- ЧПУ: оставить `{path}` (адрес уже читаемый; смена без необходимости обнуляет накопленные сигналы)')
    if kind in ('category', 'series', 'colour', 'home'):
        L.append(f'- Alt для баннера/обложки раздела: «{d["h1"]}»; alt миниатюр товаров = название товара (без «купить»)')
    cr = chain(path)
    if path != '/':
        L.append('- Хлебные крошки: ' + ' › '.join(n for p, n in cr) + (f' › {d["h1"]}' if cr[-1][0] != path else ''))
    links = [(a, p) for a, p in d.get('links') or [] if p != path]
    if links:
        L.append('- Перелинковка: ' + '; '.join(f'[{a}]({B + p})' for a, p in links))
    if d.get('quick'):
        L.append('- Быстрые ссылки Яндекса (короткие названия пунктов меню/плиток): ' + ', '.join(d['quick']))
    if kind in ('category', 'series', 'colour'):
        L.append('- Сниппет: цена «от …» и число моделей в description; блок FAQ на странице даёт материал для ответов Алисы; '
                 'название раздела в меню — короткое, как в H1 без бренда (основа для быстрых ссылок).')
    L.append('')
    # JSON-LD
    if kind == 'home':
        L.append('**JSON-LD** (Organization/OnlineStore, WebSite + SearchAction; Store/LocalBusiness — только если по адресу есть пункт выдачи)')
        L += [ld_pretty(ORG), ld_pretty(WEBSITE), ld_pretty(STORE)]
    elif kind in ('category', 'series', 'colour', 'filter'):
        L.append('**JSON-LD** (CollectionPage + ItemList — первые 10 товаров, полный список формирует OCMOD; BreadcrumbList; FAQPage — по желанию)')
        L.append(ld(collection_ld(path, d, r)))
        L.append(ld(breadcrumb_ld(cr if cr[-1][0] == path else cr + [(path, d['h1'])])))
        if d.get('faq'):
            L.append(ld(faq_ld(d['faq'])))
    elif kind in ('info', 'service'):
        L.append('**JSON-LD**')
        L.append(ld(breadcrumb_ld([('/', 'Главная'), (path, d['h1'])])))
        if path == '/contacts' or path.startswith('/o_kompanii'):
            L.append(ld({'@context': 'https://schema.org', '@type': 'ContactPage' if path == '/contacts' else 'AboutPage',
                         'url': url, 'name': d['h1'], 'mainEntity': {'@id': B + '/#organization'}}))
        if d.get('faq'):
            L.append(ld(faq_ld(d['faq'])))
    L.append('')
    return L


def product_block(pp):
    d = prod_info[pp]
    r = products[pp]
    url = B + pp
    a = r.get('attributes') or {}
    L = [f'#### {d["h1"]}', '', f'**URL:** {url}', '', '**Текущее состояние**']
    L += current_block(pp, r, 'product')
    L.append('- Ключи: ' + '; '.join(product_keys(pp)) + ' (мНЧ, длинный хвост)')
    pr = problems(pp, r, 'product')
    L.append('- Проблемы: ' + ('; '.join(pr) if pr else 'критичных нет'))
    L.append('')
    L.append('**Новые мета-теги**')
    L.append(f'- Title ({len(d["title"])}): {d["title"]}')
    L.append(f'- Description ({len(d["desc"])}): {d["desc"]}')
    L.append(f'- H1: {d["h1"]}')
    L.append('- Структура: H2: Описание → H2: Характеристики (таблица атрибутов) → H2: Вопросы и ответы → H2: С этим товаром покупают')
    L.append('')
    L.append(f'**SEO-текст** ({len(d["text"])} симв.)')
    L.append('')
    L.append(d['text'])
    L.append('')
    L.append('**FAQ**')
    L += [f'- **{q}** {a_}' for q, a_ in d['faq']]
    L.append('')
    cr = chain(d['parent']) + [(pp, d['h1'])]
    L.append('**Технические настройки**')
    L.append(f'- Alt: ' + ' | '.join(f'«{x}»' for x in d['alts']))
    L.append(f'- Canonical: {url} (self, уже есть); robots: index, follow; ЧПУ без изменений')
    L.append('- Хлебные крошки (от главной категории товара): ' + ' › '.join(n for p, n in cr))
    L.append('- Перелинковка: ' + '; '.join(f'[{x}]({B + p})' for x, p in d['links']))
    L.append('- Сниппет: цена и наличие в description и в разметке Offer; товар — в YML-фиде Яндекс Товаров')
    L.append('')
    price = price_of(r)
    stock = (r.get('stock') or '').lower()
    avail = 'https://schema.org/InStock' if ('есть' in stock or 'в наличии' in stock) else (
        'https://schema.org/PreOrder' if 'заказ' in stock or 'ожида' in stock else 'https://schema.org/OutOfStock')
    prod = {'@context': 'https://schema.org', '@type': 'Product', 'name': d['h1'],
            'sku': (d['code'] if len(CODE_URLS.get(d['code'], [])) <= 1 else f"{d['code']}-{r.get('model')}") if d['code'] else (r.get('model') or ''), 'mpn': d['code'] or None, 'brand': {'@type': 'Brand', 'name': 'Werkel'},
            'image': r.get('og_image') or '', 'description': trim(d['text'], 300),
            'category': crumb_name(d['parent'])}
    if not prod['mpn']:
        del prod['mpn']
    if a.get('Цвет изделия'):
        prod['color'] = a['Цвет изделия'].replace(';', '/')
    if a.get('Материал изделия'):
        prod['material'] = a['Материал изделия'].replace(';', ', ')
    if price:
        prod['offers'] = {'@type': 'Offer', 'url': url, 'price': f'{price:.0f}' if price == int(price) else f'{price:.2f}',
                          'priceCurrency': 'RUB', 'availability': avail, 'itemCondition': 'https://schema.org/NewCondition',
                          'seller': {'@id': B + '/#organization'}}
    L.append('**JSON-LD** (Product + Offer без aggregateRating — отзывов нет; BreadcrumbList)')
    L.append(ld(prod))
    L.append(ld(breadcrumb_ld(cr)))
    L.append('')
    return L


# ------------------------------------------------------------------ assemble document
N_PROD = len(products)
N_CAT = len(cats)
img_total = sum(int(r.get('img_total') or 0) for r in live.values())
img_no_alt = sum(int(r.get('img_no_alt') or 0) for r in live.values())
empty_cats = [p for p, r in cats.items() if str(r.get('total_products')) == '0']
generic_bc = sum(1 for r in products.values() if len(r.get('breadcrumbs') or []) <= 2)

doc = []
W = doc.append
W('# SEO-описания страниц barbax.ru (Werkel): семантическое ядро, мета-теги, тексты, микроразметка, технические рекомендации')
W('')
W(f'Дата аудита: {AUDIT_DATE}. Сайт: https://barbax.ru (ocStore 3.0.3.7, тема Unishop2, хостинг Beget). Регион продвижения: вся Россия. Поисковая система: Яндекс (рекомендации совместимы с Google).')
W('')
W('## Содержание')
TOC = ['1. Введение и методика', '2. Сводка аудита', '3. Семантическое ядро', '4. Карта сайта и распределение ключей',
       '5. Описания страниц', '6. Технические рекомендации', '7. E-E-A-T и коммерческие факторы', '8. План блога',
       '9. Источники и выводы', '10. Следующие шаги', '11. Приложение: контроль качества']
for t in TOC:
    W(f'- {t}')
W('')

# 1 intro
W('## 1. Введение и методика')
W('')
W(f'Документ — единое техническое задание для SEO-продвижения интернет-магазина Barbax в Яндексе. Для **каждой** проиндексированной страницы сайта ({len(PAGES) + len(prod_info)} страниц: главная, {N_CAT} категорий и подкатегорий, {len([p for p in PAGES if PAGES[p]["kind"] in ("info", "service")])} информационных и служебных страниц, {N_PROD} карточек товаров) приведены текущее состояние, новые Title/Description/H1, структура заголовков, SEO-текст, FAQ, alt-тексты, canonical/robots, хлебные крошки, перелинковка, рекомендации по сниппету и готовая JSON-LD разметка.')
W('')
W('**Как собирались данные**')
W(f'- Полный обход сайта собственным краулером ({len(recs)} URL: {N_PROD} товаров, {len([r for r in recs if r.get("type") == "category"])} адресов категорий, ошибки и редиректы) с разбором title, description, keywords, H1–H3, canonical, robots, JSON-LD/microdata, alt, характеристик, цен и наличия. Скрипты — `experiments/seo_audit/` (crawl.py → extract.py → build_doc.py).')
W(f'- Проверка заголовков ответа (HTTP/2, gzip, кэширование, зеркала) curl; анализ robots.txt и трёх sitemap-файлов.')
W('- Официальная документация Яндекса и Google (раздел 9) — каждая рекомендация опирается на конкретную страницу справки.')
W('')
W('**Ограничения (честно)**')
W('- **Частоты — из API Вордстата** (ключ из задачи, регион 225 «Россия»): основное ядро с точными частотами — `keywords_core.csv` (' + str(WS_KEYS) + ' ключей, широкая и точная `"!…"` частота, один ключ — одна страница); методика и лимиты API — раздел 0 `SEO_AUDIT.md`. Ниже по тексту частотные группы показаны диапазонами (ВЧ > 5 000, СЧ 500–5 000, НЧ 50–500, мНЧ < 50 показов в месяц) — это первичное ядро `data/semantic_core.csv`, по которому писались тексты. Целевые страницы в двух файлах совпадают не для всех ключей; при расхождении приоритет у `keywords_core.csv` (он построен на фактических частотах API).')
W('- **Файл werkel.txt, упомянутый в задаче, в репозитории отсутствует** (в репозитории только README.md и удалённый архив сайта). Ядро собрано заново по ассортименту сайта, структуре каталога и типовым запросам ниши и расширено до ' + str(len(rows)) + ' ключей; если werkel.txt появится, его ключи добавляются в seeds `experiments/seo_audit/ws_collect.py` и распределяются `ws_core.py` по тем же правилам.')
W('- Все изменения сайта собраны в пакет `deploy/` (мета, тексты, события, robots.txt, .htaccess; бэкап делается автоматически) и записаны в `SEO_CHANGELOG.md`. **На barbax.ru пакет пока не применён**: FTP-логин из задачи отвечает 530. Мета-теги для ручного импорта — в `data/meta_import.csv`.')
W('- Реквизиты (ИНН/ОГРН), режим работы и сроки доставки по регионам на сайте не опубликованы — в текстах стоят заполнители «[Заполнить: …]», их нельзя заменять выдуманными данными.')
W('')
W('**Правила текстов**: только white-hat; тексты написаны заново (не копия производителя и текущих описаний), без скрытого текста; плотность самого частого слова ≤ 3–5 %; учтён mobile-first (текст и характеристики видны без кликов, FAQ раскрытым списком или `<details>` с текстом в HTML). Измеренные показатели — в приложении 11.')
W('')
W('**Разметка заголовков в текстах**: строка `**[H2] …**` — это тег `<h2>`, `*[H3] …*` — тег `<h3>`; списки — `<ul>`. JSON-LD вставлять в `<script type="application/ld+json">` (в документе — минифицированный вид).')
W('')

# 2 summary
W('## 2. Сводка аудита')
W('')
st_counts = collections.Counter(r.get('status') for r in recs)
W('| Показатель | Значение |')
W('|---|---|')
W(f'| URL в обходе | {len(recs)} (200: {st_counts.get(200, 0)}, 404: {st_counts.get(404, 0)}, 500: {st_counts.get(500, 0)}) |')
W(f'| Индексируемые страницы (200, без редиректа и параметров) | {len(live)} |')
W(f'| Товаров / категорий | {N_PROD} / {N_CAT} (из них {len(colour_pages)} цветовых подкатегорий рамок, {len(FILTER)} фильтр-страниц) |')
W(f'| Настоящие 404 со ссылками | {len(REAL_404)} (остальные 404 — артефакты относительных ссылок обхода, исключены) |')
W(f'| Sitemap: записей / уникальных | {SM_TOTAL} / {SM_UNIQUE} (×{SM_TOTAL / SM_UNIQUE:.1f}), lastmod {min(LMS)}…{max(LMS)} |')
W(f'| Зеркала | http:// и www. отдают 200 без редиректа |')
W(f'| Категории без canonical | {sum(1 for r in cats.values() if not r.get("canonical"))} из {N_CAT} |')
W(f'| Категории без SEO-текста | {sum(1 for r in cats.values() if int(r.get("desc_len") or 0) == 0)} из {N_CAT} |')
W(f'| Страницы с пустым description | {sum(1 for r in live.values() if not r.get("description"))} |')
W(f'| Страницы с заполненным keywords | {sum(1 for r in live.values() if r.get("keywords"))} |')
W(f'| Товары с артикулом в начале H1 | {sum(1 for r in products.values() if CODE_RE.match((r.get("h1") or [""])[0]))} |')
W(f'| Товары с «Москв…» в description | {sum(1 for r in products.values() if "москв" in (r.get("description") or "").lower())} |')
W(f'| Товары с отзывами | {sum(1 for r in products.values() if int(r.get("reviews") or 0) > 0)} |')
W(f'| Дубли title (страниц с неуникальным title) | {sum(c for t, c in title_count.items() if c > 1)} |')
W(f'| Изображения без alt | {img_no_alt} из {img_total} |')
W(f'| Сервер | nginx Beget, HTTP/2, gzip, PHP 7.3.33 |')
W('')
W('**Главные проблемы (по влиянию на трафик):**')
W('1. Нет склейки зеркал (http/www) и canonical на категориях → дубли.')
W('2. Большинство категорий без текста и описания, title вида «Antik бронза» — страницы не отвечают на коммерческие запросы.')
W('3. Шаблонные мета-теги товаров с «Москвой», «Werkelexpress», обрезанными описаниями, артикулом в H1.')
W('4. Дубли sitemap, устаревший lastmod, нет Clean-param, 404 на старых адресах.')
W('5. Слабые коммерческие факторы: нет реквизитов, отзывов, страниц возврата и гарантии; «О компании» не о магазине.')
W('6. Брендовый интент размыт между `/`, `/werkel` и `/werkel-official`.')
W('')

# 3 semantic core
W('## 3. Семантическое ядро')
W('')
tiers = collections.Counter(r['tier'] for r in rows)
intents = collections.Counter(r['intent'] for r in rows)
W(f'Всего ключей: **{len(rows)}** (' + ', '.join(f'{TIER_RANGE[t]} — {c}' for t, c in sorted(tiers.items(), key=lambda x: list(TIER_RANGE).index(x[0]))) + '). '
  'Интенты: ' + ', '.join(f'{k} — {v}' for k, v in intents.most_common()) + '. Частота — экспертная оценка диапазона (см. ограничения), гео — «Россия». '
  'Гео-ключи с названиями городов обслуживает одна страница (без создания поддоменов и дорвейных «городских» страниц, которые Яндекс считает нарушением): '
  'в тексте страницы и в description упоминается доставка по всей России.')
W('')
W('| № | Ключ | Частота | Кластер | Интент | Целевая страница |')
W('|---|---|---|---|---|---|')
for i, r in enumerate(rows, 1):
    W(f'| {i} | {esc(r["keyword"])} | {TIER_RANGE[r["tier"]]} | {esc(r["cluster"])} | {r["intent"]} | {esc(r["url"])} |')
W('')
W(f'Кроме этого, для каждой из {N_PROD} карточек в разделе 5 указаны 3–4 низкочастотных ключа (название модели, тип + цвет, артикул) — они не пересекаются с ключами категорий, так как содержат модель/артикул.')
W('')

# 4 site map
W('## 4. Карта сайта и распределение ключей')
W('')
W('Структура (H1 новой версии; в скобках — число закреплённых ключей ядра). Товары — плоские адреса, в структуре показаны по разделам.')
W('')
W('```')
order = [p for p in PAGES if PAGES[p]['kind'] in ('home', 'category', 'series', 'colour')]
order = ['/'] + sorted(p for p in order if p != '/')
for p in order:
    depth = 0 if p == '/' else p.count('/')
    kc = len(keys_by_path.get(p, []))
    ch = len(children.get(p, []))
    W('  ' * depth + f'{p}  — {PAGES[p]["h1"]}' + (f'  ({kc} ключ.)' if kc else '') + (f'  [{ch} тов.]' if ch else ''))
W('Информационные и служебные:')
for p in PAGES:
    if PAGES[p]['kind'] in ('info', 'service', 'filter'):
        W(f'  {p}  — {PAGES[p]["h1"]}' + ('  [noindex]' if PAGES[p]['kind'] == 'filter' or p in ('/werkel', '/werkel-official', '/manufacturers-ru') else ''))
W('Новые статьи блога:')
for c, p, k in SEM.INFO:
    W(f'  {p}  — {c.replace("Статья: ", "")}  ({len(k)} ключ.)')
W('```')
W('')
W('**Правила распределения (защита от каннибализации)**')
W('- Один ключ → одна страница. Общие запросы («розетки werkel») — разделы; уточнённые по типу («проходной выключатель werkel») — подразделы; серия и цвет («рамки werkel favorit черные») — страницы серий и цветов; модели и артикулы — карточки; «как/схема/какой выбрать» — статьи блога.')
W('- Бренд «werkel» и навигационные запросы — только главная; `/werkel` и `/werkel-official` выводятся из индекса.')
W('- Фильтр-страницы не получают ключей, пока закрыты (см. 6.6).')
W('')
# cannibalization check
kw_pages = collections.defaultdict(set)
for r in rows:
    kw_pages[r['keyword']].add(r['url'])
dup_kw = {k: v for k, v in kw_pages.items() if len(v) > 1}
all_titles = collections.Counter([d['title'] for d in PAGES.values()] + [d['title'] for d in prod_info.values()])
all_h1 = collections.Counter([d['h1'] for d in PAGES.values()] + [d['h1'] for d in prod_info.values()])
W('**Проверка каннибализации (автоматическая)**')
W(f'- Ключей, назначенных более чем одной странице: **{len(dup_kw)}**.')
W(f'- Неуникальных новых Title: **{sum(1 for c in all_titles.values() if c > 1)}**; неуникальных новых H1: **{sum(1 for c in all_h1.values() if c > 1)}** '
  '(одинаковые H1 возможны только у товаров с идентичным названием на сайте — для них Title различается артикулом).')
W('')
W('| Целевая страница | Ключей | Главный ключ (максимальная частота) |')
W('|---|---|---|')
for p in sorted(keys_by_path, key=lambda x: -len(keys_by_path[x])):
    ks = keys_by_path[p]
    main = sorted(ks, key=lambda k: list(TIER_RANGE).index(k['tier']))[0]['keyword']
    W(f'| {p} | {len(ks)} | {esc(main)} |')
W('')

# 5 pages
W('## 5. Описания страниц')
W('')
W(f'Порядок: главная → разделы → рамки и серии → цвета рамок → прочие разделы → служебные и фильтры → информационные → товары (по разделам). Даты и цены — на {AUDIT_DATE}.')
W('')
sections = [('5.1. Главная', ['home']), ('5.2. Разделы каталога', ['category']), ('5.3. Серии рамок', ['series']),
            ('5.4. Цвета рамок', ['colour']), ('5.5. Служебные страницы и фильтры', ['service', 'filter']),
            ('5.6. Информационные страницы', ['info'])]
for title, kinds in sections:
    W(f'### {title}')
    W('')
    for p, d in PAGES.items():
        if d['kind'] in kinds:
            doc.extend(page_block(p, d, '####'))
W('### 5.7. Карточки товаров')
W('')
W('Блоки сгруппированы по главной категории товара. Текст карточки собран из реальных характеристик товара (материал, цвет, ток, сечение, габариты, гарантия) и описывает назначение и подбор; при внедрении его можно дополнить фото в интерьере и комментариями специалиста.')
W('')
for parent in sorted(children, key=lambda x: (list(PAGES).index(x) if x in PAGES else 9999, x)):
    W(f'##### Раздел: {crumb_name(parent)} ({B + parent}) — {len(children[parent])} тов.')
    W('')
    for pp in sorted(children[parent], key=lambda x: prod_info[x]['h1']):
        doc.extend(product_block(pp))

# 6-10 static
redir_lines = '\n'.join(f'Redirect 301 {p} {B}{t}' for p, t in REDIRECT_TARGET.items())
redir_table = '| Старый адрес (404) | Куда 301 |\n|---|---|\n' + '\n'.join(f'| {p} | {B}{t} |' for p, t in REDIRECT_TARGET.items())
blog_table = '| Статья (URL) | Ключи | Ссылки на разделы |\n|---|---|---|\n'
BLOG_LINKS = {
    'prohodnoj': [RV + '/prohodnye_vyklyuchateli_werkel', RV + '/perekrestnye_vyklyuchateli'],
    'dvuhklavishnyj': [RV + '/dvuhklavishnye_vyklyuchateli_werkel', '/ramki_werkel'],
    'termoregulyator': ['/termoregulyatory_werkel', '/termoregulyatory_werkel/umnye_termoregulyatory_werkel'],
    'ramku': ['/ramki_werkel', '/ramki_werkel/ramki_favorit'],
    'razobrat': [R_R, RV],
    'retro': [NK, '/kabel_retro', NK + '/aksessuary_dlya_nakladnogo_montazha'],
    'vysota': [R_R, RV],
    'chej-brend': ['/', '/ramki_werkel'],
    'usb': [R_R],
}
for c, p, k in SEM.INFO:
    lk = next(v for kk, v in BLOG_LINKS.items() if kk in p)
    blog_table += f'| {c.replace("Статья: ", "")} (`{p}`) | {"; ".join(x for x, _ in k)} | {", ".join(lk)} |\n'
for lk in BLOG_LINKS.values():
    for x in lk:
        assert x in PAGES, x

tech = fill(CT.TECH, YW=CT.YW, GD=CT.GD, N_404=len(REAL_404), REDIRECT_TABLE=redir_table, ROBOTS=CT.ROBOTS,
            SM_TOTAL=SM_TOTAL, SM_UNIQUE=SM_UNIQUE, SM_RATIO=f'{SM_TOTAL / SM_UNIQUE:.1f}', SM_LMIN=min(LMS), SM_LMAX=max(LMS),
            N_PROD=N_PROD, N_CAT=N_CAT, N_FILTER=len(FILTER), N_EMPTY=len(empty_cats) + 1,
            HTACCESS=fill(CT.HTACCESS, REDIRECTS=redir_lines), IMG_NO_ALT=img_no_alt, IMG_TOTAL=img_total,
            N_GENERIC_BC=generic_bc)
W(tech)
W(fill(CT.EEAT, YW=CT.YW, GD=CT.GD, N_PROD=N_PROD, BLOG_TABLE=blog_table))
W('## 9. Источники и выводы')
W('')
W('Все адреса открыты 01.12.2026 (HTTP 200), цитаты сверены со страницами.')
W('')
W('| Источник | Страница | Вывод для barbax.ru |')
W('|---|---|---|')
for who, url, name, concl in CT.SOURCES:
    W(f'| {who} | [{name}]({url}) | {esc(concl)} |')
W('')
W(fill(CT.NEXT, N_404=len(REAL_404)))

# ------------------------------------------------------------------ QA numbers (filled by test_quality via pages.json)
qa_path = os.path.join(SRC, 'qa_report.md')
W('## 11. Приложение: контроль качества')
W('')
if os.path.exists(qa_path):
    W(open(qa_path, encoding='utf-8').read().strip())
else:
    W('Отчёт контроля качества ещё не сформирован (запустите `experiments/seo_audit/test_quality.py`).')
W('')

text = '\n'.join(doc) + '\n'
for bad in ('{FACTS}', '{N_', '{SM_', '{YW}', '{GD}', '{ROBOTS}', '{HTACCESS}', '{REDIRECT'):
    assert bad not in text, bad
with open(os.path.join(ROOT, 'SEO_PAGES_DESCRIPTIONS.md'), 'w', encoding='utf-8') as f:
    f.write(text)

# ------------------------------------------------------------------ exports
os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
with open(os.path.join(ROOT, 'data', 'semantic_core.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['keyword', 'frequency_tier', 'cluster', 'intent', 'target_url'])
    for r in rows:
        w.writerow([r['keyword'], TIER_RANGE[r['tier']], r['cluster'], r['intent'], r['url']])
with open(os.path.join(ROOT, 'data', 'meta_import.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['url', 'page_type', 'title', 'description', 'h1', 'canonical', 'robots'])
    for p, d in PAGES.items():
        noindex = d['kind'] == 'filter' or p in ('/werkel', '/werkel-official', '/manufacturers-ru')
        w.writerow([B + p, d['kind'], d['title'], '' if d.get('desc') in (None, '—') else d['desc'], d['h1'], B + p,
                    'noindex, follow' if noindex else 'index, follow'])
    for pp, d in prod_info.items():
        w.writerow([B + pp, 'product', d['title'], d['desc'], d['h1'], B + pp, 'index, follow'])
with open(os.path.join(ROOT, 'data', 'pages_audit.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['url', 'page_type', 'status', 'current_title', 'current_description', 'current_h1', 'canonical', 'robots',
                'text_len', 'problems'])
    for p, r in sorted(live.items()):
        kind = PAGES[p]['kind'] if p in PAGES else r.get('type')
        w.writerow([r['url'], kind, r.get('status'), r.get('title'), r.get('description'), '; '.join(r.get('h1') or []),
                    r.get('canonical'), r.get('robots'), r.get('desc_len'), '; '.join(problems(p, r, kind))])
    for r in sorted(errors_404, key=lambda x: x['url']):
        if path_of(r['url']) in REAL_404:
            w.writerow([r['url'], 'error', 404, '', '', '', '', '', 0, '404 — нужен 301 на ' + B + REDIRECT_TARGET[path_of(r['url'])]])

pages_json = []
for p, d in PAGES.items():
    pages_json.append(dict(url=B + p, kind=d['kind'], title=d['title'], desc=d.get('desc'), h1=d['h1'], text=d.get('text'),
                           faq=d.get('faq'), donor=live[p].get('desc_text') or ''))
for pp, d in prod_info.items():
    pages_json.append(dict(url=B + pp, kind='product', title=d['title'], desc=d['desc'], h1=d['h1'], text=d['text'],
                           faq=d['faq'], donor=products[pp].get('desc_text') or ''))
json.dump(pages_json, open(os.path.join(SRC, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('pages', len(PAGES), 'products', len(prod_info), 'doc bytes', len(text.encode('utf-8')))
