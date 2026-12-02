# -*- coding: utf-8 -*-
"""Writes the static part of the deploy package (issue #3):
    deploy/upload/robots.txt          — from content_tech.ROBOTS (issue #1 analysis, Yandex Clean-param)
    deploy/htaccess/barbax_seo.conf   — block merged into the site's .htaccess by deploy/deploy.py
    deploy/sql/01_events.sql          — registers the barbax_seo event handlers (no core files are changed)
Usage: python3 pages_seo.py && python3 deploy_files.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))

from content_tech import ROBOTS  # noqa: E402

# 404 addresses that are still linked (crawl 01.12.2026) -> live targets; same map as build_doc.REDIRECT_TARGET
R_V = '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel'
R_R = '/rozetki_i_vyklyuchateli/rozetki_werkel'
REDIRECTS = [
    ('/rozetki_i_vyklyuchateli/vyklyuchateli_werkel', R_V),
    ('/Viklucatel-werkel', R_V),
    ('/vyklyuchatel-werkel', R_V),
    ('/vyklyuchatel-werkel/sensornyy-vyklyuchatel-werkel', R_V + '/sensornyj_vyklyuchatel_werkel'),
    ('/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-wi-fi-modulem', R_R + '/tip-izdelija/wi-fi-rozetka'),
    ('/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniemplususb',
     R_R + '/tip-izdelija/rozetka-usb-tip-apluss/rozetka-s-zazemleniem-shtorkami-i-usb'),
    ('/rozetki-werkel-kupit/tip-mehanizma/dvojnaja-rozetka-s-zazemleniem', R_R + '/tip-izdelija/rozetka-dvojnaja-s-zazemleniem'),
    ('/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniem-i-usb',
     R_R + '/tip-izdelija/rozetka-usb-tip-apluss/rozetka-s-zazemleniem-shtorkami-i-usb'),
    ('/rozetki-werkel-kupit/tip-mehanizma/rozetka-s-zazemleniem-vlagozaschitnaja', R_R),
    ('/ramki/snabb', '/ramki_werkel/ramki_snabb'),
    ('/ramki/antik', '/ramki_werkel/ramki_antik'),
    ('/2023-03-31_21-07-57', '/'),
    # duplicates of the home page for the brand query (keywords_core.csv: "werkel" -> home page)
    ('/werkel', '/'),
    ('/werkel-official', '/'),
]

EVENTS = [
    ('catalog/view/common/header/before', 'extension/barbax/seo/header'),
    ('catalog/view/common/header/after', 'extension/barbax/seo/headerAfter'),
    ('catalog/view/information/contact/before', 'extension/barbax/seo/headingBefore'),
    ('catalog/view/product/special/before', 'extension/barbax/seo/headingBefore'),
    ('catalog/view/product/category/before', 'extension/barbax/seo/categoryBefore'),
    ('catalog/view/product/product/before', 'extension/barbax/seo/modulesBefore'),
    ('catalog/view/information/information/before', 'extension/barbax/seo/modulesBefore'),
    ('catalog/view/common/home/after', 'extension/barbax/seo/home'),
    ('catalog/view/product/category/after', 'extension/barbax/seo/category'),
    ('catalog/view/product/product/after', 'extension/barbax/seo/product'),
    ('catalog/view/information/information/after', 'extension/barbax/seo/information'),
    ('catalog/view/information/contact/after', 'extension/barbax/seo/contact'),
    # sitemap.xml: one <url> per address instead of one per category/brand (5 629 -> 1 231 on the 01.12.2026 crawl)
    ('catalog/controller/extension/feed/google_sitemap/after', 'extension/barbax/seo/sitemap'),
]

HTACCESS = '''# BEGIN barbax_seo (issue #3; managed by deploy/deploy.py — edit the source in experiments/seo_audit/deploy_files.py)
<IfModule mod_rewrite.c>
RewriteEngine On
# one mirror: https://barbax.ru without www (http:// and www. answered 200 without a redirect).
# Beget terminates TLS in nginx: check both HTTPS and X-Forwarded-Proto so the rule cannot loop.
RewriteCond %{{HTTP_HOST}} ^www\\. [NC]
RewriteRule ^ https://barbax.ru%{{REQUEST_URI}} [R=301,L]
RewriteCond %{{HTTPS}} !=on
RewriteCond %{{HTTP:X-Forwarded-Proto}} !=https
RewriteCond %{{HTTP:X-Forwarded-Ssl}} !=on
RewriteRule ^ https://barbax.ru%{{REQUEST_URI}} [R=301,L]
# 301 from addresses that return 404 but are still linked, and from brand duplicates of the home page
{rules}
</IfModule>
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/plain text/css text/xml application/xml application/javascript application/json image/svg+xml font/ttf
</IfModule>
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType image/jpeg "access plus 1 year"
  ExpiresByType image/png "access plus 1 year"
  ExpiresByType image/webp "access plus 1 year"
  ExpiresByType image/svg+xml "access plus 1 year"
  ExpiresByType font/woff2 "access plus 1 year"
  ExpiresByType text/css "access plus 1 year"
  ExpiresByType application/javascript "access plus 1 year"
</IfModule>
# END barbax_seo
'''


def rewrite_rule(src, dst):
    pattern = '^' + src.lstrip('/').replace('.', '\\.').replace('-', '\\-') + '/?$'
    return 'RewriteRule %s https://barbax.ru%s [R=301,L]' % (pattern, dst if dst != '/' else '/')


def main():
    up = os.path.join(REPO, 'deploy', 'upload')
    os.makedirs(up, exist_ok=True)
    with open(os.path.join(up, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(ROBOTS.rstrip() + '\n')
    os.makedirs(os.path.join(REPO, 'deploy', 'htaccess'), exist_ok=True)
    with open(os.path.join(REPO, 'deploy', 'htaccess', 'barbax_seo.conf'), 'w', encoding='utf-8') as f:
        f.write(HTACCESS.format(rules='\n'.join(rewrite_rule(s, d) for s, d in REDIRECTS)))
    values = ',\n'.join("('barbax_seo', '%s', '%s', 1, 0)" % (t, a) for t, a in EVENTS)
    with open(os.path.join(REPO, 'deploy', 'sql', '01_events.sql'), 'w', encoding='utf-8') as f:
        f.write('-- Registers the barbax_seo view events (deploy/upload/catalog/controller/extension/barbax/seo.php).\n'
                '-- Idempotent. Rollback: DELETE FROM oc_event WHERE code = \'barbax_seo\';\n'
                'DELETE FROM oc_event WHERE code = \'barbax_seo\';\n'
                'INSERT INTO oc_event (code, `trigger`, action, status, sort_order) VALUES\n' + values + ';\n')
    print('robots, htaccess (%d redirects), events (%d)' % (len(REDIRECTS), len(EVENTS)))


if __name__ == '__main__':
    main()
