#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Screenshots and H1 diagnostics of live barbax.ru pages (runs on a GitHub runner: the agent host cannot reach Beget).

    python3 experiments/live/snapshot.py OUT_DIR URL [URL ...]

For every URL: OUT_DIR/<slug>.png (full page, 1366 px or --width), OUT_DIR/<slug>.html and OUT_DIR/report.json with every <h1>:
text, ancestor chain, computed style, and the computed style of the same element rendered as <div class="h1 ...">
(Bootstrap 3 styles `.h1` like `h1`). With --demote a second screenshot <slug>.demoted.png shows the page with all H1
except the main heading turned into such divs, and the share of changed pixels is reported (needs Pillow).
--css FILE adds a stylesheet before the demoted screenshot and --class NAME sets the class of the replacement <div>
(preview of the real fix). report.json also lists every CSS rule of the first page whose selector mentions h1.
"""
import json
import os
import re
import sys

from playwright.sync_api import sync_playwright

PROPS = ['fontSize', 'fontWeight', 'fontFamily', 'lineHeight', 'color', 'textTransform', 'marginTop', 'marginBottom',
         'letterSpacing', 'display', 'textAlign', 'paddingTop', 'paddingBottom']
JS_INFO = """(props) => Array.from(document.querySelectorAll('h1')).map((h, i) => {
  const chain = []; let e = h.parentElement;
  while (e && chain.length < 8) { chain.push(e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') +
    (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).join('.') : '')); e = e.parentElement; }
  const cs = getComputedStyle(h); const st = {}; props.forEach(p => st[p] = cs[p]);
  const d = document.createElement('div'); d.className = (h.className ? h.className + ' ' : '') + 'h1'; d.innerHTML = h.innerHTML;
  h.parentElement.insertBefore(d, h.nextSibling); const ds = getComputedStyle(d); const dst = {}; props.forEach(p => dst[p] = ds[p]);
  d.remove();
  const diff = props.filter(p => st[p] !== dst[p]);
  return {i, text: h.innerText.trim().slice(0, 80), cls: h.className, chain, style: st, div_diff: diff.map(p => [p, st[p], dst[p]])};
})"""
JS_RULES = """() => { const out = []; const walk = (rules, media) => { for (const r of rules) {
    if (r.cssRules && !r.selectorText) walk(r.cssRules, (media ? media + ' ' : '') + (r.conditionText || r.media && r.media.mediaText || ''));
    else if (r.selectorText && /(^|[^\\w-])h1\\b|\\.h1\\b/i.test(r.selectorText)) out.push((media ? '@media ' + media + ' ' : '') + r.cssText); } };
  for (const s of document.styleSheets) { try { walk(s.cssRules, s.media && s.media.mediaText || ''); } catch (e) { out.push('/* ' + s.href + ': ' + e + ' */'); } }
  return out; }"""
JS_DEMOTE = """([keep, css]) => { let n = 0; if (css) { const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st); } Array.from(document.querySelectorAll('h1')).forEach((h, i) => { if (i === keep) return;
  const d = document.createElement('div'); for (const a of h.attributes) d.setAttribute(a.name, a.value);
  d.className = (h.className ? h.className + ' ' : '') + CLS; d.innerHTML = h.innerHTML; h.replaceWith(d); n++; }); return n; }"""


def slug(url):
    return re.sub(r'[^a-z0-9]+', '_', url.split('://', 1)[-1].lower()).strip('_')[:80] or 'home'


def changed_share(a, b):
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return None
    x, y = Image.open(a).convert('RGB'), Image.open(b).convert('RGB')
    if x.size != y.size:
        return 'size %s -> %s' % (x.size, y.size)
    bbox = ImageChops.difference(x, y).getbbox()
    if not bbox:
        return 0.0
    diff = ImageChops.difference(x, y).convert('L').point(lambda v: 255 if v > 16 else 0)
    return round(sum(1 for v in diff.getdata() if v) / (x.size[0] * x.size[1]), 5)


def main():
    a = sys.argv[1:]
    demote = '--demote' in a
    css = ''
    if '--css' in a:  # CSS file added to the page before the demoted screenshot (preview of the real fix)
        k = a.index('--css')
        css = open(a[k + 1], encoding='utf-8').read()
        del a[k:k + 2]
    cls = 'h1'
    if '--class' in a:  # class of the replacement <div> (default: h1)
        k = a.index('--class')
        cls = a[k + 1]
        del a[k:k + 2]
    width = 1366
    if '--width' in a:  # viewport width, e.g. 412 for a phone
        k = a.index('--width')
        width = int(a[k + 1])
        del a[k:k + 2]
    a = [x for x in a if x != '--demote']
    out, urls = a[0], a[1:]
    os.makedirs(out, exist_ok=True)
    report = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': width, 'height': 900}, locale='ru-RU')
        for url in urls:
            s = slug(url) + ('' if width == 1366 else '_w%d' % width)
            pg.goto(url, wait_until='networkidle', timeout=90000)
            pg.wait_for_timeout(1500)
            pg.screenshot(path=os.path.join(out, s + '.png'), full_page=True)
            with open(os.path.join(out, s + '.html'), 'w', encoding='utf-8') as f:
                f.write(pg.content())
            info = pg.evaluate(JS_INFO, PROPS)
            item = {'url': url, 'title': pg.title(), 'h1': info}
            if not report:
                item['css_h1_rules'] = pg.evaluate(JS_RULES)
            if demote and len(info) > 1:
                main_i = next((h['i'] for h in info if not any('column' in c or 'module' in c or 'html' in c
                                                              for c in h['chain'])), 0)
                item['main_h1'] = main_i
                item['demoted'] = pg.evaluate(JS_DEMOTE.replace('CLS', json.dumps(cls)), [main_i, css])
                pg.wait_for_timeout(300)
                pg.screenshot(path=os.path.join(out, s + '.demoted.png'), full_page=True)
                item['changed_pixels_share'] = changed_share(os.path.join(out, s + '.png'),
                                                             os.path.join(out, s + '.demoted.png'))
            report.append(item)
            print('%s: %d H1%s' % (url, len(info), ', demoted %s, changed %s' % (item.get('demoted'),
                  item.get('changed_pixels_share')) if 'demoted' in item else ''), flush=True)
        b.close()
    with open(os.path.join(out, 'report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
