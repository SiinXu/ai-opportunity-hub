#!/usr/bin/env python3
"""Slim per-locale data for the home page (perf 2026-11-29).

site/data/items.json carries every item's title/summary in all 10 locales (~1.6 MB) and digests.json every
issue (~2.4 MB); the page only needs the current locale and the latest issue. This writes, from those files:
  site/data/items.<locale>.json   same items, title_i18n / summary_i18n reduced to that one locale
  site/data/digest-latest.json    {"latest", "digests": [latest issue]}
items.json / digests.json stay unchanged (public data API, crawlers, scripts). app.js falls back to them if a
slim file is missing. Run before publishing site/ (both workflows); output is not committed."""
import json, os
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
LOCALES = ['zh-Hans', 'zh-Hant', 'en', 'ja', 'ko', 'ms', 'vi', 'fr', 'es', 'de']
dump = lambda o, p: json.dump(o, open(os.path.join(S, 'data', p), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
d = json.load(open(os.path.join(S, 'data/items.json'), encoding='utf-8'))
for L in LOCALES:
    out = []
    for it in d['items']:
        x = dict(it)
        for k in ('title_i18n', 'summary_i18n'):
            v = it.get(k)
            if isinstance(v, dict):
                if v.get(L): x[k] = {L: v[L]}
                else: x.pop(k, None)
        out.append(x)
    dump(dict(d, items=out), f'items.{L}.json')
try:
    g = json.load(open(os.path.join(S, 'data/digests.json'), encoding='utf-8'))
    ds = g.get('digests') or []
    cur = next((x for x in ds if x.get('date') == g.get('latest')), ds[0] if ds else None)
    dump(dict(g, digests=[cur] if cur else []), 'digest-latest.json')
except FileNotFoundError:
    pass
sz = {f: os.path.getsize(os.path.join(S, 'data', f)) for f in os.listdir(os.path.join(S, 'data'))}
print('split_data:', ', '.join(f'{k} {v//1024}KB' for k, v in sorted(sz.items())))
