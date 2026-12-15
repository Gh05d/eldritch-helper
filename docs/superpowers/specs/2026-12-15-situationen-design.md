# Situationsumschalter – Design (freigegeben 2026-12-15)

**Warum:** Nach der ersten Partie war der Bogen zu unübersichtlich. Ziel: Situation antippen und sofort sehen, wie viele Würfel man pro Fertigkeit wirft und welche Effekte jetzt gelten.

**Was**
- Leiste Situation: Ort, Forschung, Tor, Expedition, Kampf, Zauber, Sonstiges (Erwerben, Zustände, Ausruhen).
- Leiste Feld: Stadt, Wildnis, Ozean (abwählbar, pro Ermittler gespeichert). Eigene Achse, weil Feld-Boni wie der von Silas in jeder Situation gelten.
- Große Zahl = alle Würfel inklusive Bonuswürfel, diese golden mit Herkunft. Kampf hebt Stärke/Wille hervor, Zauber Wissen.
- Darunter nur passende Effekte, nach Art gruppiert. Alles mit Kosten, Bedingung oder „einmal pro Runde“ zählt erst nach Antippen.
- Fähigkeiten, Geschichte, Karten und übrige Effekte eingeklappt.

**Regeln:** pro Fertigkeit nur der höchste Bonus; Bonuswürfel addieren sich; „höchstens 3 Würfel“ deckelt; mindestens 1 Würfel.

**Ansätze:** (1) Zuordnung beim Bauen in Python aus den englischen Texten – gewählt, weil prüfbar. (2) Regex erst in der App – fehleranfälliger. (3) Handpflege – bei 392 Karten zu aufwendig.

**Nicht-Ziele:** Boni von Mitspielern automatisch übertragen; Würfeln in der App.

**Aufbau:** `tools/effects.py` (Text → `fx`-Liste), `tools/test_effects.py` (Prüftabelle), `build.py` hängt `fx` an Karten, Ermittler und Geschichten, `app/index.html` wertet sie aus.
