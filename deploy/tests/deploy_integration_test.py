#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""End-to-end test of deploy/deploy.py + deploy/tools/barbax_db_tool.php without touching the real site.

Stands up locally: MySQL 5.7 in Docker (stock ocStore 3.0.3.7 schema + fixture rows for every SEO keyword of
deploy/sql), an FTP server (pyftpdlib) and the PHP built-in web server over a fake site directory. Then runs
`plan`, `deploy` (backup first), a second `deploy --skip-backup` (idempotency) and `rollback --db`, checking the
database, the files and the backup after every step. The tool's token protection is checked too.

Run:  python3 -m venv /tmp/v && /tmp/v/bin/pip install pyftpdlib
      /tmp/v/bin/python deploy/tests/deploy_integration_test.py /path/to/ocstore/upload/install/opencart.sql
"""
import glob
import hashlib
import html
import csv
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DEPLOY = os.path.dirname(HERE)
REPO = os.path.dirname(DEPLOY)
DB = 'barbax_test'
PW = secrets.token_hex(12)          # throw-away password of the throw-away container
FTP_PW = secrets.token_hex(12)
MARKER_HTML = ('<div class="htmlppm"><h1 class="htmlpp">Интернет-магазин электрики, розеток, выключателей,терморегуляторов '
               'и рамок werkel</h1><div class="htmlppt"><p>Старый текст &amp; «кавычки»</p></div></div>')

# number of event handlers in deploy/sql/01_events.sql (generated from deploy_files.EVENTS)
EVENTS = open(os.path.join(DEPLOY, 'sql', '01_events.sql'), encoding='utf-8').read().count("('barbax_seo', ")
fails = 0


def check(cond, name):
    global fails
    print(('ok   ' if cond else 'FAIL ') + name, flush=True)
    fails += not cond


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def oc_html(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def q(s):
    return "'" + s.replace('\\', '\\\\').replace("'", "\\'") + "'"


class MySQL:
    def __init__(self):
        self.name = 'barbax-seo-test-%s' % secrets.token_hex(4)
        self.port = free_port()
        subprocess.run(['docker', 'run', '-d', '--rm', '--name', self.name,
                        '-e', 'MYSQL_ROOT_PASSWORD=' + PW, '-e', 'MYSQL_DATABASE=' + DB,
                        '-p', '127.0.0.1:%d:3306' % self.port, 'mysql:5.7',
                        '--sql-mode=NO_ENGINE_SUBSTITUTION', '--character-set-server=utf8',
                        '--collation-server=utf8_general_ci', '--performance-schema=OFF', '--innodb-buffer-pool-size=64M'],
                       check=True, stdout=subprocess.DEVNULL)
        for _ in range(90):
            r = subprocess.run(['docker', 'exec', self.name, 'mysql', '-uroot', '-p' + PW, '-h127.0.0.1', '-e', 'SELECT 1', DB],
                               capture_output=True)
            if r.returncode == 0:
                return
            time.sleep(2)
        raise RuntimeError('MySQL did not start')

    def run(self, sql):
        r = subprocess.run(['docker', 'exec', '-i', self.name, 'mysql', '-uroot', '-p' + PW, '--default-character-set=utf8',
                            '-N', '-B', '-r', DB], input=sql.encode(), capture_output=True)
        if r.returncode:
            raise RuntimeError(r.stderr.decode()[-500:])
        return r.stdout.decode()

    def one(self, sql):
        return self.run(sql).strip()

    def stop(self):
        subprocess.run(['docker', 'rm', '-f', self.name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def fixtures(db):
    """A row (description + seo_url) for every keyword the SEO SQL updates, with 'old' meta, and the home module."""
    rows, n = [], 0
    for name in ('02_categories.sql', '03_products.sql', '04_information.sql'):
        text = open(os.path.join(DEPLOY, 'sql', name), encoding='utf-8').read()
        for entity, kw in re.findall(r"UPDATE oc_(\w+)_description d .*?WHERE u\.keyword = '([^']+)'", text, re.S):
            n += 1
            i = 100000 + n
            if entity == 'information':
                rows.append("INSERT INTO oc_information_description (information_id, language_id, title, description, meta_title, "
                            "meta_description, meta_keyword, meta_h1) VALUES (%d, 1, 'old', 'old', 'old', 'old', '', 'old');" % i)
            else:
                rows.append("INSERT INTO oc_%s_description (%s_id, language_id, name, description, meta_title, meta_description, "
                            "meta_keyword, meta_h1%s) VALUES (%d, 1, 'old', 'old', 'old', 'old', '', 'old'%s);"
                            % (entity, entity, ', tag' if entity == 'product' else '', i, ", ''" if entity == 'product' else ''))
            rows.append("INSERT INTO oc_seo_url (store_id, language_id, query, keyword) VALUES (0, 1, '%s_id=%d', %s);"
                        % (entity, i, q(kw)))
    setting = {'name': 'home text', 'module_description': {'1': {'title': '', 'description': oc_html(MARKER_HTML)}}, 'status': '1'}
    other = {'name': 'other', 'module_description': {'1': {'title': 'x', 'description': oc_html('<p>Другое</p>')}}, 'status': '1'}
    rows.append("INSERT INTO oc_module (name, code, setting) VALUES ('home text', 'html', %s), ('other', 'html', %s);"
                % (q(json.dumps(setting, ensure_ascii=False)), q(json.dumps(other, ensure_ascii=False))))
    db.run('\n'.join(rows))
    return n


def make_site(root, db):
    os.makedirs(os.path.join(root, 'catalog', 'controller'), exist_ok=True)
    os.makedirs(os.path.join(root, 'system', 'storage', 'cache'), exist_ok=True)
    os.makedirs(os.path.join(root, 'image', 'cache'), exist_ok=True)
    os.makedirs(os.path.join(root, 'image', 'catalog'), exist_ok=True)
    files = {
        'config.php': "<?php\ndefine('DB_HOSTNAME', '127.0.0.1');\ndefine('DB_USERNAME', 'root');\ndefine('DB_PASSWORD', '%s');\n"
                      "define('DB_DATABASE', '%s');\ndefine('DB_PORT', '%d');\ndefine('DB_PREFIX', 'oc_');\n"
                      "define('DIR_CACHE', __DIR__ . '/system/storage/cache/');\n" % (PW, DB, db.port),
        'index.php': "<?php echo '<html><head><title>test</title></head><body><h1>test</h1></body></html>';\n",
        'robots.txt': 'User-agent: *\nDisallow: /system\n',
        '.htaccess': 'Options +FollowSymlinks\nRewriteEngine On\nRewriteRule ^([^?]*) index.php?_route_=$1 [L,QSA]\n',
        'catalog/controller/startup.php': '<?php // stub\n',
        'system/storage/cache/cache.seo_pro.1': 'cached',
        'image/cache/thumb.jpg': 'regenerable',
        'image/catalog/logo.png': 'logo-bytes',
    }
    for rel, body in files.items():
        with open(os.path.join(root, rel), 'w', encoding='utf-8') as f:
            f.write(body)


def start_ftp(root):
    auth = DummyAuthorizer()
    auth.add_user('deploy', FTP_PW, root, perm='elradfmwMT')
    handler = type('H', (FTPHandler,), {'authorizer': auth, 'use_encoding': 'utf8', 'banner': 'test'})
    port = free_port()
    server = FTPServer(('127.0.0.1', port), handler)
    threading.Thread(target=server.serve_forever, kwargs={'timeout': 0.5}, daemon=True).start()
    return server, port


def run_deploy(env, *args):
    r = subprocess.run([sys.executable, os.path.join(DEPLOY, 'deploy.py')] + list(args), env=env, capture_output=True,
                       text=True, timeout=900)
    out = r.stdout + r.stderr
    print('---- deploy.py %s (exit %d)\n%s----' % (' '.join(args), r.returncode, out), flush=True)
    return r.returncode, out


def tool_request(site, name, token, action, body=b' '):
    req = urllib.request.Request('%s/%s?action=%s' % (site, name, action), data=body, method='POST',
                                 headers={'X-Barbax-Token': token} if token else {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def main(opencart_sql):
    work = tempfile.mkdtemp(prefix='barbax-deploy-test-')
    site_dir = os.path.join(work, 'site')
    db = MySQL()
    php = ftp = None
    try:
        # the stock file has '-----' comment lines that the mysql client rejects; the installer skips '--' lines too
        sql = '\n'.join(l for l in open(opencart_sql, encoding='utf-8').read().split('\n') if not l.startswith('--'))
        db.run(sql)
        n = fixtures(db)
        print('fixtures: %d SEO rows' % n)
        make_site(site_dir, db)
        ftp, ftp_port = start_ftp(site_dir)
        http_port = free_port()
        php = subprocess.Popen(['php', '-S', '127.0.0.1:%d' % http_port, '-t', site_dir], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
        time.sleep(1)
        site = 'http://127.0.0.1:%d' % http_port
        env = dict(os.environ, BARBAX_FTP_HOST='127.0.0.1', BARBAX_FTP_PORT=str(ftp_port), BARBAX_FTP_USER='deploy',
                   BARBAX_FTP_PASS=FTP_PW, BARBAX_SITE=site, BARBAX_BACKUP_DIR=os.path.join(work, 'backup'))

        rc, out = run_deploy(env, 'plan')
        check(rc == 0 and '03_products.sql: 1091 statements' in out, 'plan validates the package offline')

        rc, out = run_deploy(env, 'deploy')
        check(rc == 0, 'deploy exit code 0')
        check(FTP_PW not in out and PW not in out, 'no password in the deploy output')
        bdir = glob.glob(os.path.join(work, 'backup', '*'))[0]
        man = json.load(open(os.path.join(bdir, 'manifest.json')))
        check(man.get('complete') and 'config.php' in man['files'] and '.htaccess' in man['files'], 'backup manifest complete')
        check('image/cache/thumb.jpg' not in man['files'] and 'image/catalog/logo.png' in man['files'], 'backup skips only caches')
        dump = open(os.path.join(bdir, 'db.sql'), encoding='utf-8').read()
        check('CREATE TABLE `oc_product_description`' in dump and "'old'" in dump and man['db']['tables'] > 100, 'database dump')
        check(out.index('backup: database') < out.index('uploaded catalog/controller'), 'backup happens before any change')

        check(db.one("SELECT COUNT(*) FROM oc_event WHERE code = 'barbax_seo' AND status = 1") == str(EVENTS), '%d events registered' % EVENTS)
        check(db.one("SELECT COUNT(*) FROM oc_product_description WHERE product_id > 100000 AND meta_title = 'old'") == '0',
              'all product meta updated')
        check(db.one("SELECT COUNT(*) FROM oc_category_description WHERE category_id > 100000 AND meta_description = 'old'") == '0',
              'all category meta updated')
        rows = list(csv.DictReader(open(os.path.join(REPO, 'pages_seo.csv'), encoding='utf-8')))
        prod = next(r for r in rows if r['page_type'] == 'product')
        kw = prod['url'].rstrip('/').rsplit('/', 1)[-1]
        got = db.run("SELECT d.meta_title, d.meta_description, d.meta_h1 FROM oc_product_description d JOIN oc_seo_url u "
                     "ON u.query = CONCAT('product_id=', d.product_id) WHERE u.keyword = %s" % q(kw)).rstrip('\n').split('\t')
        check([html.unescape(x) for x in got] == [prod['title'], prod['description'], prod['h1']], 'product row equals pages_seo.csv')
        check(db.one("SELECT COUNT(*) FROM oc_information_description WHERE information_id > 100000 AND meta_title = 'old'") == '0',
              'information meta updated')
        arts = [r for r in rows if r['page_type'] == 'article']
        art_kw = ','.join(q(r['url'].rstrip('/').rsplit('/', 1)[-1]) for r in arts)
        art_sql = ("SELECT COUNT(DISTINCT i.information_id) FROM oc_seo_url u JOIN oc_information i ON u.query = "
                   "CONCAT('information_id=', i.information_id) JOIN oc_information_description d ON d.information_id = "
                   "i.information_id JOIN oc_information_to_store s ON s.information_id = i.information_id WHERE i.status = 1 "
                   "AND i.noindex = 1 AND u.keyword IN (%s)" % art_kw)
        if db.one(art_sql) != str(len(arts)):
            print(db.run("SELECT u.keyword, u.query, u.language_id, i.status, i.noindex FROM oc_seo_url u LEFT JOIN oc_information i "
                         "ON u.query = CONCAT('information_id=', i.information_id) WHERE u.keyword IN (%s)" % art_kw))
        check(len(arts) >= 13 and db.one(art_sql) == str(len(arts)), '%d blog articles created (indexable, with SEO URL)' % len(arts))
        rm = db.one("SELECT value FROM oc_setting WHERE `key` = 'barbax_seo_route_meta' AND serialized = 1")
        check('information/contact' in json.loads(rm), 'route meta setting (serialized JSON)')
        mod = json.loads(db.one("SELECT setting FROM oc_module WHERE name = 'home text'"))
        new_home = html.unescape(mod['module_description']['1']['description'])
        want_home = open(os.path.join(DEPLOY, 'content', 'home.html'), encoding='utf-8').read()
        if new_home != want_home:
            i = next((k for k in range(min(len(new_home), len(want_home))) if new_home[k] != want_home[k]), None)
            print('home differs at %s: %r / %r' % (i, new_home[(i or 0):(i or 0) + 80], want_home[(i or 0):(i or 0) + 80]))
        check(new_home == want_home, 'home module replaced')
        check(json.loads(db.one("SELECT setting FROM oc_module WHERE name = 'other'"))['module_description']['1']['title'] == 'x',
              'other modules untouched')

        check(open(os.path.join(site_dir, 'robots.txt')).read() == open(os.path.join(DEPLOY, 'upload', 'robots.txt')).read(),
              'robots.txt uploaded')
        ht = open(os.path.join(site_dir, '.htaccess')).read()
        check(ht.startswith('# BEGIN barbax_seo') and ht.count('# BEGIN barbax_seo') == 1 and 'index.php?_route_' in ht,
              '.htaccess block first, ocStore rules kept')
        check(os.path.exists(os.path.join(site_dir, 'catalog/controller/extension/barbax/seo.php')), 'seo.php uploaded')
        check(not os.path.exists(os.path.join(site_dir, 'system/storage/cache/cache.seo_pro.1')), 'cache cleared')
        check(not glob.glob(os.path.join(site_dir, 'barbax_db_tool_*.php')), 'DB tool removed after deploy')

        rc, out = run_deploy(env, 'deploy', '--skip-backup')
        check(rc == 0 and db.one("SELECT COUNT(*) FROM oc_event WHERE code = 'barbax_seo'") == str(EVENTS)
              and open(os.path.join(site_dir, '.htaccess')).read().count('# BEGIN barbax_seo') == 1, 'second deploy is idempotent')
        check(db.one("SELECT COUNT(*) FROM oc_seo_url WHERE keyword LIKE 'kak-%'") == db.one(
            "SELECT COUNT(DISTINCT keyword) FROM oc_seo_url WHERE keyword LIKE 'kak-%'"), 'no duplicated SEO URLs')
        check(db.one(art_sql) == str(len(arts)) and db.one("SELECT COUNT(*) FROM oc_seo_url WHERE keyword IN (%s)" % art_kw)
              == str(len(arts)), 'articles not duplicated by the second deploy')

        # token protection (a copy with a known token)
        token = secrets.token_hex(16)
        src = open(os.path.join(DEPLOY, 'tools', 'barbax_db_tool.php'), encoding='utf-8').read()
        open(os.path.join(site_dir, 't.php'), 'w').write(src.replace('__TOKEN_SHA256__', hashlib.sha256(token.encode()).hexdigest()))
        open(os.path.join(site_dir, 'p.php'), 'w').write(src)
        check(tool_request(site, 't.php', None, 'info')[0] == 403, 'no token -> 403')
        check(tool_request(site, 't.php', 'wrong', 'info')[0] == 403, 'wrong token -> 403')
        check(tool_request(site, 'p.php', '__TOKEN_SHA256__', 'info')[0] == 403, 'unconfigured copy refuses everything')
        st, res = tool_request(site, 't.php', token, 'select', b'DELETE FROM oc_event')
        check(st == 400, 'select refuses writes')
        st, res = tool_request(site, 't.php', token, 'sql', b"SELECT 1; SELEC broken;")
        check(st == 200 and res['ok'] is False and res['statements'] == 1, 'sql stops at the first error')
        os.remove(os.path.join(site_dir, 't.php'))
        os.remove(os.path.join(site_dir, 'p.php'))

        rc, out = run_deploy(env, 'rollback', '--db')
        check(rc == 0, 'rollback exit code 0')
        check(db.one("SELECT COUNT(*) FROM oc_event WHERE code = 'barbax_seo'") == '0', 'rollback: events removed')
        check(db.one("SELECT COUNT(*) FROM oc_product_description WHERE product_id > 100000 AND meta_title <> 'old'") == '0',
              'rollback: product meta restored from the dump')
        mod = json.loads(db.one("SELECT setting FROM oc_module WHERE name = 'home text'"))
        check(html.unescape(mod['module_description']['1']['description']) == MARKER_HTML, 'rollback: home module restored')
        check(open(os.path.join(site_dir, 'robots.txt')).read() == 'User-agent: *\nDisallow: /system\n', 'rollback: robots.txt')
        check('barbax_seo' not in open(os.path.join(site_dir, '.htaccess')).read(), 'rollback: .htaccess')
        check(not os.path.exists(os.path.join(site_dir, 'catalog/controller/extension/barbax/seo.php')), 'rollback: seo.php removed')
    finally:
        if php:
            php.kill()
        if ftp:
            ftp.close_all()
        db.stop()
        shutil.rmtree(work, ignore_errors=True)
    print('all checks passed' if not fails else '%d check(s) failed' % fails)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/ocstore_src/oc/upload/install/opencart.sql'))
