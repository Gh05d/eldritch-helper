#!/usr/bin/env python3
'''Prueft die Zuordnung in app/cards.json: python3 tools/test_effects.py  (--liste zeigt alles zum Gegenlesen).'''
import json, sys
from pathlib import Path

D = json.loads((Path(__file__).resolve().parent.parent / 'app' / 'cards.json').read_text())
C = {c['name']: c['fx'] for c in D['cards']}
I = {i['name']: i['fx'] for i in D['investigators']}
ST = {i['name']: i['story'] for i in D['investigators'] if i.get('story')}


def one(fx, kind):
    hit = [e for e in fx if e['k'] == kind]
    assert len(hit) == 1, (kind, fx)
    return hit[0]


def check(e, **want):
    for k, v in want.items():
        assert e.get(k) == v, (k, 'soll', v, 'ist', e.get(k), e['t'])


allmod = lambda n: [{'s': '*', 'd': n}]
check(one(I['Silas Marsh'], 'dice'), f='sea', m=allmod(1), sit=None, opt=None)
check(one(I['Leo Anderson'], 'dice'), f='wild', m=allmod(1), opt=None)
check(one(I['Darrell Simmons'], 'dice'), f='city', sit=['forschung', 'ort'], m=allmod(1), opt=None)
check(one(I['Jim Culver'], 'dice'), sit=['kampf'], m=allmod(1), opt=None)
check(one(I['Lola Hayes'], 'dice'), m=allmod(1), opt=True, round=True)
check(one(I['Zoey Samaras'], 'dice'), sit=['kampf'], m=[{'s': 'strength', 'd': 2}], opt=True)
check(one(I['Agnes Baker'], 'dice'), sit=['zauber'], m=[{'s': 'lore', 'd': 2}], opt=True)
check(one(I['Jenny Barnes'], 'bonus'), sit=['sonst'], opt=True, f=None)
check(one(C['Urban Guide'], 'dice'), f='city', no=['tor'], sit=None, opt=None)
check(one(C['Basil Elton'], 'dice'), opt=True, auto=['tor'])
check(one(C['Henry Wilcox'], 'dice'), sit=['tor'], opt=None)
check(one(C['.38 Revolver'], 'bonus'), sit=['kampf'], opt=None, m=[{'s': 'strength', 'b': 2}])
check(one(C['.45 Colt Revolver'], 'bonus'), sit=['kampf'], opt=True, round=True)
check(one(C['Arcane Scholar'], 'bonus'), sit=None, opt=None, m=[{'s': 'lore', 'b': 1}])
check(one(C['Ritual Dagger'], 'bonus'), round=True, m=[{'s': 'lore', 'b': 1, 'sit': ['zauber']}, {'s': 'strength', 'b': 2, 'sit': ['kampf']}])
check(one(C['Dread Curse'], 'bonus'), sit=['kampf', 'zauber'], opt=True, m=[{'s': 'strength', 'b': 8}])
check(one(C['Dhol Chants'], 'dice'), opt=True, m=[{'s': 'strength', 'd': 3}])
check(one(C['Dream Diary'], 'bonus'), sit=['tor'], opt=None)
check(one(C['Markings of Isis'], 'bonus'), opt=None)
assert len(one(C['Markings of Isis'], 'bonus')['m']) == 5
check(one(C['Fishing Net'], 'reroll'), sit=['kampf'], sk=['strength'], l='1 Würfel · Stärke')
check(one(C['Fishing Net'], 'monster'), sit=['kampf'], l='Schaden −1')
check(one(C['Hyperborean Crystal'], 'reroll'), no=['zauber'], sit=None)
check(one(C['Expedition Map'], 'result'), sit=['expedition'], round=True)
assert not any(e.get('m') for e in C['Intervene'] + C['Arcane Insight'] + ST['Carson Sinclair']['rewardFx'])
check(one(ST['Carson Sinclair']['consFx'], 'dice'), cap=3)
check(one(ST['William Yorick']['consFx'], 'dice'), m=[{'s': 'will', 'd': -1}], opt=None)
check(one(ST['Diana Stanley']['consFx'], 'dice'), sit=['kampf', 'tor'], m=allmod(-1))
for n in ('Black Book', 'Heart of Winter', 'Scales of Thoth', 'King in Yellow'):
    check(one(C[n], 'bonus'), opt=True, l='+2 auf alles')
check(one(I['Minh Thi Phan'], 'bonus'), opt=True)
check(one(C['Cursed Sphere'], 'bonus'), opt=None)
check(one(C['Mists of Releh'], 'monster'), sit=['kampf', 'zauber'], l='Monster umgehen')
check(one(C['Flesh Ward'], 'protect'), sit=None, round=True)
check(one(C['Storm of Spirits'], 'monster'), swap='lore', l='Wissen statt Stärke')
check(one(C['Cursed'], 'result'), l='Erfolg nur bei 6')
check(one(C['Black Fan'], 'result'), sit=['sonst'], l='+2 Erfolge')
assert not any('\xa0' in e['t'] for fx in list(C.values()) + list(I.values()) for e in fx)
# jeder Satz mit '+N Fertigkeit' aus der alten Auswertung muss wieder auftauchen
for c in D['cards']:
    if c['name'] == 'Intervene':
        continue
    have = {(m['s'], m['b']) for e in c['fx'] for m in e.get('m', []) if 'b' in m}
    assert {(b['skill'], b['val']) for b in c['bonuses']} <= have, c['name']
print('ok')
if '--liste' in sys.argv:
    rows = [(c['name'], e) for c in D['cards'] for e in c['fx']] + [(i['name'], e) for i in D['investigators'] for e in
            i['fx'] + i.get('story', {}).get('rewardFx', []) + i.get('story', {}).get('consFx', [])]
    for n, e in sorted(rows, key=lambda r: r[1]['k']):
        rest = {k: v for k, v in e.items() if k not in ('k', 't', 'd', 'id')}
        print(e['k'], '|', n, '|', e['t'], '|', json.dumps(rest, ensure_ascii=False))
