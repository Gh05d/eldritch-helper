#!/usr/bin/env python3
'''Holt den Wikitext aller Karten-/Ermittlerseiten aus dem Eldritch-Horror-Wiki nach data/raw.json.'''
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path

API = 'https://eldritchhorror.fandom.com/api.php'
CATS = ['Assets', 'Unique Assets', 'Artifacts', 'Spells', 'Conditions', 'Investigators']
OUT = Path(__file__).resolve().parent.parent / 'data' / 'raw.json'


def get(params):
    params = dict(params, format='json', formatversion='2')
    url = API + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (card-data-fetch)'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception as e:  # noqa
            print('retry', attempt, e, file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    raise SystemExit('fetch failed: ' + url)


def members(cat):
    titles, cont = [], {}
    while True:
        d = get(dict(action='query', list='categorymembers', cmtitle='Category:' + cat,
                     cmlimit='500', cmnamespace='0', **cont))
        titles += [m['title'] for m in d['query']['categorymembers']]
        if 'continue' not in d:
            return titles
        cont = d['continue']


def main():
    out, catlist = OUT, CATS
    if sys.argv[1:] == ['stories']:  # nur die persoenlichen Geschichten, eigener Rohdatensatz
        out, catlist = OUT.with_name('raw-stories.json'), ['Personal Stories']
    cats = {c: members(c) for c in catlist}
    for c, t in cats.items():
        print(c, len(t))
    titles = sorted({t for ts in cats.values() for t in ts})
    pages = {}
    for i in range(0, len(titles), 40):
        d = get(dict(action='query', prop='revisions', rvprop='content', rvslots='main',
                     titles='|'.join(titles[i:i + 40])))
        for p in d['query']['pages']:
            if 'revisions' in p:
                pages[p['title']] = p['revisions'][0]['slots']['main']['content']
        time.sleep(0.5)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'cats': cats, 'pages': pages}, ensure_ascii=False, indent=1))
    print('pages', len(pages), '->', out)


main()
