# -*- coding: utf-8 -*-
"""Quality checks for the generated SEO texts (run after build_doc.py).

Usage:
    python3 -I test_quality.py /tmp/barbax_src/pages.json [/path/to/repo_root]

Checks (unittest): Title <= 70, Description <= 160, uniqueness of Title/Description/H1, text length
(categories >= 1500, products 500-1500 characters), keyword density (most frequent content word <= 5 %),
semantic core size (>= 300, one page per keyword) and 4-word shingle uniqueness against the texts that are
currently on the site. Also writes qa_report.md next to pages.json; build_doc.py embeds it as appendix 11.
"""
import collections
import csv
import json
import os
import re
import sys
import unittest

PAGES_JSON = sys.argv[1] if len(sys.argv) > 1 else '/tmp/barbax_src/pages.json'
ROOT = sys.argv[2] if len(sys.argv) > 2 else os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
P = json.load(open(PAGES_JSON, encoding='utf-8'))
CAT_KINDS = ('home', 'category', 'series', 'colour')

STOP = set('''и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от меня
еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был него до вас нибудь опять уж вам ведь там потом себя
ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда кто
этот того потому этого какой совсем ним здесь этом один почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при
наконец два об другой хоть после над больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо свою
этой перед иногда лучше чуть том нельзя такой им более всегда конечно всю между это также каждый которые который которая
которое если ещё её мм шт'''.split())


def plain(text):
    t = re.sub(r'^(#+|-) ', '', text or '', flags=re.M)
    return re.sub(r'\s+', ' ', t).strip()


def words(text):
    return re.findall(r'[a-zа-яё0-9]+', (text or '').lower())


def stem(w):
    return w[:6] if len(w) > 6 else w


def density(text):
    ws = [w for w in words(plain(text)) if w not in STOP and len(w) > 2 and not w.isdigit()]
    if not ws:
        return 0.0, ''
    c = collections.Counter(stem(w) for w in ws)
    top, n = c.most_common(1)[0]
    return n / len(words(plain(text))), top


def shingles(text, k=4):
    ws = [w for w in words(plain(text)) if w not in STOP]
    return {' '.join(ws[i:i + k]) for i in range(len(ws) - k + 1)}


DONOR = set()
for p in P:
    DONOR |= shingles(p.get('donor') or '')
# Product and category names (H1) legitimately repeat on the old and new pages (lists of models, links);
# they are not "borrowed text", so their shingles are excluded from the comparison.
NAMES = set()
for p in P:
    NAMES |= shingles(p.get('h1') or '')
DONOR -= NAMES


def uniq_vs_site(text):
    s = shingles(text)
    return 1 - len(s & DONOR) / len(s) if s else 1.0


def internal_uniq(kinds):
    """Share of a page's shingles that do not occur in any other page of the same kinds."""
    sets = {p['url']: shingles(p['text']) for p in P if p['kind'] in kinds and p.get('text')}
    cnt = collections.Counter()
    for s in sets.values():
        cnt.update(s)
    return {u: (sum(1 for x in s if cnt[x] == 1) / len(s) if s else 1.0) for u, s in sets.items()}


def pct(x):
    return f'{100 * x:.1f} %'


class Quality(unittest.TestCase):
    def test_title_length(self):
        bad = [(p['url'], len(p['title'])) for p in P if len(p['title']) > 70]
        self.assertEqual(bad, [])

    def test_description_length(self):
        bad = [(p['url'], len(p['desc'])) for p in P if p.get('desc') and p['desc'] != '—' and len(p['desc']) > 160]
        self.assertEqual(bad, [])

    def test_description_present_for_indexable(self):
        bad = [p['url'] for p in P if p['kind'] in CAT_KINDS + ('product', 'info') and not p.get('desc')]
        self.assertEqual(bad, [])

    def test_titles_unique(self):
        c = collections.Counter(p['title'] for p in P)
        self.assertEqual([t for t, n in c.items() if n > 1], [])

    def test_h1_unique_in_deploy_package(self):
        # pages_seo.csv is what the deploy writes; products sharing a name on the site get their SKU appended to H1
        import csv
        with open(os.path.join(ROOT, 'pages_seo.csv'), encoding='utf-8') as f:
            rows = [r for r in csv.DictReader(f)
                    if not r['robots'].startswith('noindex') and not r['action'].startswith('301')]
        self.assertGreater(len(rows), 1000)
        c = collections.Counter(r['h1'] for r in rows)
        self.assertEqual([t for t, n in c.items() if n > 1], [])
        self.assertEqual([r['url'] for r in rows if not r['h1'].strip()], [])

    def test_titles_fit_page_intent(self):
        # length padding must not add shopping words to non-commercial pages or repeat the shop name
        # (checked on pages_seo.csv: fit.fit_title pads short titles there)
        with open(os.path.join(ROOT, 'pages_seo.csv'), encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        bad = [(r['url'], r['title']) for r in rows
               if (r['page_type'] in ('info', 'article') and re.search(r'купить|с доставкой по России — Barbax', r['title']))
               or r['title'].count('Barbax') > 1]
        self.assertEqual(bad, [])

    def test_descriptions_unique(self):
        c = collections.Counter(p['desc'] for p in P if p.get('desc') and p['desc'] != '—')
        self.assertEqual([t for t, n in c.items() if n > 1], [])

    def test_category_text_length(self):
        bad = [(p['url'], len(plain(p['text']))) for p in P if p['kind'] in CAT_KINDS and len(plain(p['text'])) < 1500]
        self.assertEqual(bad, [])

    def test_product_text_length(self):
        bad = [(p['url'], len(plain(p['text']))) for p in P if p['kind'] == 'product' and not 500 <= len(plain(p['text'])) <= 1500]
        self.assertEqual(bad, [])

    def test_keyword_density(self):
        bad = []
        for p in P:
            if p.get('text') and len(words(plain(p['text']))) >= 60:
                d, w = density(p['text'])
                if d > 0.05:
                    bad.append((p['url'], w, round(d, 3)))
        self.assertEqual(bad, [])

    def test_uniqueness_vs_current_site(self):
        bad = [(p['url'], round(uniq_vs_site(p['text']), 2)) for p in P if p.get('text') and uniq_vs_site(p['text']) < 0.9]
        self.assertEqual(bad, [])

    def test_semantic_core(self):
        with open(os.path.join(ROOT, 'data', 'semantic_core.csv'), encoding='utf-8-sig') as f:
            rows = list(csv.DictReader(f, delimiter=';'))
        self.assertGreaterEqual(len(rows), 300)
        pages = collections.defaultdict(set)
        for r in rows:
            pages[r['keyword']].add(r['target_url'])
        self.assertEqual({k: v for k, v in pages.items() if len(v) > 1}, {})

    def test_no_city_doorways_and_no_moscow_only_promises(self):
        bad = [p['url'] for p in P if p['kind'] in ('product',) + CAT_KINDS and 'по москве' in (p.get('desc') or '').lower()
               and 'росси' not in (p.get('desc') or '').lower()]
        self.assertEqual(bad, [])


def report():
    L = ['Автоматические проверки — `experiments/seo_audit/test_quality.py` (запуск: `python3 -I test_quality.py pages.json .`). '
         'Уникальность измерена по 4-словным шинглам (без стоп-слов) относительно всех текстов, которые сейчас опубликованы на barbax.ru; '
         'проверку по всему интернету (text.ru, Advego, etxt) нужно выполнить перед публикацией — эти сервисы требуют регистрации/оплаты и не запускались.', '']
    L.append('| Тип страниц | Страниц | Длина текста, мин–медиана–макс | Title ≤ 70 | Description ≤ 160 | Макс. плотность слова | Уникальность к текущему сайту, мин / средняя | Внутренняя уникальность (к страницам того же типа), средняя |')
    L.append('|---|---|---|---|---|---|---|---|')
    groups = [('Главная и разделы', ('home', 'category')), ('Серии рамок', ('series',)), ('Цвета рамок', ('colour',)),
              ('Информационные', ('info',)), ('Товары', ('product',))]
    for name, kinds in groups:
        ps = [p for p in P if p['kind'] in kinds and p.get('text')]
        if not ps:
            continue
        lens = sorted(len(plain(p['text'])) for p in ps)
        dens = max(density(p['text'])[0] for p in ps if len(words(plain(p['text']))) >= 60) if ps else 0
        u = [uniq_vs_site(p['text']) for p in ps]
        iu = internal_uniq(kinds)
        L.append(f'| {name} | {len(ps)} | {lens[0]}–{lens[len(lens) // 2]}–{lens[-1]} | '
                 f'{sum(1 for p in ps if len(p["title"]) <= 70)}/{len(ps)} | '
                 f'{sum(1 for p in ps if p.get("desc") and len(p["desc"]) <= 160)}/{len(ps)} | {pct(dens)} | '
                 f'{pct(min(u))} / {pct(sum(u) / len(u))} | {pct(sum(iu.values()) / len(iu))} |')
    t = collections.Counter(p['title'] for p in P)
    d = collections.Counter(p['desc'] for p in P if p.get('desc') and p['desc'] != '—')
    L.append('')
    L.append(f'- Всего страниц с новыми мета-тегами: {len(P)}; повторяющихся Title — {sum(1 for n in t.values() if n > 1)}, повторяющихся Description — {sum(1 for n in d.values() if n > 1)}.')
    L.append('- Плотность — доля самой частой основы слова (6 первых букв, без стоп-слов) от всех слов текста; порог задачи — 3–5 %.')
    L.append('- Внутренняя уникальность товаров ниже, чем у разделов: карточки одного типа (например, 40 цветов одной рамки) различаются характеристиками, '
             'а общие абзацы о монтаже повторяются. Это допустимо для карточек-вариантов (canonical на себя, разные H1 и цены), но для '
             'топовых товаров рекомендуется дописать вручную 1–2 абзаца опыта: фото в интерьере, отзывы, нюансы монтажа (см. раздел 7).')
    return '\n'.join(L)


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(PAGES_JSON)), 'qa_report.md')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(report() + '\n')
    sys.argv = sys.argv[:1]
    unittest.main(verbosity=2)
