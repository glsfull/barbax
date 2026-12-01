# -*- coding: utf-8 -*-
"""Regression tests for the Wordstat semantic-core classifier (ws_core.py) and for keywords_core.csv.

Usage (no network, no credentials needed):
    cd experiments/seo_audit && python3 -m unittest test_ws_core -v
"""
import csv
import os
import re
import unittest

import ws_core as W

CORE = os.path.join(W.REPO, 'keywords_core.csv')


class RuleTest(unittest.TestCase):
    def target(self, phrase):
        r = W.rule(phrase)
        return r and r[1]

    def test_brand_goes_to_home(self):
        self.assertEqual(self.target('werkel'), '/')
        self.assertEqual(self.target('werkel официальный сайт'), '/')

    def test_categories(self):
        self.assertEqual(self.target('розетки werkel'), W.R + '/rozetki_werkel')
        self.assertEqual(self.target('терморегулятор werkel'), W.T)
        self.assertEqual(self.target('рамка werkel stark'), W.F + '/ramki_stark')
        self.assertTrue(self.target('выключатель werkel двухклавишный').endswith('/dvuhklavishnye_vyklyuchateli_werkel'))

    def test_informational_queries_go_to_articles(self):
        self.assertEqual(self.target('как подключить проходной выключатель'),
                         '/blog/kak-podklyuchit-prohodnoj-vyklyuchatel')
        self.assertEqual(self.target('werkel чей бренд'), '/blog/werkel-chej-brend')

    def test_brand_article_requires_brand(self):
        # generic comparisons must not land on the article about the Werkel brand
        self.assertNotEqual(self.target('узо или дифавтомат'), '/blog/werkel-chej-brend')
        self.assertNotEqual(self.target('какой удлинитель лучше'), '/blog/werkel-chej-brend')

    def test_wireless_is_not_cable(self):
        self.assertNotEqual(self.target('беспроводной выключатель света'), '/kabel_retro')

    def test_ethernet_twisted_pair_is_not_retro(self):
        self.assertNotIn(self.target('витая пара') or '', ('/kabel_retro',))
        self.assertEqual(self.target('ретро проводка'), '/kabel_retro')


class GenericFilterTest(unittest.TestCase):
    def test_other_meanings_and_brands_rejected(self):
        for p in ('как установить рамку магнитолы', 'chint автоматические выключатели', 'срабатывает узо',
                  'сверление подрозетников', 'удлинитель hdmi', 'подрозетники для пола'):
            self.assertFalse(W.generic_ok(p), p)

    def test_shop_queries_accepted(self):
        for p in ('проходной выключатель', 'терморегулятор для теплого пола', 'розетка с заземлением'):
            self.assertTrue(W.generic_ok(p), p)

    def test_drop_list_has_competitors(self):
        joined = '|'.join(d[0] for d in W.DROP)
        for brand in ('schneider', 'legrand', 'chint'):
            self.assertIn(brand, joined)


@unittest.skipUnless(os.path.exists(CORE), 'keywords_core.csv is not generated')
class CoreCsvTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(csv.DictReader(open(CORE, encoding='utf-8')))

    def test_size_and_columns(self):
        self.assertGreaterEqual(len(self.rows), 300)
        for col in ('keyword', 'frequency', 'cluster', 'intent', 'target_page'):
            self.assertIn(col, self.rows[0])

    def test_frequencies_from_wordstat(self):
        self.assertTrue(all(int(r['frequency']) > 0 for r in self.rows))

    def test_no_cannibalisation(self):
        seen = {}
        for r in self.rows:
            key = ' '.join(sorted(r['keyword'].split()))
            self.assertEqual(seen.setdefault(key, r['target_page']), r['target_page'], r['keyword'])

    def test_targets_are_site_urls(self):
        for r in self.rows:
            self.assertTrue(re.match(r'^https://barbax\.ru/', r['target_page']), r['target_page'])


if __name__ == '__main__':
    unittest.main()
