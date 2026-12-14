# CLAUDE.md

Ermittlerbogen für Eldritch Horror: statische PWA ohne Build-Schritt, live auf https://gh05d.github.io/eldritch-helper/. Push auf `main` = Deploy (Workflow `pages.yml`, liefert `app/` aus).

## Daten

- `python3 tools/scrape.py` – Wikitext aller Karten/Ermittler aus eldritchhorror.fandom.com nach `data/raw.json` (gitignored).
- `python3 tools/build.py` – baut `app/cards.json` aus raw.json + `data/de-names.json` (deutsche Suchnamen, großteils geraten) + `data/tr-out-*.json` (deutsche Texte).
- `python3 tools/scrape.py stories` – nur die persönlichen Geschichten (Masks of Nyarlathotep) nach `data/raw-stories.json` (gitignored); `build.py` hängt sie als `story` an den Ermittler. Ihre Vorlagen `tr-in-4/5` enthalten schon die `fix`-Ersetzungen, deshalb wendet der Build diese bei Geschichten vor dem Abgleich an.
- Übersetzungen greifen nur, wenn der englische Text noch dem in `data/tr-in-*.json` entspricht. Ändert sich die Textbereinigung in `clean()`, fallen Karten still auf Englisch zurück → Build-Ausgabe „uebersetzt: karten N“ prüfen. Kosmetische Ersetzungen deshalb in der `fix`-Liste nach dem Übersetzen, nicht in `clean()`.
- Boni: `bonuses()` erkennt „+N Skill“ pro Satz; `cond` = always/combat/spell/other. „other“ wird in der App zum Schalter. Sätze mit „once per round“ bekommen `round: true` und sind ebenfalls Schalter; der Knopf „Neue Runde“ setzt sie und die als benutzt markierten Würfel-Effekte zurück.

## Fallen

- Kartenbilder werden von static.wikia.nocookie.net geladen und brauchen einen Referer: ohne (z. B. `referrerpolicy="no-referrer"`) kommt 403 mit CORP-Block.
- Regel im Rechner: pro Fertigkeit zählt nur der höchste Bonus, Verbesserungsmarker addieren sich dazu.

## Testen

- `cd app && python3 -m http.server 8765 --bind 127.0.0.1`, dann per Playwright durchklicken (Ermittler wählen, Karten suchen, Kampfmodus) und prüfen, dass Bilder laden und die Konsole leer bleibt.
