#!/usr/bin/env python3
'''Baut aus data/raw.json (+ data/de-names.json, data/images.json) die App-Daten app/cards.json.'''
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

from effects import effects

ROOT = Path(__file__).resolve().parent.parent
RAW = json.loads((ROOT / 'data' / 'raw.json').read_text())
IMG_CACHE = ROOT / 'data' / 'images.json'
DE = ROOT / 'data' / 'de-names.json'
SKILLS = ['Lore', 'Influence', 'Observation', 'Strength', 'Will']
TYPES = {'assets': 'asset', 'unique assets': 'unique', 'artifact': 'artifact',
         'spells': 'spell', 'conditions': 'condition'}
EXP = {'core game': 'Core', 'core': 'Core', 'fl': 'Forsaken Lore', 'forsaken lore': 'Forsaken Lore',
       'mom': 'Mountains of Madness', 'mountains of madness': 'Mountains of Madness',
       'sr': 'Strange Remnants', 'strange remnants': 'Strange Remnants',
       'utp': 'Under the Pyramids', 'under the pyramids': 'Under the Pyramids',
       'soc': 'Signs of Carcosa', 'signs of carcosa': 'Signs of Carcosa',
       'td': 'The Dreamlands', 'the dreamlands': 'The Dreamlands',
       'cir': 'Cities in Ruin', 'cities in ruin': 'Cities in Ruin',
       'mon': 'Masks of Nyarlathotep', 'masks of nyarlathotep': 'Masks of Nyarlathotep'}


def template(text):
    '''Erste Vorlage der Seite -> (name, {param: wert}).'''
    start = text.find('{{')
    if start < 0:
        return None, {}
    depth, i, parts, cur = 0, start, [], ''
    while i < len(text):
        two = text[i:i + 2]
        if two in ('{{', '[['):
            depth += 1
            if depth > 1:
                cur += two
            i += 2
        elif two in ('}}', ']]'):
            depth -= 1
            if depth == 0:
                parts.append(cur)
                break
            cur += two
            i += 2
        elif text[i] == '|' and depth == 1:
            parts.append(cur)
            cur = ''
            i += 1
        else:
            cur += text[i]
            i += 1
    name = parts[0].strip().replace('Template:', '').replace('_', ' ')
    params = {}
    for p in parts[1:]:
        if '=' in p:
            k, v = p.split('=', 1)
            params[k.strip().lower().replace('_', ' ')] = v.strip()
    return name, params


def clean(s):
    if not s or s.strip().upper() in ('N/A', 'NO', 'NONE'):
        return ''
    s = re.sub(r'<ref[^>]*>.*?</ref>|<ref[^>]*/>', '', s, flags=re.S)
    s = re.sub(r'\{\{\s*(?:flavor|Ref)\s*\|[^{}]*\}\}', '', s, flags=re.I)
    s = re.sub(r'\{\{\s*(\w+)\s*\|\s*value\s*=\s*([^{}|]+)\}\}', r'\2 \1', s)
    s = re.sub(r'\{\{\s*icon\s*\|\s*(\w+)\s*\|\s*([^{}|]+)\}\}', r'\2 \1', s, flags=re.I)
    s = re.sub(r'\{\{\s*icon\s*\|\s*([^{}|]+?)\s*\}\}', r'\1', s, flags=re.I)
    for _ in range(3):
        s = re.sub(r'\{\{\s*([^{}|]+?)\s*(?:\|[^{}]*)?\}\}', r'\1', s)
    s = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r"'{2,}", '', s)
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = re.sub(r'[ \t]+', ' ', s)
    return re.sub(r'\n\s*\n+', '\n', s).strip()


def bonuses(text):
    out = []
    for sent in re.split(r'(?<=[.!?])\s+|\n', text):
        found = re.findall(r'\+\s?(\d+) (%s)' % '|'.join(SKILLS), sent)
        allm = re.search(r'\+\s?(\d+) to (?:all|each)(?: of your)? skills', sent)
        if allm:
            found += [(allm.group(1), s) for s in SKILLS]
        if not found:
            continue
        low = sent.lower()
        if 'combat encounter' in low and 'spell' in low:
            cond = 'other'  # gilt je nach Wahl für Kampf oder Zauber -> Schalter
        elif 'combat encounter' in low:
            cond = 'combat'
        elif 'spell' in low:
            cond = 'spell'
        elif re.fullmatch(r'(you )?gain (\+\d+ \w+(, | and |, and )?)+\.?', low.strip()):
            cond = 'always'
        else:
            cond = 'other'
        for val, skill in found:
            b = {'skill': skill.lower(), 'val': int(val), 'cond': cond, 'when': sent.strip()}
            if 'once per round' in low:
                b['round'] = True  # in der App Schalter statt automatisch
            out.append(b)
    return out


def expansion(v):
    v = clean(v or '').replace(' imagelink', '').replace(' link', '').strip()
    return EXP.get(v.lower(), v)


def yes(v):
    return bool(v) and v.strip().lower().startswith('yes')


def image_urls(files):
    cache = json.loads(IMG_CACHE.read_text()) if IMG_CACHE.exists() else {}
    todo = sorted({f for f in files if f and f not in cache})
    for i in range(0, len(todo), 40):
        q = urllib.parse.urlencode(dict(action='query', prop='imageinfo', iiprop='url', format='json',
                                        formatversion='2',
                                        titles='|'.join('File:' + f for f in todo[i:i + 40])))
        req = urllib.request.Request('https://eldritchhorror.fandom.com/api.php?' + q,
                                     headers={'User-Agent': 'Mozilla/5.0 (card-data-fetch)'})
        d = json.load(urllib.request.urlopen(req, timeout=40))
        norm = {n['to']: n['from'] for n in d['query'].get('normalized', [])}
        for p in d['query']['pages']:
            key = norm.get(p['title'], p['title'])[5:]
            cache[key] = p['imageinfo'][0]['url'].split('/revision/')[0] if p.get('imageinfo') else ''
        time.sleep(0.4)
    IMG_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    return cache


TOKENS = {'Clue': 'clue', 'Resource': 'res', 'Focus': 'focus', 'Ship Ticket': 'ship', 'Train Ticket': 'train'}
KINDS = {'Unique Asset': 'unique', 'Asset': 'asset', 'Spell': 'spell', 'Artifact': 'artifact', 'Condition': 'condition', 'Talent': 'condition'}


def setup(start, cards):
    """Startausruestung: Karten-Schluessel, feste Verbesserungen, Marker und was der Spieler selbst nehmen muss."""
    out = {'cards': [], 'imp': {}, 'tok': {}, 'note': []}
    for line in start.split('\n'):
        line = line.strip().lstrip('*').strip()
        if not line:
            continue
        m = re.fullmatch(r'Improve (\w+)', line)
        if m:
            out['imp'][m[1].lower()] = 1
            continue
        if line == 'Improve 1 skill of your choice':
            out['note'].append('Verbessere 1 Fertigkeit deiner Wahl')
            continue
        n, name = re.fullmatch(r'(?:(\d+) )?(.+)', line).groups()
        if name in TOKENS:
            out['tok'][TOKENS[name]] = int(n or 1)
            continue
        kind = next((k for k in KINDS if name.endswith(' ' + k)), None)
        base = name[:-len(kind) - 1] if kind else name
        hit = [c for c in cards if c['name'] == base and (not kind or c['type'] == KINDS[kind])]
        if len(hit) != 1:
            raise SystemExit('Startausruestung nicht zugeordnet: ' + line)
        out['cards'] += [hit[0]['type'] + ':' + base] * int(n or 1)
    return out


def reck(x, *fields):
    """Abrechnungseffekt aus eigenem Feld oder aus dem Text ab 'Reckoning:'."""
    t, d = x.get('reckoning', ''), x.get('reckoningDe', '')
    for f in fields:
        if not t and 'Reckoning:' in x.get(f, ''):
            t = x[f].split('Reckoning:', 1)[1].strip()
            d = x.get(f + 'De', '').partition('Abrechnung:')[2].strip()
    return {'t': t, 'd': d} if t else None


def main():
    de = json.loads(DE.read_text()) if DE.exists() else {}
    cards, invs, skipped = [], [], []
    for title, wt in sorted(RAW['pages'].items()):
        name, p = template(wt)
        key = (name or '').lower()
        if key in ('infobox investigator',):
            m = re.search(r'(?:File:)?([^|\]\[]+\.(?:png|jpg|jpeg))', p.get('image', ''), re.I)
            ab = re.search(r'=== *Abilities *===\s*(.*?)(?=\n==)', wt, re.S)
            invs.append({
                'name': title, 'prof': clean(p.get('profession')), 'role': clean(p.get('role')),
                'exp': expansion(p.get('set')), 'start': clean(p.get('startequip')).replace('* ', ''),
                'health': int(p.get('health') or 0), 'sanity': int(p.get('sanity') or 0),
                **{s.lower(): int(p.get(s.lower()) or 0) for s in SKILLS},
                'abilities': re.sub(r'^\*\s*', '', clean(ab.group(1)), flags=re.M) if ab else '',
                'file': m.group(1).strip() if m else '',
            })
            invs[-1]['bonuses'] = [dict(b, cond='other') for b in bonuses(invs[-1]['abilities'])]
            continue
        if key not in TYPES:
            skipped.append(title + ' [' + str(name) + ']')
            continue
        text = clean(p.get('card effect') or p.get('effect'))
        action = clean(p.get('action')) if not yes(p.get('action boolean')) or p.get('action') else ''
        traits = clean(p.get('traits') or p.get('tags') or '')
        cost = p.get('cost', '').strip()
        cards.append({
            'type': TYPES[key], 'name': clean(p.get('name')) or title, 'de': de.get(title, []),
            'exp': expansion(p.get('expansion') or p.get('expansion 1')),
            'cost': int(cost) if cost.isdigit() else None,
            'traits': [t.strip() for t in re.split(r'[—–,-]', traits) if t.strip()],
            'text': text, 'action': action, 'reckoning': clean(p.get('reckoning')) if len(p.get('reckoning', '')) > 3 else '',
            'bonuses': bonuses(text + '\n' + action),
            'reroll': yes(p.get('reroll')), 'dice': yes(p.get('additional dice')),
            'file': p.get('picname', '').strip() or title + '.png',
        })
    sraw = ROOT / 'data' / 'raw-stories.json'
    by_inv = {i['name']: i for i in invs}
    stories = []
    for title, wt in sorted(json.loads(sraw.read_text())['pages'].items() if sraw.exists() else []):
        _, p = template(wt[wt.find('{{Personal Story'):])
        inv = by_inv.get(clean(p.get('investigator')))
        if not inv:
            skipped.append(title + ' [story ohne Ermittler]')
            continue
        bullets = lambda v: re.sub(r'^\*\s*', '', re.split(r'\n=*\s*Rulings, clarifications', clean(v))[0], flags=re.M).strip()
        st = {'inv': inv['name'], 'name': re.sub(r' \(Personal Story\)$', '', title), 'text': bullets(p.get('personal story')),
              'rewardName': clean(p.get('reward name')), 'reward': bullets(p.get('reward')),
              'consName': clean(p.get('consequence name')), 'cons': bullets(p.get('consequence'))}
        st['bonuses'] = [dict(b, cond='other', src=k) for k in ('reward', 'cons') for b in bonuses(st[k])]
        inv['story'] = st
        stories.append(st)
    tr = {}
    for f in sorted((ROOT / 'data').glob('tr-out-*.json')):
        tr.update(json.loads(f.read_text()))
    tin = {}
    for f in sorted((ROOT / 'data').glob('tr-in-*.json')):
        tin.update(json.loads(f.read_text()))

    def apply(x, k, fields):
        t, src = tr.get(k), tin.get(k, {})
        if not t:
            return
        for f in fields:
            # nur uebernehmen, wenn der englische Text seit der Uebersetzung unveraendert ist
            if t.get(f) and src.get(f) == x.get(f):
                x[f + 'De'] = t[f]
        wmap = dict(zip(src.get('whens', []), t.get('whens', [])))
        for b in x.get('bonuses', []):
            if wmap.get(b['when']):
                b['whenDe'] = wmap[b['when']]
    for c in cards:
        apply(c, 'card|' + c['type'] + ':' + c['name'], ('text', 'action', 'reckoning'))
    for i in invs:
        apply(i, 'inv|' + i['name'], ('abilities',))
    for st in stories:
        # die Vorlagen der Geschichten (tr-in-4/5) entstanden aus den schon bereinigten Texten
        for f in ('text', 'reward', 'cons'):
            st[f] = re.sub(r'NoInvestigators', 'the number of investigators', re.sub(r'\bet\b', 'Eldritch token', st[f]))
        apply(st, 'story|' + st['inv'], ('name', 'text', 'rewardName', 'reward', 'consName', 'cons'))
    de_skill = {'lore': 'Wissen', 'influence': 'Einfluss', 'observation': 'Wahrnehmung', 'strength': 'Stärke', 'will': 'Wille'}
    for x in cards + invs + stories:
        de_text = '\n'.join(x.get(f + 'De', '') for f in ('text', 'action', 'abilities', 'reward', 'cons'))
        for b in x.get('bonuses', []):
            if b.get('whenDe'):
                continue
            # deutschen Satz zum Bonus suchen: gleicher Wert und gleiche Fertigkeit
            for sent in re.split(r'(?<=[.!?])\s+|\n', de_text):
                if '+%d' % b['val'] in sent and de_skill[b['skill']] in sent:
                    b['whenDe'] = sent.strip()
                    break
    fix = [(r'\bet\b', 'Eldritch token', 'Mythosmarker'),
           (r'NoInvestigators', 'the number of investigators', 'der Anzahl der Ermittler')]
    for x in cards + invs + stories:
        for f in ('text', 'action', 'reckoning', 'abilities', 'reward', 'cons'):
            for pat, en, de_ in fix:
                if x.get(f):
                    x[f] = re.sub(pat, en, x[f])
                if x.get(f + 'De'):
                    x[f + 'De'] = re.sub(pat, de_, x[f + 'De'])
    for c in cards:
        c['fx'] = effects(c['text'], c.get('textDe', ''), c['action'], c.get('actionDe', ''), c['type'] == 'spell')
        r = reck(c, 'text', 'action')
        if r:
            c['reck'] = r
    for i in invs:
        i['fx'] = effects(i['abilities'], i.get('abilitiesDe', ''))
        i['setup'] = setup(i['start'], cards)
    for st in stories:
        for f in ('reward', 'cons'):
            st[f + 'Fx'] = effects(st[f], st.get(f + 'De', ''))
        for f in ('text', 'reward', 'cons'):
            r = reck(st, f)
            if r:
                st[f + 'Reck'] = r
    print('uebersetzt: karten', sum(1 for c in cards if c.get('textDe') or c.get('actionDe')), 'ermittler', sum(1 for i in invs if i.get('abilitiesDe')), 'geschichten', sum(1 for t in stories if t.get('textDe')), 'von', len(stories))
    urls = image_urls([c['file'] for c in cards] + [i['file'] for i in invs])
    miss = [c for c in cards if not urls.get(c['file'].replace(' ', '_')) and not urls.get(c['file'])]
    alt = image_urls([re.sub(r'\.\w+$', '.jpg', c['file']) for c in miss])
    for c in miss:
        j = re.sub(r'\.\w+$', '.jpg', c['file'])
        if alt.get(j):
            c['file'] = j
    urls = alt if miss else urls
    for i, x in enumerate(cards):
        x['id'] = i
        f = x.pop('file')
        x['img'] = urls.get(f) or urls.get(f.replace(' ', '_')) or ''
    for x in invs:
        x['img'] = urls.get(x.pop('file'), '')
    out = ROOT / 'app' / 'cards.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({'cards': cards, 'investigators': invs}, ensure_ascii=False, separators=(',', ':')))
    (ROOT / 'data' / 'names.txt').write_text('\n'.join('%s\t%s' % (c['type'], c['name']) for c in cards) + '\n')
    import collections
    print('cards', len(cards), dict(collections.Counter(c['type'] for c in cards)), 'investigators', len(invs))
    print('mit Bonus', sum(1 for c in cards if c['bonuses']), 'ohne Bild', sum(1 for c in cards if not c['img']),
          'ohne Text', sum(1 for c in cards if not c['text'] and not c['action']), 'mit de', sum(1 for c in cards if c['de']))
    print('cond', dict(collections.Counter(b['cond'] for c in cards for b in c['bonuses'])))
    print('exp', dict(collections.Counter(c['exp'] for c in cards)))
    print('skipped', skipped)


main()
