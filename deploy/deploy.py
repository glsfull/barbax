#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deploys the barbax.ru SEO package (issue #3) over FTP. The full backup always comes first.

Credentials come only from the environment (never from arguments, never printed):
    BARBAX_FTP_HOST, BARBAX_FTP_USER, BARBAX_FTP_PASS   FTP account of the site (Beget)
    BARBAX_FTP_ROOT   optional: site root on the FTP (auto: the directory that has config.php and index.php)
    BARBAX_SITE       optional: site URL, default https://barbax.ru
    BARBAX_FTP_TLS=1  optional: use FTPS
    BARBAX_BACKUP_DIR optional: backup root, default <repo>/backup (git-ignored)

Commands:
    python3 deploy/deploy.py plan                 offline: validate the package, print every step (dry run)
    python3 deploy/deploy.py check                log in, find the site root, read DB info (no changes)
    python3 deploy/deploy.py backup               files + database -> backup/YYYY-MM-DD/ (with manifest.json)
    python3 deploy/deploy.py deploy [--dry-run]   backup, then: seo.php, SQL 01-06, home text, robots.txt,
                                                  .htaccess block (auto-revert on HTTP 500), cache, verify
    python3 deploy/deploy.py verify               HTTP checks of the live site against pages_seo.csv
    python3 deploy/deploy.py rollback [--db] [--from YYYY-MM-DD]
                                                  restore robots.txt, drop our .htaccess block, remove seo.php and
                                                  the events; --db also loads the database dump. Default backup:
                                                  the oldest one in backup/ (made before the first deploy)
Backups exclude image/cache and system/storage/cache (regenerated automatically) unless --include-cache is given.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import datetime
import ftplib
import hashlib
import html
import io
import json
import os
import posixpath
import re
import secrets
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SQL_FILES = ['01_events.sql', '02_categories.sql', '03_products.sql', '04_information.sql', '05_articles.sql',
             '06_settings.sql']
UPLOADS = [('upload/catalog/controller/extension/barbax/seo.php', 'catalog/controller/extension/barbax/seo.php')]
HOME_MARKER = 'Интернет-магазин электрики, розеток'
HT_BEGIN, HT_END = '# BEGIN barbax_seo', '# END barbax_seo'
CACHE_DIRS = ('image/cache', 'system/storage/cache', 'system/storage/modification')
CHUNK = 400000
UA = 'barbax-seo-deploy/1.0'
BACKUP_ROOT = os.environ.get('BARBAX_BACKUP_DIR') or os.path.join(REPO, 'backup')


def log(msg):
    print(time.strftime('%H:%M:%S ') + msg, flush=True)


def env(name, default=None, required=False):
    v = os.environ.get(name, default)
    if required and not v:
        sys.exit('missing environment variable %s' % name)
    return v


# ---------------------------------------------------------------- SQL helpers (also used by the tests)

def split_sql(sql):
    """Statements of an SQL text; quotes, backslash escapes and comments are respected."""
    out, cur, q, i, n = [], [], '', 0, len(sql)
    while i < n:
        c = sql[i]
        if q:
            cur.append(c)
            if c == '\\' and q != '`' and i + 1 < n:
                i += 1
                cur.append(sql[i])
            elif c == q:
                q = ''
        elif c in '\'"`':
            q = c
            cur.append(c)
        elif sql.startswith('-- ', i) or c == '#':
            j = sql.find('\n', i)
            i = n if j < 0 else j
            cur.append('\n')
        elif sql.startswith('/*', i):
            j = sql.find('*/', i + 2)
            i = n if j < 0 else j + 1
        elif c == ';':
            s = ''.join(cur).strip()
            if s:
                out.append(s)
            cur = []
        else:
            cur.append(c)
        i += 1
    s = ''.join(cur).strip()
    if s:
        out.append(s)
    return out


def sql_chunks(text, limit=CHUNK):
    """Chunks of whole statements, executed in order. Each chunk runs in a new database connection, so the leading
    session statements of the file (SET NAMES, SET @lang, ...) are repeated in every chunk. Later SET statements
    (SET @iid := ... in 05_articles.sql) are NOT moved: such a SET stays in one chunk together with the statements
    that follow it and use the variable (a chunk boundary is only placed before the next block)."""
    def is_set(s):
        return re.match(r'SET\s', s, re.I) is not None

    def starts_block(s):
        """SET @x := <expression without @x> starts a new block; SET @x := IFNULL(@x, ...) continues the current one."""
        m = re.match(r'SET\s+(@\w+)\s*:?=(.*)$', s, re.I | re.S)
        return m is not None and not re.search(re.escape(m.group(1)) + r'(?!\w)', m.group(2))

    def var(s):
        m = re.match(r'SET\s+(@\w+)', s, re.I)
        return m.group(1) if m else None

    stmts = split_sql(text)
    # the preamble: leading SET NAMES / SET @x where @x is assigned only once in the file (@lang);
    # a variable assigned again later (@iid, one per article) belongs to its block
    assigned = {}
    for s in stmts:
        if var(s):
            assigned[var(s)] = assigned.get(var(s), 0) + 1
    n = 0
    while n < len(stmts) and is_set(stmts[n]) and assigned.get(var(stmts[n]), 1) == 1:
        n += 1
    head, body = stmts[:n], stmts[n:]
    groups = []
    for i, s in enumerate(body):
        # a new group starts at a fresh variable assignment, or anywhere inside plain UPDATE streams
        if not groups or (starts_block(s) and not is_set(body[i - 1])) or not any(is_set(x) for x in groups[-1]):
            groups.append([s])
        else:
            groups[-1].append(s)
    chunks, cur, size = [], [], 0
    for g in groups:
        g_size = sum(len(s.encode()) for s in g)
        if cur and size + g_size > limit:
            chunks.append(cur)
            cur, size = [], 0
        cur.extend(g)
        size += g_size
    if cur:
        chunks.append(cur)
    return [';\n'.join(head + c) + ';\n' for c in chunks]


def merge_htaccess(current, block):
    """Our block goes first (before the ocStore rewrite rules); an older copy of it is replaced."""
    current = re.sub(r'\n?' + re.escape(HT_BEGIN) + r'.*?' + re.escape(HT_END) + r'[^\n]*\n?', '\n', current,
                     flags=re.S).lstrip('\n')
    return block.rstrip('\n') + '\n\n' + current


# ---------------------------------------------------------------- FTP

class Site:
    def __init__(self):
        host = env('BARBAX_FTP_HOST', required=True)
        cls = ftplib.FTP_TLS if env('BARBAX_FTP_TLS') == '1' else ftplib.FTP
        self.ftp = cls(timeout=60)
        self.ftp.connect(host, int(env('BARBAX_FTP_PORT', '21')))
        try:
            self.ftp.login(env('BARBAX_FTP_USER', required=True), env('BARBAX_FTP_PASS', required=True))
        except ftplib.error_perm as e:
            sys.exit('FTP login failed: %s (check the account in the Beget panel: FTP -> accounts)' % str(e)[:3])
        if cls is ftplib.FTP_TLS:
            self.ftp.prot_p()
        self.ftp.encoding = 'utf-8'
        self.root = env('BARBAX_FTP_ROOT') or self.find_root()
        self.site = env('BARBAX_SITE', 'https://barbax.ru').rstrip('/')
        self.tool_name = None
        self.token = None
        log('FTP ok, site root: %s' % self.root)

    def reconnect(self):
        self.ftp.close()
        self.__init__()

    def listdir(self, path):
        """[(name, is_dir, size)]; MLSD with a LIST fallback."""
        try:
            return [(n, f.get('type') == 'dir', int(f.get('size', 0) or 0))
                    for n, f in self.ftp.mlsd(path, facts=['type', 'size']) if n not in ('.', '..') and f.get('type') in ('dir', 'file')]
        except ftplib.error_perm:
            lines = []
            self.ftp.retrlines('LIST -a ' + path, lines.append)
            out = []
            for l in lines:
                p = l.split(None, 8)
                if len(p) < 9 or p[8] in ('.', '..') or p[0][0] == 'l':
                    continue
                out.append((p[8], p[0][0] == 'd', int(p[4])))
            return out

    def find_root(self):
        cands = ['', 'public_html', 'barbax.ru/public_html', 'www', 'htdocs']
        try:
            for name, is_dir, _ in self.listdir(''):
                if is_dir and '.' in name:
                    cands.append(name + '/public_html')
        except ftplib.all_errors:
            pass
        for c in cands:
            try:
                names = {n for n, _, _ in self.listdir(c or '.')}
            except ftplib.all_errors:
                continue
            if {'config.php', 'index.php', 'catalog', 'system'} <= names:
                return c
        sys.exit('site root not found; set BARBAX_FTP_ROOT')

    def path(self, rel):
        return posixpath.join(self.root, rel) if self.root else rel

    def get(self, rel):
        buf = io.BytesIO()
        self.ftp.retrbinary('RETR ' + self.path(rel), buf.write)
        return buf.getvalue()

    def exists(self, rel):
        d, n = posixpath.split(rel)
        try:
            return n in {x for x, _, _ in self.listdir(self.path(d) or '.')}
        except ftplib.error_perm:
            return False

    def put(self, rel, data):
        d = posixpath.dirname(rel)
        if d:
            self.mkdirs(d)
        self.ftp.storbinary('STOR ' + self.path(rel), io.BytesIO(data))

    def mkdirs(self, rel):
        cur = ''
        for part in rel.split('/'):
            cur = posixpath.join(cur, part)
            try:
                self.ftp.mkd(self.path(cur))
            except ftplib.error_perm:
                pass

    def delete(self, rel):
        try:
            self.ftp.delete(self.path(rel))
            return True
        except ftplib.error_perm:
            return False

    def walk(self, rel='', include_cache=False):
        for name, is_dir, size in self.listdir(self.path(rel) or '.'):
            p = posixpath.join(rel, name)
            if is_dir:
                if not include_cache and p in CACHE_DIRS:
                    continue
                yield from self.walk(p, include_cache)
            else:
                yield p, size

    # ------------------------------------------------------------ DB tool over HTTPS

    def tool_install(self):
        # a run killed from outside (e.g. a CI time-out) cannot reach tool_remove(): delete such leftovers first
        for name, is_dir, _ in self.listdir(self.root or '.'):
            if not is_dir and re.fullmatch(r'barbax_db_tool_[0-9a-f]{16}\.php', name):
                self.delete(name)
                log('removed a DB tool left by an interrupted run')
        self.token = secrets.token_hex(32)
        self.tool_name = 'barbax_db_tool_%s.php' % secrets.token_hex(8)
        src = open(os.path.join(HERE, 'tools', 'barbax_db_tool.php'), encoding='utf-8').read()
        src = src.replace('__TOKEN_SHA256__', hashlib.sha256(self.token.encode()).hexdigest())
        self.put(self.tool_name, src.encode())
        info = self.tool('info')
        log('DB tool ok: PHP %s, MySQL %s, prefix %s, %s tables, max_allowed_packet %s'
            % (info['php'], info['mysql'], info['prefix'], info['tables'], info['max_allowed_packet']))
        return info

    def tool_remove(self):
        if self.tool_name:
            self.delete(self.tool_name)
            log('DB tool removed from the server')
            self.tool_name = None

    def tool(self, action, body=b'', raw=False, timeout=600, **params):
        q = urllib.parse.urlencode(dict(action=action, **params))
        req = urllib.request.Request('%s/%s?%s' % (self.site, self.tool_name, q), data=body or b' ', method='POST',
                                     headers={'X-Barbax-Token': self.token, 'User-Agent': UA,
                                              'Content-Type': 'application/octet-stream'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
        if raw:
            return data
        res = json.loads(data.decode('utf-8'))
        if not res.get('ok'):
            raise RuntimeError('%s failed: %s' % (action, res.get('error')))
        return res


# ---------------------------------------------------------------- HTTP checks

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def http(url, follow=True, timeout=30):
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode('utf-8', 'replace')
    except (urllib.error.URLError, socket.timeout, ConnectionError) as e:
        return 0, None, str(e)


def page_meta(text):
    def one(rx):
        m = re.search(rx, text, re.S | re.I)
        return html.unescape(re.sub(r'\s+', ' ', m.group(1)).strip()) if m else None
    return {'title': one(r'<title>(.*?)</title>'),
            'description': one(r'<meta name="description" content="([^"]*)"'),
            'canonical': one(r'<link href="([^"]+)" rel="canonical"') or one(r'<link rel="canonical" href="([^"]+)"'),
            'h1': [html.unescape(re.sub(r'<[^>]+>|\s+', ' ', x)).strip() for x in re.findall(r'<h1[^>]*>(.*?)</h1>', text, re.S)],
            'robots': one(r'<meta name="robots" content="([^"]*)"'),
            'jsonld': len(re.findall(r'application/ld\+json', text))}


LIVE_PRICE = re.compile(r'Цена [\d\u00a0\u202f ]+ ₽, [^.]*\.\s*')


def same_description(live, planned):
    """seo.php refreshes "Цена N ₽, <stock>." in product descriptions from the product card, so that phrase
    may legitimately differ from pages_seo.csv (and disappears when the price is 0 or hidden)."""
    if live is None or planned is None:
        return live == planned
    norm = lambda s: re.sub(r'\s+', ' ', LIVE_PRICE.sub('', s)).strip()
    return norm(live) == norm(planned)


def check_page(site, r):
    """(url, [errors]) for one row of pages_seo.csv against the live page."""
    url = re.sub(r'^https?://[^/]+', site, r['url'])
    st, _, text = http(url)
    if st == 0:
        time.sleep(2)
        st, _, text = http(url)
    m = page_meta(text)
    errs = []
    if st != 200:
        errs.append('status %s' % st)
    if m['title'] != r['title']:
        errs.append('title %r' % m['title'])
    if not same_description(m['description'], r['description']):
        errs.append('description %r' % m['description'])
    if len(m['h1']) != 1:
        errs.append('%d H1' % len(m['h1']))
    if not m['canonical']:
        errs.append('no canonical')
    return url, errs


def verify(site, sample=40, every=False):
    """Key pages (or every page of pages_seo.csv with every=True) + redirects, robots.txt, sitemap.xml."""
    rows = list(csv.DictReader(open(os.path.join(REPO, 'pages_seo.csv'), encoding='utf-8')))
    if every:
        key = rows
    else:
        key = [r for r in rows if r['page_type'] not in ('product', 'colour')][:sample]
        key += [r for r in rows if r['page_type'] in ('product', 'colour')][::max(1, len(rows) // sample)][:sample // 2]
    key = [r for r in key if r['title'] and 'noindex' not in r['robots'] and not r['action'].startswith('301')]
    bad = 0
    with ThreadPoolExecutor(max_workers=6 if every else 1) as pool:
        for url, errs in pool.map(lambda r: check_page(site, r), key):
            bad += bool(errs)
            if errs or not every:
                log(('FAIL ' if errs else 'ok   ') + url + ('  ' + '; '.join(errs) if errs else ''))
    if every:
        log('pages: %d checked, %d with problems' % (len(key), bad))
    checks = [(site.replace('https://', 'http://') + '/', 301), (site.replace('://', '://www.') + '/', 301),
              (site + '/werkel', 301), (site + '/ramki/snabb', 301), (site + '/robots.txt', 200)]
    for url, want in checks:
        st, h, _ = http(url, follow=False)
        ok = st == want
        bad += not ok
        log(('ok   ' if ok else 'FAIL ') + '%s -> %s %s' % (url, st, h.get('Location', '') if h else ''))
    st, _, text = http(site + '/robots.txt')
    want = open(os.path.join(HERE, 'upload', 'robots.txt'), encoding='utf-8').read().strip()
    ok = text.strip() == want
    bad += not ok
    log(('ok   ' if ok else 'FAIL ') + 'robots.txt matches deploy/upload/robots.txt')
    st, _, text = http(site + '/sitemap.xml', timeout=120)
    locs = re.findall(r'<loc>\s*(.*?)\s*</loc>', re.sub(r'<image:image>.*?</image:image>', '', text, flags=re.S))
    ok = st == 200 and locs and len(locs) == len(set(locs)) and not any('route=' in u for u in locs)
    bad += not ok
    log(('ok   ' if ok else 'FAIL ') + 'sitemap.xml: status %s, %d <url>, %d unique, no index.php?route=' % (st, len(locs), len(set(locs))))
    return bad


# ---------------------------------------------------------------- steps

def backup_dir():
    d = os.path.join(BACKUP_ROOT, datetime.date.today().isoformat())
    os.makedirs(d, exist_ok=True)
    return d


def essential_files(site):
    """Only the files deploy/rollback change (robots.txt, .htaccess, seo.php if present) with their sizes."""
    out = []
    for rel in ['robots.txt', '.htaccess'] + [dst for _, dst in UPLOADS]:
        d, n = posixpath.split(rel)
        try:
            sizes = {x: size for x, is_dir, size in site.listdir(site.path(d) or '.') if not is_dir}
        except ftplib.error_perm:
            continue
        if n in sizes:
            out.append((rel, sizes[n]))
    return out


def do_backup(site, include_cache=False, essential=False):
    """Full copy of the site files (minus caches) + DB dump; essential=True: only the files the deploy changes + DB."""
    d = backup_dir()
    files_dir = os.path.join(d, 'files')
    manifest = {'site': site.site, 'started': datetime.datetime.now().isoformat(timespec='seconds'), 'files': {},
                'scope': 'essential' if essential else 'full'}
    n = total = 0
    for rel, size in (essential_files(site) if essential else site.walk(include_cache=include_cache)):
        local = os.path.join(files_dir, *rel.split('/'))
        if not (os.path.exists(local) and os.path.getsize(local) == size):
            os.makedirs(os.path.dirname(local), exist_ok=True)
            for attempt in range(3):
                try:
                    with open(local + '.part', 'wb') as f:
                        site.ftp.retrbinary('RETR ' + site.path(rel), f.write)
                    os.replace(local + '.part', local)
                    break
                except (ftplib.error_temp, socket.timeout, ConnectionError, EOFError):
                    site.reconnect()
            else:
                sys.exit('backup failed on %s; nothing was changed on the site' % rel)
        got = os.path.getsize(local)
        if got != size:
            sys.exit('size mismatch for %s (%d != %d); nothing was changed on the site' % (rel, got, size))
        manifest['files'][rel] = size
        n += 1
        total += size
        if n % 500 == 0:
            log('backup: %d files, %.1f MB' % (n, total / 1e6))
    log('backup: %d files, %.1f MB in %s' % (n, total / 1e6, files_dir))
    dump = site.tool('dump', raw=True, timeout=1800)
    if not dump.rstrip().endswith(b'tables)'):
        sys.exit('database dump is incomplete; nothing was changed on the site')
    with open(os.path.join(d, 'db.sql'), 'wb') as f:
        f.write(dump)
    manifest['db'] = {'bytes': len(dump), 'sha256': hashlib.sha256(dump).hexdigest(),
                      'tables': int(re.search(rb'\((\d+) tables\)', dump[-200:]).group(1))}
    manifest['finished'] = datetime.datetime.now().isoformat(timespec='seconds')
    manifest['complete'] = True
    json.dump(manifest, open(os.path.join(d, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
    log('backup: database %.1f MB, %d tables -> %s' % (len(dump) / 1e6, manifest['db']['tables'], d))
    return d


def apply_sql(site, dry=False):
    for name in SQL_FILES:
        text = open(os.path.join(HERE, 'sql', name), encoding='utf-8').read()
        chunks = sql_chunks(text)
        if dry:
            log('would apply %s: %d statements in %d request(s)' % (name, len(split_sql(text)), len(chunks)))
            continue
        aff = 0
        for c in chunks:
            aff += site.tool('sql', c.encode('utf-8'))['affected']
        log('applied %s: %d chunk(s), %d row(s) changed' % (name, len(chunks), aff))


def plan():
    """Offline validation of the package: what deploy would do, without any connection."""
    errs = 0
    for name in SQL_FILES:
        text = open(os.path.join(HERE, 'sql', name), encoding='utf-8').read()
        st = split_sql(text)
        log('%s: %d statements, %d chunk(s)' % (name, len(st), len(sql_chunks(text))))
    for src, dst in UPLOADS:
        log('upload %s -> %s (%d bytes)' % (src, dst, os.path.getsize(os.path.join(HERE, src))))
    home = open(os.path.join(HERE, 'content', 'home.html'), encoding='utf-8').read()
    log('home module: replace the module containing %r with content/home.html (%d chars, %d H1)'
        % (HOME_MARKER, len(home), home.count('<h1')))
    errs += home.count('<h1') != 1
    block = open(os.path.join(HERE, 'htaccess', 'barbax_seo.conf'), encoding='utf-8').read()
    log('.htaccess: prepend block with %d 301 rules (mirrors + old URLs) (auto-revert if the home page stops answering 200)'
        % block.count('[R=301,L]'))
    log('robots.txt: %d lines' % len(open(os.path.join(HERE, 'upload', 'robots.txt'), encoding='utf-8').read().splitlines()))
    return errs


def deploy(site, args):
    if not args.skip_backup:
        do_backup(site, args.include_cache, args.essential)
    else:
        d = backup_dir()
        m = os.path.join(d, 'manifest.json')
        if not (os.path.exists(m) and json.load(open(m)).get('complete')):
            sys.exit('--skip-backup needs a complete backup of today in %s' % d)
    d = backup_dir()
    dry = args.dry_run
    # 1. event handler file (no core files are changed)
    for src, dst in UPLOADS:
        if dry:
            log('would upload %s' % dst)
        else:
            site.put(dst, open(os.path.join(HERE, src), 'rb').read())
            log('uploaded %s' % dst)
    # 2. database
    apply_sql(site, dry)
    home = open(os.path.join(HERE, 'content', 'home.html'), encoding='utf-8').read()
    try:
        res = site.tool('home', home.encode('utf-8'), marker=HOME_MARKER, dry='1' if dry else '')
    except RuntimeError:
        # already deployed: the module now holds our H1, writing the same content again keeps it idempotent
        new_h1 = html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>', home, re.S).group(1))
        res = site.tool('home', home.encode('utf-8'), marker=new_h1, dry='1' if dry else '')
    log('home module %s: %s' % ('found' if dry else 'replaced', res['modules']))
    # 3. robots.txt
    robots = open(os.path.join(HERE, 'upload', 'robots.txt'), 'rb').read()
    if dry:
        log('would replace robots.txt')
    else:
        site.put('robots.txt', robots)
        log('robots.txt replaced (the old one is in %s/files/robots.txt)' % d)
    # 4. .htaccess with automatic revert
    old = site.get('.htaccess').decode('utf-8')
    new = merge_htaccess(old, open(os.path.join(HERE, 'htaccess', 'barbax_seo.conf'), encoding='utf-8').read())
    if dry:
        log('would write .htaccess (%d -> %d bytes)' % (len(old), len(new)))
    else:
        before = os.path.join(d, 'htaccess.before')
        if not os.path.exists(before):  # keep the copy from the first run of the day
            with open(before, 'w', encoding='utf-8') as f:
                f.write(old)
        site.put('.htaccess', new.encode('utf-8'))
        st, _, _ = http(site.site + '/')
        if st != 200:
            site.put('.htaccess', old.encode('utf-8'))
            log('.htaccess REVERTED: the home page answered %s with the new block' % st)
        else:
            log('.htaccess updated, home page answers 200')
    # 5. cache
    if not dry:
        log('cache: %d file(s) deleted' % site.tool('cache')['deleted'])
        time.sleep(2)
        bad = verify(site.site)
        log('verification: %s' % ('all checks passed' if not bad else '%d check(s) failed' % bad))


def rollback(site, with_db, date=None):
    """Uses the oldest backup (made before the first deploy) unless --from DATE is given."""
    d = os.path.join(BACKUP_ROOT, date or sorted(os.listdir(BACKUP_ROOT))[0])
    site.put('robots.txt', open(os.path.join(d, 'files', 'robots.txt'), 'rb').read())
    # remove only our block: anything else changed in .htaccess since the deploy is kept
    current = site.get('.htaccess').decode('utf-8')
    site.put('.htaccess', re.sub(r'^' + re.escape(HT_BEGIN) + r'.*?' + re.escape(HT_END) + r'[^\n]*\n+', '', current,
                                 flags=re.S | re.M).encode('utf-8'))
    for _, dst in UPLOADS:
        site.delete(dst)
    site.tool('sql', b"DELETE FROM oc_event WHERE code = 'barbax_seo';")
    log('files restored, seo.php removed, events deleted')
    if with_db:
        text = open(os.path.join(d, 'db.sql'), encoding='utf-8').read()
        for c in sql_chunks(text, 2000000):
            site.tool('sql', c.encode('utf-8'))
        log('database restored from %s/db.sql' % d)
    site.tool('cache')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['plan', 'check', 'backup', 'deploy', 'verify', 'rollback'])
    ap.add_argument('--dry-run', action='store_true', help='deploy: back up and report, change nothing')
    ap.add_argument('--include-cache', action='store_true', help='backup: also image/cache and storage/cache')
    ap.add_argument('--essential', action='store_true',
                    help='backup/deploy: back up only robots.txt, .htaccess, seo.php and the database (fast)')
    ap.add_argument('--skip-backup', action='store_true', help='deploy: reuse a complete backup made today')
    ap.add_argument('--all', action='store_true', help='verify: every page of pages_seo.csv, not a sample')
    ap.add_argument('--db', action='store_true', help='rollback: also restore the database dump')
    ap.add_argument('--from', dest='date', help='rollback: backup folder name (YYYY-MM-DD), default: the oldest')
    args = ap.parse_args()
    if args.command == 'plan':
        sys.exit(1 if plan() else 0)
    if args.command == 'verify':
        sys.exit(1 if verify(env('BARBAX_SITE', 'https://barbax.ru').rstrip('/'), every=args.all) else 0)
    site = Site()
    try:
        site.tool_install()
        if args.command == 'backup':
            do_backup(site, args.include_cache, args.essential)
        elif args.command == 'deploy':
            deploy(site, args)
        elif args.command == 'rollback':
            rollback(site, args.db, args.date)
    finally:
        site.tool_remove()
        site.ftp.close()


if __name__ == '__main__':
    main()
