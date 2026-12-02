"""Offline tests of build_lists.py: the recrawl lists come from pages_seo.csv and barbax_seo.conf.

Run: python3 -I experiments/recrawl/test_build_lists.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_lists  # noqa: E402


def page(url, page_type, action='изменить', robots='index, follow'):
    return {'url': url, 'page_type': page_type, 'action': action, 'robots': robots}


class SplitLists(unittest.TestCase):
    def test_order_and_filters(self):
        pages = [
            page('https://barbax.ru/p1', 'product'),
            page('https://barbax.ru/a1', 'article', action='создать'),
            page('https://barbax.ru/c1', 'category'),
            page('https://barbax.ru/col', 'colour'),
            page('https://barbax.ru/', 'home'),
            page('https://barbax.ru/keep', 'info', action='оставить как есть'),
            page('https://barbax.ru/hide', 'service', robots='noindex, follow'),
        ]
        lists = build_lists.split_lists(pages)
        self.assertEqual(lists['priority'], ['https://barbax.ru/', 'https://barbax.ru/c1', 'https://barbax.ru/a1'])
        self.assertEqual(lists['colours'], ['https://barbax.ru/col'])
        self.assertEqual(lists['products'], ['https://barbax.ru/p1'])
        self.assertEqual(lists['all'], lists['priority'] + lists['colours'] + lists['products'])
        self.assertEqual(lists['noindex'], ['https://barbax.ru/hide'])

    def test_unknown_type_is_an_error(self):
        with self.assertRaises(SystemExit):
            build_lists.split_lists([page('https://barbax.ru/x', 'unknown')])


class RepositoryData(unittest.TestCase):
    def test_real_lists(self):
        lists = build_lists.split_lists(build_lists.read_pages())
        self.assertEqual(len(lists['all']), len(set(lists['all'])))
        self.assertEqual(lists['all'][0], 'https://barbax.ru/')
        self.assertTrue(all(u.startswith('https://barbax.ru/') for u in lists['all'] + lists['noindex']))
        self.assertFalse(set(lists['all']) & set(lists['noindex']))

    def test_redirects(self):
        redirects = build_lists.read_redirects()
        self.assertEqual(len(redirects), 14)
        old = dict(redirects)
        self.assertEqual(old['https://barbax.ru/ramki/snabb'], 'https://barbax.ru/ramki_werkel/ramki_snabb')
        self.assertEqual(old['https://barbax.ru/werkel-official'], 'https://barbax.ru/')
        self.assertTrue(all('\\' not in u for u in old))
        self.assertTrue(all(t.startswith('https://barbax.ru/') for t in old.values()))


if __name__ == '__main__':
    unittest.main()
