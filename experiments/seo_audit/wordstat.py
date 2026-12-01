#!/usr/bin/env python3
"""Minimal client for the Yandex Wordstat API (Yandex Cloud Search API v2).

Credentials are read ONLY from the environment and are never printed or written:
    YC_API_KEY    secret part of the Yandex Cloud / AI Studio API key
    YC_FOLDER_ID  folder id the key belongs to

Every response is cached (one JSON object per line) in the cache file so the
collection is reproducible and re-runs do not spend quota.

Usage as a CLI (quick checks):
    python3 -I wordstat.py top "розетки werkel" [numPhrases]
    python3 -I wordstat.py regions
    python3 -I wordstat.py dynamics "розетки werkel"
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = 'https://searchapi.api.cloud.yandex.net/v2/wordstat/'
RUSSIA = '225'  # Yandex region id «Россия»
DEBUG = os.environ.get('WORDSTAT_DEBUG') == '1'
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CACHE = os.path.join(HERE, '..', '..', 'data', 'wordstat_raw.jsonl')


class Wordstat:
    def __init__(self, cache_path=DEFAULT_CACHE, min_interval=0.25):
        self.key = os.environ.get('YC_API_KEY')
        self.folder = os.environ.get('YC_FOLDER_ID')
        self.cache_path = os.path.abspath(cache_path)
        self.min_interval = min_interval
        self.last = 0.0
        self.calls = 0
        self.cache = {}
        if os.path.exists(self.cache_path):
            for line in open(self.cache_path, encoding='utf-8'):
                rec = json.loads(line)
                self.cache[rec['k']] = rec['v']

    def _post(self, method, body, retries=5):
        if not self.key or not self.folder:
            raise SystemExit('YC_API_KEY / YC_FOLDER_ID are not set (see experiments/seo_audit/wordstat.py)')
        body = dict(body, folderId=self.folder)
        data = json.dumps(body, ensure_ascii=False).encode('utf-8')
        for attempt in range(retries):
            wait = self.min_interval - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            req = urllib.request.Request(API + method, data=data, method='POST', headers={
                'Authorization': 'Api-Key ' + self.key, 'Content-Type': 'application/json'})
            self.last = time.time()
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    self.calls += 1
                    return json.loads(r.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                msg = e.read().decode('utf-8', 'replace')[:300]
                if DEBUG:
                    print(f'[wordstat] {method} HTTP {e.code}: {msg}', file=sys.stderr)
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(2 ** attempt)
                    continue
                raise RuntimeError(f'Wordstat {method} HTTP {e.code}: {msg}')
            except urllib.error.URLError as e:
                if DEBUG:
                    print(f'[wordstat] {method} network error {e}', file=sys.stderr)
                time.sleep(2 ** attempt)
        raise RuntimeError(f'Wordstat {method}: retries exhausted')

    def _cached(self, method, body):
        k = method + ' ' + json.dumps(body, ensure_ascii=False, sort_keys=True)
        if k in self.cache:
            return self.cache[k]
        v = self._post(method, body)
        self.cache[k] = v
        os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
        with open(self.cache_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'k': k, 'v': v}, ensure_ascii=False) + '\n')
        return v

    def top(self, phrase, num=200, regions=(RUSSIA,), devices=('DEVICE_ALL',)):
        """topRequests: broad-match frequency (totalCount) of `phrase` for the last 30 days
        plus the most frequent queries containing it and associations."""
        return self._cached('topRequests', {'phrase': phrase, 'numPhrases': str(num),
                                            'regions': list(regions), 'devices': list(devices)})

    def regions(self, phrase, region_type='REGION_REGIONS'):
        return self._cached('regions', {'phrase': phrase, 'region': region_type, 'devices': ['DEVICE_ALL']})

    def dynamics(self, phrase, from_date='2025-12-01T00:00:00Z', period='PERIOD_MONTHLY'):
        return self._cached('dynamics', {'phrase': phrase, 'period': period, 'fromDate': from_date,
                                         'regions': [RUSSIA], 'devices': ['DEVICE_ALL']})


if __name__ == '__main__':
    ws = Wordstat()
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'top'
    if cmd == 'top':
        print(json.dumps(ws.top(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 20), ensure_ascii=False, indent=1))
    elif cmd == 'regions':
        print(json.dumps(ws.regions(sys.argv[2] if len(sys.argv) > 2 else 'werkel'), ensure_ascii=False)[:3000])
    elif cmd == 'dynamics':
        print(json.dumps(ws.dynamics(sys.argv[2]), ensure_ascii=False, indent=1))
