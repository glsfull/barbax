#!/usr/bin/env python3
"""Offline unit tests for the pure helpers of deploy/deploy.py (no FTP, no database).
Run: python3 deploy/tests/deploy_unit_test.py   (exit code 0 = all checks passed)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import deploy  # noqa: E402

fail = 0


def check(cond, name):
    global fail
    print(('ok   ' if cond else 'FAIL ') + name)
    if not cond:
        fail += 1


# split_sql: quotes, escapes and comments
st = deploy.split_sql("SET NAMES utf8;\n-- comment; here\nUPDATE t SET a = 'x;y\\'z' WHERE b = \"c;d\";\n/* a; b */ SELECT 1;")
check(st == ['SET NAMES utf8', "UPDATE t SET a = 'x;y\\'z' WHERE b = \"c;d\"", 'SELECT 1'], 'split_sql quotes/comments')

# sql_chunks: the leading session SETs go into every chunk; a later SET @iid stays with the statements using it
# (regression: hoisting every SET to the top made LAST_INSERT_ID() run before the INSERT -> information_id=0)
article = ("SET @iid := (SELECT 1 FROM DUAL WHERE 0);\nINSERT INTO oc_information (status) SELECT 1 FROM DUAL WHERE @iid IS NULL;\n"
           "SET @iid := IFNULL(@iid, LAST_INSERT_ID());\nREPLACE INTO oc_information_description VALUES (@iid, '%s');\n"
           "INSERT INTO oc_seo_url (query) SELECT CONCAT('information_id=', @iid) FROM DUAL;\n")
text = "SET NAMES utf8;\nSET @lang := 1;\n" + ''.join(article % ('a' * 50 + str(i)) for i in range(6))
chunks = deploy.sql_chunks(text, limit=400)
check(len(chunks) > 1, 'several chunks with a small limit (%d)' % len(chunks))
ok_heads = all(c.startswith('SET NAMES utf8;\nSET @lang := 1;\n') for c in chunks)
check(ok_heads, 'session preamble repeated in every chunk')
order_ok = True
for c in chunks:
    body = deploy.split_sql(c)[2:]
    check_body = [s.split()[0] for s in body]
    # every chunk body is a whole number of 5-statement article blocks, in the original order
    order_ok &= len(body) % 5 == 0 and check_body == ['SET', 'INSERT', 'SET', 'REPLACE', 'INSERT'] * (len(body) // 5)
check(order_ok, 'variable blocks are kept whole and in order')
joined = [s for c in chunks for s in deploy.split_sql(c)[2:]]
check(joined == deploy.split_sql(text)[2:], 'no statement lost, duplicated or reordered')

# plain UPDATE streams may be split anywhere
upd = "SET NAMES utf8;\n" + ''.join("UPDATE t SET a = '%s' WHERE id = %d;\n" % ('x' * 100, i) for i in range(10))
chunks = deploy.sql_chunks(upd, limit=300)
check(len(chunks) >= 4 and sum(len(deploy.split_sql(c)) - 1 for c in chunks) == 10, 'UPDATE stream is split by size')

# merge_htaccess: our block first, an older copy replaced, the ocStore rules kept
block = deploy.HT_BEGIN + '\nRewriteRule ^a$ /b [R=301,L]\n' + deploy.HT_END + '\n'
cur = 'RewriteEngine On\nRewriteRule ^([^?]*) index.php?_route_=$1 [L,QSA]\n'
once = deploy.merge_htaccess(cur, block)
twice = deploy.merge_htaccess(once, block)
check(once.startswith(deploy.HT_BEGIN) and 'index.php?_route_' in once, 'block first, ocStore rules kept')
check(twice == once and twice.count(deploy.HT_BEGIN) == 1, 'merge is idempotent')

# --essential backup: only the files deploy/rollback change, missing ones are skipped
class FakeSite:
    root = ''
    tree = {'.': [('robots.txt', False, 10), ('.htaccess', False, 20), ('catalog', True, 0)]}
    def path(self, rel):
        return rel
    def listdir(self, d):
        if d not in self.tree:
            raise deploy.ftplib.error_perm('550 no such directory')
        return self.tree[d]
check(deploy.essential_files(FakeSite()) == [('robots.txt', 10), ('.htaccess', 20)], 'essential backup without seo.php')
FakeSite.tree['catalog/controller/extension/barbax'] = [('seo.php', False, 30)]
check(deploy.essential_files(FakeSite())[-1] == ('catalog/controller/extension/barbax/seo.php', 30), 'essential backup with seo.php')

# verify(): the live price phrase in product descriptions is refreshed by seo.php and may differ
plan = 'Розетка W1171701. Цена 5 675 ₽, в наличии. Доставка по России.'
check(deploy.same_description('Розетка W1171701. Цена 4 990 ₽, под заказ. Доставка по России.', plan), 'live price may differ')
check(deploy.same_description('Розетка W1171701. Доставка по России.', plan), 'phrase may be removed')
check(not deploy.same_description('Другая розетка. Цена 5 675 ₽, в наличии. Доставка по России.', plan), 'other text differs')
check(not deploy.same_description(None, plan) and deploy.same_description(None, None), 'missing description')

print('%d check(s) failed' % fail if fail else 'all checks passed')
sys.exit(1 if fail else 0)
