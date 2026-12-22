// Browsertests der App: node tools/test_browser.cjs [Ordner für Screenshots]
// Eigener Webserver auf freiem Port, vier Tests parallel in getrennten Kontexten.
'use strict';
process.env.PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS = '1'; // sonst sieht route() die Abrufe des Service Workers nicht
const http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium } = require(process.env.PLAYWRIGHT || '/home/pascal/.local/share/pnpm/global/5/.pnpm/playwright@1.51.0/node_modules/playwright');
const APP = path.join(__dirname, '..', 'app'), SHOTS = process.argv[2];
const MIME = { '.html': 'text/html', '.json': 'application/json', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const server = http.createServer((q, r) => {
  const n = path.basename(new URL(q.url, 'http://x').pathname) || 'index.html', f = path.join(APP, n);
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(r);
});

const state = p => p.evaluate(() => JSON.parse(localStorage['eh-state']));
const add = async (p, n) => { await p.click('#tabs [data-a=pick]'); await p.locator('[data-a=newchar]', { hasText: n }).click(); };
const shot = (p, n) => SHOTS && p.screenshot({ path: path.join(SHOTS, n + '.png') });
const load = async (p, s) => { await p.evaluate(s => localStorage['eh-state'] = JSON.stringify(s), s); await p.reload(); await p.waitForSelector('.sk'); };
// alle Ermittler × Situationen × Geschichte: keine kaputten Texte, kein Querscrollen, nichts läuft in schmalen Kacheln über
const sweep = (p, extra = {}, mod = {}) => p.evaluate(([extra, mod]) => {
  const bad = []; pm = mod;
  for (const i of DB.investigators) for (const story of [undefined, 'reward', 'cons']) for (const [k] of SITS) {
    const s = i.setup;
    S = { chars: [{ id: 'a', inv: i.name, imp: { ...s.imp }, hp: 1, san: 1, tok: { ...s.tok, clue: 12 }, todo: s.note.length ? s.note : undefined, story, fx: {}, ...extra, cards: [...(extra.cards || []), ...s.cards] }], cur: 'a', sit: k };
    render();
    const over = [...document.querySelectorAll('.pm,.tok,.tok div')].some(x => x.scrollWidth > x.clientWidth + 1);
    const low = [...document.querySelectorAll('.sk .v')].some(x => !(+x.innerText >= 1));
    if (over || low || /undefined|NaN|\[object/.test(document.body.innerText) || document.documentElement.scrollWidth > innerWidth) bad.push([i.name, k, story, over, low].join(' '));
  }
  return bad;
}, [extra, mod]);

const TESTS = {
  async 'Spielstart, Abrechnung, Rückgängig'(p) {
    await add(p, 'Rex Murphy');
    let s = await state(p);
    assert.deepEqual(s.chars[0].cards, ['asset:Lucky Talisman', 'condition:Cursed']);
    assert(await p.locator('.start').isVisible());
    await p.click('[data-a=todo]'); assert.equal(await p.locator('.start').count(), 0);
    await add(p, 'Tommy Muldoon'); assert.equal((await state(p)).chars[1].imp.will, 1);
    await add(p, 'Skids');
    await p.click('[data-a=reck]'); assert.equal(await p.locator('.reck .chip').count(), 2);
    await p.locator('.reck .chip').first().click(); assert.equal(await p.locator('.reck .used').count(), 1);
    await shot(p, 'abrechnung'); await p.click('[data-a=close]');
    await p.click('[data-a=round]'); assert.deepEqual((await state(p)).reck, {});
    await p.click('[data-a=undo]'); assert.equal(Object.keys((await state(p)).reck).length, 1);
    // Ablegen samt Häkchen, Rückgängig stellt Position und Häkchen her
    await p.locator('#tabs button', { hasText: 'Rex' }).click();
    await p.click('[data-a=reck]'); await p.locator('.reck .chip', { hasText: 'Verflucht' }).click(); await p.click('[data-a=close]');
    await p.evaluate(() => { document.querySelector('details[data-k=cards]').open = true; });
    await p.locator('[data-a=card]', { hasText: 'Verflucht' }).click(); await p.click('[data-a=rm]');
    s = await state(p); assert.equal(s.chars[0].cards.length, 1); assert.equal(Object.keys(s.reck).length, 1);
    await p.click('[data-a=undo]'); s = await state(p);
    assert.equal(s.chars[0].cards[1], 'condition:Cursed'); assert.equal(Object.keys(s.reck).length, 2);
    await p.click('[data-a=del]'); await p.click('[data-a=del]'); assert.equal((await state(p)).chars.length, 2);
    await p.click('[data-a=undo]'); s = await state(p); assert.equal(s.chars[0].inv, 'Rex Murphy'); assert.equal(s.cur, s.chars[0].id);
    // alter Spielstand ohne neue Felder, zwei Kopien zählen einzeln
    await load(p, { chars: [{ id: 'x', inv: 'Lily Chen', imp: {}, hp: 5, san: 5, cards: ['spell:Alter Fate', 'condition:Poisoned', 'condition:Poisoned'], fx: {} }], cur: 'x', sit: 'ort' });
    await p.click('[data-a=reck]'); assert.equal(await p.locator('.reck .chip').count(), 3); await p.click('[data-a=close]');
    assert.deepEqual(await sweep(p), []);
  },

  async 'Erfolgschance und Bild-Cache'(p, cx, errs) {
    const calc = (inv, cards, sit, fx = {}, story) => p.evaluate(([inv, cards, sit, fx, story]) => {
      S = { chars: [{ id: 'a', inv, imp: {}, hp: 3, san: 3, cards, fx, story }], cur: 'a', sit }; render();
      const ch = cur(), f = effects(ch), o = {};
      for (const [s] of SK) { const n = skill(ch, s, f).total, c = chance(ch, s, n, f); o[s] = { n, pct: c.pct, avg: c.avg }; }
      return o;
    }, [inv, cards, sit, fx, story]);
    // Gegenprobe: alle möglichen Würfe durchzählen
    const brute = (n, ab, six, one) => {
      let h = 0, a = 0; const N = 6 ** n;
      for (let i = 0; i < N; i++) { let x = i, t = 0; for (let k = 0; k < n; k++) { const w = x % 6 + 1; x = Math.floor(x / 6); t += w === 6 ? six : w >= ab ? 1 : w === 1 ? one : 0; } if (t > 0) { h++; a += t; } }
      return { pct: Math.min(99, Math.round(h / N * 100)), avg: a / N };
    };
    const chk = (g, ab, six = 1, one = 0) => { const e = brute(g.n, ab, six, one); assert.equal(g.pct, e.pct); assert(Math.abs(g.avg - e.avg) < 1e-9); };
    const all = (r, ab) => Object.values(r).forEach(g => chk(g, ab));
    all(await calc('Lily Chen', [], 'ort'), 5);
    all(await calc('Lily Chen', ['condition:Blessed'], 'ort'), 4);
    all(await calc('Lily Chen', ['condition:Cursed'], 'zauber'), 6);
    all(await calc('Lily Chen', ['condition:Cursed', 'condition:Blessed'], 'ort'), 5);
    const [bk, bfx] = await p.evaluate(() => { const c = DB.cards.find(c => c.name === 'Blunderbuss'); return [key(c), key(c) + '#' + c.fx[0].id]; });
    let r = await calc('Lily Chen', [bk], 'kampf'); chk(r.strength, 5); const n0 = r.strength.n;
    r = await calc('Lily Chen', [bk], 'kampf', { [bfx]: 1 }); assert.equal(r.strength.n, n0 + 2); chk(r.strength, 5, 2, -1); chk(r.will, 5);
    await shot(p, 'kampf');
    chk((await calc('Agnes Baker', [], 'zauber', {}, 'reward')).lore, 5, 2);
    chk((await calc('Agnes Baker', [], 'ort', {}, 'reward')).lore, 5);
    assert.deepEqual(await sweep(p, { cards: ['condition:Blessed'] }), []);
    assert.deepEqual(errs, []); errs.length = 0;
    // Service Worker: Fehlerantwort nicht behalten, geglückte schon, alter Cache weg
    await p.evaluate(async () => {
      await caches.open('eh-img'); await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready;
      if (!navigator.serviceWorker.controller) await new Promise(r => navigator.serviceWorker.addEventListener('controllerchange', r, { once: true }));
    });
    let fail = true;
    const png = fs.readFileSync(path.join(APP, 'icon-192.png')), cors = { 'access-control-allow-origin': '*' };
    await cx.unroute('**/static.wikia.nocookie.net/**');
    await cx.route('**/static.wikia.nocookie.net/**', x => fail ? x.fulfill({ status: 500, headers: cors, body: 'x' }) : x.fulfill({ status: 200, headers: cors, contentType: 'image/png', body: png }));
    const url = await p.evaluate(() => thumb(DB.investigators[3].img, 137));
    const img = u => p.evaluate(u => new Promise(r => { const i = new Image(); i.onload = () => r(true); i.onerror = () => r(false); i.src = u; }), u);
    const has = () => p.evaluate(async u => { for (const k of await caches.keys()) if (k.startsWith('eh-img') && await (await caches.open(k)).match(u)) return true; return false; }, url);
    assert.equal(await img(url), false); assert.equal(await has(), false);
    fail = false; assert.equal(await img(url), true);
    for (let i = 0; i < 20 && !await has(); i++) await p.waitForTimeout(100);
    assert.equal(await has(), true);
    fail = true; assert.equal(await p.evaluate(async u => (await fetch(u, { mode: 'no-cors' })).status, url), 200);
    assert(!(await p.evaluate(() => caches.keys())).includes('eh-img'));
    errs.length = 0; // die absichtlichen 500er
  },

  async 'Zu- und Abschlag der Probe'(p) {
    const ch = (id, inv) => ({ id, inv, imp: {}, hp: 3, san: 3, cards: [], fx: {} });
    await load(p, { chars: [ch('a', 'Lily Chen'), ch('b', 'Rex Murphy')], cur: 'a', sit: 'kampf' });
    const tile = s => p.locator('.sk', { has: p.locator(`[data-a=pm][data-s=${s}]`) });
    const val = async s => +(await tile(s).locator('.v').innerText());
    const tap = async (s, n) => { for (let i = 0; i < n; i++) await p.click(`[data-a=pm][data-s=${s}]`); };
    assert.equal(await val('strength'), 4); assert.equal(await val('will'), 3);
    const seen = []; for (let i = 0; i < 6; i++) { await tap('strength', 1); seen.push(await val('strength')); }
    assert.deepEqual(seen, [3, 2, 1, 5, 6, 4]);
    await tap('strength', 2); await tap('will', 1);
    assert.deepEqual([await val('strength'), await val('will'), await val('observation')], [2, 2, 2]);
    assert((await tile('strength').locator('.ch').innerText()).startsWith('56 %'));
    await p.click('[data-a=sit][data-m=ort]'); assert.equal(await val('strength'), 4);
    // mindestens 1 Würfel gilt erst nach dem Abschlag
    await tap('lore', 3); assert.equal(await val('lore'), 1); await shot(p, 'probe');
    await tap('lore', 2); await p.evaluate(() => { cur().imp.lore = -2; render(); }); assert.equal(await val('lore'), 2);
    await p.locator('#tabs button', { hasText: 'Rex' }).click(); assert.equal(await p.locator('.pm.on').count(), 0);
    await tap('will', 1); await p.reload(); await p.waitForSelector('.pm'); assert.equal(await p.locator('.pm.on').count(), 0);
    assert.deepEqual(await sweep(p, {}, { lore: -3, influence: -3, observation: -3, strength: -3, will: -3 }), []);
  },

  async 'Marker'(p) {
    const n = async k => +(await p.locator(`.tok[data-t=${k}] b`).innerText()), btn = (k, d) => p.locator(`.tok[data-t=${k}] [data-d="${d}"]`);
    await add(p, 'Daniela Reyes'); assert.equal(await n('clue'), 1); assert.equal(await n('res'), 1); assert.equal(await p.locator('.start').count(), 0);
    await btn('res', 1).click(); assert.equal(await n('res'), 2); assert(await btn('res', 1).isDisabled());
    for (let i = 0; i < 11; i++) await btn('clue', 1).click();
    assert.equal(await n('clue'), 12); await shot(p, 'marker');
    await add(p, 'Jenny Barnes'); assert.equal(await n('ship'), 1);
    await btn('train', 1).click(); assert(await btn('train', 1).isDisabled() && await btn('ship', 1).isDisabled());
    await btn('ship', -1).click(); assert(await btn('ship', -1).isDisabled()); assert(await btn('train', 1).isEnabled());
    await p.reload(); await p.waitForSelector('.tok'); assert.equal(await n('train'), 1);
    await p.locator('#tabs button', { hasText: 'Daniela' }).click(); assert.equal(await n('clue'), 12);
    // Spielstand von vor den Markern
    await load(p, { chars: [{ id: 'x', inv: 'Lily Chen', imp: {}, hp: 5, san: 5, cards: [], fx: {}, todo: ['1 Hinweis'] }], cur: 'x', sit: 'ort' });
    assert.equal(await n('clue'), 0); await btn('clue', 1).click(); assert.equal(await n('clue'), 1);
  },
};

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const url = `http://127.0.0.1:${server.address().port}/`;
  const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome' });
  const svg = fs.readFileSync(path.join(APP, 'icon.svg'));
  const res = await Promise.all(Object.entries(TESTS).map(async ([name, fn]) => {
    const cx = await b.newContext({ viewport: { width: 390, height: 844 } });
    // Kartenbilder nicht wirklich laden: schneller und unabhängig vom Wiki
    await cx.route('**/static.wikia.nocookie.net/**', x => x.fulfill({ contentType: 'image/svg+xml', headers: { 'access-control-allow-origin': '*' }, body: svg }));
    const p = await cx.newPage(), errs = [];
    p.setDefaultTimeout(10000);
    p.on('console', m => m.type() === 'error' && errs.push(m.text())); p.on('pageerror', e => errs.push(String(e)));
    try {
      await p.goto(url); await p.waitForSelector('#main [data-a=pick]');
      await fn(p, cx, errs); assert.deepEqual(errs, []);
      console.log('ok     ' + name); return true;
    } catch (e) { console.log('FEHLER ' + name + '\n' + (e.stack || e)); return false; }
  }));
  await b.close(); server.close(); server.closeAllConnections();
  process.exitCode = res.every(Boolean) ? 0 : 1;
})().catch(e => { console.error(e); process.exit(1); });
