# -*- coding: utf-8 -*-
"""Length fitting for Title (60-70) and Description (150-160) required by issue #3.

Only truthful tails are used; every fact comes from https://barbax.ru/oplata_i_dostavka and /contacts
(checked 01.12.2026): delivery all over Russia, Moscow courier from 390 ₽, free delivery to the regions from 15 000 ₽
(to the carrier's terminal), pickup at ул. Люблинская, 141, online card payment, phone +7 (495) 532-30-66, help with
choosing a set (the shop's own promise on the home page).
"""
import itertools
import re

TITLE_MIN, TITLE_MAX = 60, 70
DESC_MIN, DESC_MAX = 150, 160

BRAND_SUFFIXES = (' — купить в Barbax', ' — интернет-магазин Barbax', ' | Barbax', ' — Barbax', ' в Barbax')
TITLE_MIDDLES = ('', ' с доставкой', ' — цены', ' — цены и наличие', ' с доставкой по России', ' — купить с доставкой по России',
                 ' — каталог и цены', ', цены и наличие', ' — цены, наличие и доставка')
TITLE_SUFFIXES = (' — купить в Barbax', ' | Barbax', ' — Barbax', ' — интернет-магазин Barbax', ' в Barbax', '')

DESC_TAILS = (
    ('Доставка по всей России.', r'по (всей )?росси'),
    ('По Москве — от 390 ₽.', r'390|по москве'),
    ('В регионы бесплатно от 15 000 ₽.', r'15 000|15000|бесплатн'),
    ('Самовывоз в Москве.', r'самовывоз'),
    ('Поможем подобрать комплект.', r'подбор|подобрать|поможем'),
    ('Оплата картой онлайн.', r'оплат'),
    ('Тел. +7 (495) 532-30-66.', r'532-30-66'),
)


def _clean(s):
    return re.sub(r'\s+', ' ', (s or '').replace(' ', ' ')).strip()


def _cut_words(s, limit):
    """Longest prefix of s (by whole words) not longer than limit, without dangling punctuation."""
    if len(s) <= limit:
        return s
    cut = s[:limit + 1]
    cut = cut[:cut.rfind(' ')] if ' ' in cut else cut[:limit]
    return re.sub(r'[\s,;:—–\-|(]+$', '', cut)


def fit_title(title, has_stock=True):
    """Return a title of 60-70 characters built from the original one."""
    t = _clean(title)
    if TITLE_MIN <= len(t) <= TITLE_MAX:
        return t
    base, own = t, ''
    for suf in BRAND_SUFFIXES:
        if t.endswith(suf):
            base, own = t[:-len(suf)], suf
            break
    suffixes = ((own,) if own else ()) + TITLE_SUFFIXES
    middles = TITLE_MIDDLES if has_stock else tuple(m for m in TITLE_MIDDLES if 'наличи' not in m)
    if len(t) > TITLE_MAX:
        for suf in suffixes:
            cand = _cut_words(base, TITLE_MAX - len(suf)) + suf
            if len(cand) >= TITLE_MIN:
                return cand
    for suf in suffixes:
        for mid in middles:
            if mid and re.search(r'доставк', base, re.I) and 'доставк' in mid:
                continue
            cand = base + mid + suf
            if TITLE_MIN <= len(cand) <= TITLE_MAX:
                return cand
    raise ValueError('cannot fit title: %r' % t)


def _sentences(s):
    return [x for x in re.split(r'(?<=[.!?])\s+', s) if x]


def fit_description(desc, has_stock=True):
    """Return a description of 150-160 characters: original sentences plus truthful tails."""
    d = _clean(desc)
    if DESC_MIN <= len(d) <= DESC_MAX:
        return d
    tails = [t for t, rx in DESC_TAILS if not re.search(rx, d, re.I)]
    bases = [d]
    sents = _sentences(d)
    for n in range(len(sents) - 1, 0, -1):
        bases.append(' '.join(sents[:n]))
    if len(d) > DESC_MAX:
        bases.append(_cut_words(d, DESC_MAX - 1).rstrip('.') + '.')
    for base in bases:
        if len(base) > DESC_MAX:
            continue
        if len(base) >= DESC_MIN:
            return base
        free = [t for t, rx in DESC_TAILS if t in tails and not re.search(rx, base, re.I)]
        for k in range(1, len(free) + 1):
            for combo in itertools.combinations(free, k):
                cand = base + ' ' + ' '.join(combo)
                if DESC_MIN <= len(cand) <= DESC_MAX:
                    return cand
    raise ValueError('cannot fit description: %r' % d)
