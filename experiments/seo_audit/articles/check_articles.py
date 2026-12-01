# -*- coding: utf-8 -*-
"""Validates experiments/seo_audit/articles/*.json (new information-page articles for issue #3).

Usage: python3 -I check_articles.py [file.json ...]   (default: every *.json next to this script)
Each file: {"path": "/slug", "title": "...", "meta_title": "...", "meta_description": "...", "h1": "...",
            "text": "markdown: paragraphs, ## H2, ### H3, - list items, [anchor](/internal-path)",
            "faq": [["question", "answer"], ...], "sources": ["https://...", ...]}
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = {l.split(' — ')[0].strip() for l in open(os.path.join(HERE, 'cat_list.txt'), encoding='utf-8')}
ARTICLE_PATHS = {'/kak-podklyuchit-prohodnoj-vyklyuchatel', '/kak-podklyuchit-dvuhklavishnyj-vyklyuchatel',
                 '/kak-podklyuchit-vyklyuchatel-i-rozetku-werkel', '/kak-vybrat-termoregulyator-dlya-teplogo-pola',
                 '/kak-vybrat-ramku-werkel', '/kak-razobrat-rozetku-werkel', '/retro-provodka-v-derevyannom-dome',
                 '/vysota-ustanovki-rozetok', '/werkel-chej-brend', '/kak-vybrat-usb-rozetku', '/kak-podklyuchit-dimmer',
                 '/kak-podklyuchit-datchik-dvizheniya', '/kak-podklyuchit-internet-rozetku-rj45'}
OTHER = {'/', '/oplata_i_dostavka', '/contacts', '/kabel_retro', '/specials'}


def plain(md):
    t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', md)
    t = re.sub(r'^(#+|-) ', '', t, flags=re.M)
    return re.sub(r'\s+', ' ', t).strip()


def check(path):
    a = json.load(open(path, encoding='utf-8'))
    err = []
    for k in ('path', 'title', 'meta_title', 'meta_description', 'h1', 'text', 'faq'):
        if not a.get(k):
            err.append('missing ' + k)
    if err:
        return err
    if a['path'] not in ARTICLE_PATHS:
        err.append('unknown path ' + a['path'])
    if len(a['title']) > 64:
        err.append('title > 64 (%d)' % len(a['title']))
    if not 60 <= len(a['meta_title']) <= 70:
        err.append('meta_title %d not in 60-70' % len(a['meta_title']))
    if not 150 <= len(a['meta_description']) <= 160:
        err.append('meta_description %d not in 150-160' % len(a['meta_description']))
    n = len(plain(a['text']))
    if not 2500 <= n <= 6000:
        err.append('text length %d not in 2500-6000' % n)
    if not re.search(r'^## ', a['text'], re.M):
        err.append('no H2')
    if re.search(r'^# ', a['text'], re.M):
        err.append('H1 inside text (h1 is separate)')
    if re.search(r'\[(заполнить|уточнить|todo)', a['text'], re.I):
        err.append('placeholder left')
    links = re.findall(r'\]\(([^)]+)\)', a['text'])
    for l in links:
        if l not in CATS and l not in ARTICLE_PATHS and l not in OTHER:
            err.append('unknown internal link ' + l)
    if len(links) < 3:
        err.append('less than 3 internal links')
    if not 3 <= len(a['faq']) <= 6 or any(len(x) != 2 or not x[0].endswith('?') for x in a['faq']):
        err.append('faq must be 3-6 [question?, answer] pairs')
    words = re.findall(r'[а-яёa-z0-9]+', plain(a['text']).lower())
    stems = {}
    for w in words:
        if len(w) > 3:
            stems[w[:6]] = stems.get(w[:6], 0) + 1
    top = max(stems.items(), key=lambda x: x[1])
    if top[1] / len(words) > 0.05:
        err.append('keyword density %.1f%% > 5%% (%s)' % (100 * top[1] / len(words), top[0]))
    return err


if __name__ == '__main__':
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(HERE, '*.json')))
    bad = 0
    for f in files:
        e = check(f)
        print(('FAIL ' if e else 'ok   ') + os.path.basename(f) + ('  ' + '; '.join(e) if e else ''))
        bad += bool(e)
    sys.exit(1 if bad else 0)
