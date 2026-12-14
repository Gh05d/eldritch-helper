# Ermittlerbogen

Inoffizielles Fan-Hilfsmittel für das Brettspiel Eldritch Horror: Ermittler wählen, Karten per Suche (deutsch/englisch) hinzufügen, Fertigkeitswerte je Situation ablesen.

- `app/` – statische PWA (kein Build)
- `tools/scrape.py` – holt die Kartenseiten aus dem [Eldritch Horror Wiki](https://eldritchhorror.fandom.com) nach `data/raw.json`
- `tools/build.py` – baut daraus `app/cards.json` (deutsche Suchnamen aus `data/de-names.json`)

Kartentexte stammen aus dem Wiki (CC BY-SA); Bilder werden von dort geladen und liegen nicht im Repo. Eldritch Horror ist eine Marke von Fantasy Flight Games; kein offizielles Produkt.
