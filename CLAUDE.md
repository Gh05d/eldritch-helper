# CLAUDE.md

Ermittlerbogen für Eldritch Horror: statische PWA ohne Build-Schritt, live auf https://gh05d.github.io/eldritch-helper/. Push auf `main` = Deploy (Workflow `pages.yml`, liefert `app/` aus).

## Daten

- `python3 tools/scrape.py` – Wikitext aller Karten/Ermittler aus eldritchhorror.fandom.com nach `data/raw.json` (gitignored).
- `python3 tools/build.py` – baut `app/cards.json` aus raw.json + `data/de-names.json` (deutsche Suchnamen, großteils geraten) + `data/tr-out-*.json` (deutsche Texte).
- `python3 tools/scrape.py stories` – nur die persönlichen Geschichten (Masks of Nyarlathotep) nach `data/raw-stories.json` (gitignored); `build.py` hängt sie als `story` an den Ermittler. Ihre Vorlagen `tr-in-4/5` enthalten schon die `fix`-Ersetzungen, deshalb wendet der Build diese bei Geschichten vor dem Abgleich an.
- Übersetzungen greifen nur, wenn der englische Text noch dem in `data/tr-in-*.json` entspricht. Ändert sich die Textbereinigung in `clean()`, fallen Karten still auf Englisch zurück → Build-Ausgabe „uebersetzt: karten N“ prüfen. Kosmetische Ersetzungen deshalb in der `fix`-Liste nach dem Übersetzen, nicht in `clean()`.
- Situationen: `tools/effects.py` ordnet jede Textzeile (englisch) einer Liste `fx` zu: Situation (`sit`/`no`), Feld (`f`), Fertigkeiten, Bonus/Würfel (`m`), `opt` (zählt erst nach Antippen), `round`. Die App rechnet nur noch mit `fx`; `bonuses()` in `build.py` dient der Übersetzung und als Gegenprobe im Test.
- `setup` am Ermittler (Startkarten, feste Verbesserung, Marker `tok`, Rest als `note`) und `reck` an Karten bzw. `textReck`/`rewardReck`/`consReck` an Geschichten entstehen in `build.py`. Abrechnungen stehen teils nur im Fließtext („Reckoning:“). Nicht zuordenbare Startausrüstung bricht den Build ab.
- Nach jedem Build `python3 tools/test_effects.py` laufen lassen; `--liste` zeigt die ganze Zuordnung zum Gegenlesen. Im Wiki-Text stecken geschützte Leerzeichen, `effects()` ersetzt sie.
- Nach Änderungen an `effects.py` `--liste` vorher/nachher vergleichen und die Unterschiede lesen: Der Test kennt nur bekannte Fälle. Jeden Fund dort als Prüffall ergänzen.

## Fallen

- Spielregeln vor dem Einbau in der Wiki-API nachschlagen (`api.php?action=query&prop=revisions&titles=Tests|Focus|…`, nennt Seiten im Referenzhandbuch); Monsterwerte über `Category:Monsters`.
- Kartenbilder werden von static.wikia.nocookie.net geladen und brauchen einen Referer: ohne (z. B. `referrerpolicy="no-referrer"`) kommt 403 mit CORP-Block.
- Regel im Rechner: pro Fertigkeit zählt nur der höchste Bonus, Verbesserungsmarker und alle Bonuswürfel addieren sich dazu. Mindestens 1 Würfel (Wiki-Seite „Tests“, verweist auf Referenzhandbuch S. 11): gilt erst nach dem Zu-/Abschlag der Probe (`pm`, je Fertigkeit, weil Monster Stärke und Wille verschieden ändern; nicht gespeichert, Situations- oder Ermittlerwechsel setzt zurück).
- Marker `ch.tok`, Obergrenzen laut Wiki: Fokus 2, Ressourcen 2, Zug- und Schiffstickets zusammen 2, Hinweise unbegrenzt.
- Erfolgschance (`chance()`): rechnet mit `r` an den Effekten (`ab` = Erfolg ab, `six`/`one` = Erfolge pro 6/1), ohne Neuwürfe, „+1 auf 1 Würfel“ und „+1 Erfolg“.
- Service Worker testen: auf localhost `sw.js` von Hand registrieren; Playwright fängt dessen Abrufe nur mit `PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS=1` ab.
- Spielstand: `localStorage['eh-state']`. Häkchen in `ch.fx[<Karten-Key>#<Zeilen-id>]`: 1 = zählt mit, 2 = benutzt. Situationswechsel löscht sie absichtlich nicht (kurzes Nachsehen), nur „Neue Runde“.
- Abrechnungs-Häkchen: `S.reck[<Ermittler-id>|<Karten-Key>|<Kopie>]`. „Rückgängig“ (`toast()`) stellt gezielt nur das Gelöschte wieder her, nicht den ganzen Spielstand.
- Offen: Bonuswürfel von Mitspielern auf demselben Feld werden nicht eingerechnet.

## Testen

- `node tools/test_browser.cjs [Ordner für Screenshots]` nach jeder Änderung an `app/` (~25 s, vier Tests parallel, eigener Webserver, Kartenbilder ersetzt). Neue Funktion = neuer Eintrag in `TESTS`; `sweep()` prüft alle Ermittler × Situationen. Playwright-Pfad (global, pnpm) und Chrome stehen oben im Skript, änderbar per `PLAYWRIGHT`/`CHROME`.
- Beschriftungen in schmalen Kacheln: `scrollWidth > clientWidth` am innersten Element prüfen, nicht an der Kachel, und den Screenshot ansehen.
- `cd app && python3 -m http.server 8765 --bind 127.0.0.1`, dann per Playwright durchklicken (Ermittler wählen, Karten suchen, jede Situation und jedes Feld) und prüfen, dass Bilder laden und die Konsole leer bleibt.
- Schneller als Klicken: Spielstand per `localStorage` setzen und neu laden, dann die Zahlen in `.sk .v` prüfen. Handybreite 390 px, kein Querscrollen. Danach alle Ermittler × `SITS` per `render()` auf `undefined`/`NaN` prüfen.
- Nach dem Push erscheint der Lauf erst nach einigen Sekunden in `gh run list` → nach `headSha` suchen und wiederholen. Scheitert er mit „Found 0 artifact(s)“ (GitHub-Fehler, deshalb zwei Jobs in `pages.yml`): `gh run rerun <id>`.
- Nach dem Deploy `index.html`, `cards.json` und `sw.js` live mit `?v=<commit>` abrufen und mit `app/` vergleichen (`cmp`).
