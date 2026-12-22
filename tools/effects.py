'''Ordnet jeder Textzeile einer Karte zu, wann sie gilt und was sie am Wurf aendert.

Ergebnis je Zeile (Schluessel fehlen, wenn sie nichts einschraenken):
  id     Zeilenkennung, stabil innerhalb der Karte
  k      Art: bonus dice reroll result monster cast protect after action other
  t, d   englischer / deutscher Text
  l      deutsches Kurzetikett
  sit    Situationen, in denen die Zeile gilt; no = Situationen, in denen sie nicht gilt
  f      Feld: city wild sea
  sk     betroffene Fertigkeiten
  m      Aenderungen am Wurf: {s: Fertigkeit oder '*', b: Bonus | d: Wuerfel, sit: nur hier}
  cap    Obergrenze der Wuerfel
  opt    zaehlt erst nach Antippen; auto = Situationen, in denen sie trotzdem von selbst zaehlt
  round  einmal pro Runde
  swap   Fertigkeit, die im Kampf Staerke ersetzen darf
'''
import re

SKILLS = ['Lore', 'Influence', 'Observation', 'Strength', 'Will']
DE = {'lore': 'Wissen', 'influence': 'Einfluss', 'observation': 'Wahrnehmung', 'strength': 'Stärke', 'will': 'Wille'}
SIT = [('kampf', r"combat encounter|monsters? you encounter|monster's (?:damage|toughness|horror)|defeat a (?:non-epic )?monster"
                 r'|no monsters on your space|encountering epic monsters|monster is defeated'),
       ('forschung', r'research encounter|encounter a clue'),
       ('tor', r'other world encounter|encounter a gate'),
       ('expedition', r'expedition encounter|mystic ruins encounter'),
       ('ort', r'location encounter|general encounter'),
       ('zauber', r'spell effect|ritual or tome|tome or spell|tome possession|ritual spell'),
       ('sonst', r'acquire assets|condition effect|deal or pursuit|rest action|focus action')]
FIELD = [('city', r'on a city space|on a city'), ('wild', r'on a wilderness space'), ('sea', r'on a sea space')]
OPT = (r"\bmay\b|if you pass|if you have not|space containing a gate|side board|once per round|\bspend\b"
       r'|discard this card|epic monsters|\bif your? (?:have|health)|\bif there is')
KEEP = (r'once per round|recover|additional|fewer|less|encounter|spend|reserve')


def skills_in(s):
    return [x.lower() for x in SKILLS if re.search(r'\b%s\b' % x, s)]


def sits(low):
    return [k for k, pat in SIT if re.search(pat, low)]


def mods(line):
    out = []
    # 'in Zauber +1 X oder im Kampf +2 Y': jeder Teil gilt nur in seiner Situation
    parts = re.split(r' or (?=\+\d)', line)
    for part in parts:
        found = [(int(n), s.lower()) for n, s in re.findall(r'\+\s?(\d+) (%s)\b' % '|'.join(SKILLS), part)]
        m = re.search(r'\+\s?(\d+) to (?:all|each)(?: of your)? skills', part)
        if m:
            found += [(int(m.group(1)), s.lower()) for s in SKILLS]
        for n, s in found:
            x = {'s': s, 'b': n}
            if len(parts) > 1 and sits(part.lower()):
                x['sit'] = sits(part.lower())
            out.append(x)
    m = re.search(r'roll (\d+) (additional|fewer) dic?e(.*)', line, re.I)
    if m and 'for each' not in m.group(3):
        n = int(m.group(1)) * (1 if m.group(2).lower() == 'additional' else -1)
        out += [{'s': s, 'd': n} for s in skills_in(m.group(3)) or ['*']]
    if re.search(r'that investigator gains|^other investigators', line, re.I):
        return []  # hilft nur anderen
    return out


def label(kind, line, sk, ms):
    who = ' / '.join(DE[s] for s in sk)
    if kind in ('bonus', 'dice'):
        if len([x for x in ms if 'b' in x]) == 5:
            return '+%d auf alles' % ms[0]['b']
        if not ms:
            m = re.search(r'maximum of (\d)', line)
            return 'Höchstens %s Würfel' % m.group(1) if m else ''
        parts = []
        for x in ms:
            if 'b' in x:
                parts.append('+%d %s' % (x['b'], DE[x['s']]))
            else:
                parts.append('%s%d Würfel%s' % ('+' if x['d'] > 0 else '−', abs(x['d']), '' if x['s'] == '*' else ' ' + DE[x['s']]))
        if 'reroll' in line.lower():
            parts.append('1 Würfel neu')
        return ', '.join(parts)
    if kind == 'reroll':
        low = line.lower()
        m = re.search(r'whenever you roll a (\d)', low)
        if 'cannot reroll' in low:
            return 'Jeden Würfel nur einmal neu'
        if m:
            n = 'jede gewürfelte ' + m.group(1)
        elif 'any number' in low:
            n = 'beliebig viele Würfel'
        elif 'all of your dice' in low:
            n = 'alle Würfel'
        elif 'matching' in low:
            n = '2 gleiche Würfel'
        elif re.search(r'up to (2|two) dice', low):
            n = 'bis zu 2 Würfel'
        elif '1 other die' in low:
            n = '1 weiterer Würfel'
        else:
            n = '1 Würfel'
        return n + (' · ' + who if who else '')
    if kind == 'monster':
        low = line.lower()
        m = re.search(r"(reduce|increase) (?:the |that )?(?:monster's )?(damage and horror|horror and damage|damage|horror|toughness)"
                      r'(?: of monsters you encounter)? (by|to) (\d)', low)
        if m:
            w = {'damage': 'Schaden', 'horror': 'Schrecken', 'toughness': 'Zähigkeit'}
            what = 'Schaden und Schrecken' if ' and ' in m.group(2) else w[m.group(2)]
            return what + (' auf ' + m.group(4) if m.group(3) == 'to' else ' %s%s' % ('−' if m.group(1) == 'reduce' else '+', m.group(4)))
        if 'physical resistance' in low:
            return 'Keine physische Resistenz'
        if 'no monsters on' in low or 'ignoring monsters' in low:
            return 'Monster umgehen'
        m = re.search(r'resolve an? (\w+) test in place of', low)
        if m:
            return DE[m.group(1)] + ' statt Stärke'
    if kind == 'result':
        low = line.lower()
        m = re.search(r'(\d) (?:additional )?success(?:es)? to', low)
        if m:
            return '+%s Erfolg%s' % (m.group(1), '' if m.group(1) == '1' else 'e')
        if 'each 6' in low:
            return 'Jede 6 zählt als 2 Erfolge'
        if '4, 5, and 6' in low:
            return 'Erfolg ab 4'
        if "only 6's" in low:
            return 'Erfolg nur bei 6'
        return ('−1' if 'subtract' in low else '+1') + (' auf jeden Würfel' if 'each die' in low else ' auf 1 Würfel')
    return ''


def classify(line, spell=False, action=False):
    low = line.lower()
    exc = re.search(r'except when resolving (.*)', low)
    no = sits(exc.group(1)) if exc else []
    core = low[:exc.start()] if exc else low
    e = {}
    sit = sits(core)
    ms = mods(line)
    isact = action or low.startswith('action:')
    m = re.search(r'maximum of (\d) dice', low)
    if m:
        e['cap'] = int(m.group(1))
    if re.search(r"(reduce|increase) (the|that) (monster's |damage|horror)|physical resistance|no monsters on your space|ignoring monsters"
                 r'|in place of (the|a) strength test|not resolve the will test|monster if it has toughness', low):
        kind = 'monster'
    elif any('b' in x for x in ms):
        kind = 'bonus'
    elif ms or 'cap' in e or re.search(r'roll \d additional dice', low) and not isact:
        kind = 'dice'
    elif 'reroll' in low:
        kind = 'reroll'
    elif isact:
        kind = 'action'
    elif re.search(r'to the result|from the result|counts? as|success(es)? to (your|the) test', low):
        kind = 'result'
    elif re.search(r'would (?:spend or )?lose|prevent', low):
        kind = 'protect'
    elif re.search(r'^(after resolving (?!setup|your action)|(when|if|whenever) (you (defeat|close|pass|gain a? ?clue)|a monster is))', low):
        kind = 'after'
    else:
        kind = 'other'
    if spell and re.search(r'\btest lore', low):
        if kind in ('action', 'other'):
            kind = 'cast'
        # Schutzzauber bleiben in jeder Situation sichtbar, Kampfzauber auch beim Zaubern
        if kind != 'protect' and 'zauber' not in sit:
            sit = sit + ['zauber']
    # beim Zaubern wird Wissen geprobt, betroffen ist aber die Fertigkeit danach
    sk = [] if kind not in ('reroll', 'result') else skills_in(re.sub(r'test Lore(?:[-+]\d)?\.', '', line))
    if ms:
        sk = sorted({x['s'] for x in ms if x['s'] != '*'}, key=list(DE).index)
    e.update(k=kind)
    if sit:
        e['sit'] = sit
    if no:
        e['no'] = no
    if not isact:
        for f, pat in FIELD:
            if re.search(pat, low):
                e['f'] = f
    if sk:
        e['sk'] = sk
    if ms:
        e['m'] = ms
        if isact or re.search(OPT, low) or 'sonst' in sit:
            e['opt'] = True
        if re.search(r'space containing a gate', low):
            e['auto'] = ['tor']
    m = re.search(r'resolve an? (\w+) test in place of', low)
    if m:
        e['swap'] = m.group(1)
    if 'once per round' in low:
        e['round'] = True
    r = {}  # Wertung der Wuerfel fuer die Erfolgschance
    if '4, 5, and 6' in low:
        r['ab'] = 4
    elif "only 6's" in low:
        r['ab'] = 6
    if re.search(r'each 6 you roll .*counts as (2|two) successes', low):
        r['six'] = 2
    if 'each 1 negates 1 success' in low:
        r['one'] = -1
    if r:
        e['r'] = r
    lab = label(kind, line, sk, ms)
    if lab:
        e['l'] = lab
    return e


def effects(text, text_de='', action='', action_de='', spell=False):
    # im Wiki stecken vereinzelt geschuetzte Leerzeichen, an denen die Muster scheitern
    text, text_de, action, action_de = (x.replace('\xa0', ' ') for x in (text, text_de, action, action_de))
    en = [x.strip() for x in text.split('\n') if x.strip()]
    de = [x.strip() for x in text_de.split('\n') if x.strip()]
    if len(de) != len(en):
        de = [''] * len(en)
    rows = []
    for i, (a, b) in enumerate(zip(en, de)):
        if rows and re.match(r'then flip this card', a, re.I):
            rows[-1][1] += ' ' + a
            rows[-1][2] += ' ' + b if rows[-1][2] else ''
            continue
        rows.append(['t%d' % i, a, b, False])
    if action:
        one = lambda s: re.sub(r'^(Action|Aktion): ', '', re.sub(r'\s*\n\s*', ' ', s.strip()))
        rows.append(['a', one(action), one(action_de), True])
    out = []
    for i, a, b, act in rows:
        low = a.lower()
        if re.match(r'(when you gain this card|reckoning:|your? maximum)', low):
            continue
        e = classify(a, spell, act)
        if e['k'] == 'other' and not e.get('sit') and not re.search(KEEP, low):
            continue
        pre = 'Action: ' if act else ''
        e.update(id=i, t=pre + a)
        if b:
            e['d'] = ('Aktion: ' if act else '') + b
        out.append(e)
    return out
