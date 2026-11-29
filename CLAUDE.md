# Hinweise für Claude

- Projekt: unabhängiger Preisvergleich für ganze Bohnen (ganzebohne.de), statisch, gebaut mit `scripts/build.py`, Daten von `scripts/fetch.py`, wöchentlich via GitHub Actions.
- Vor JEDER Änderung: alle Rollen aus `ROLLEN.md` durchgehen. Nichts veröffentlichen, solange eine Rolle einen Blocker meldet. Ergebnis kurz im Commit-Text nennen.
- Lokal testen: `python3 scripts/build.py` (mit Beispieldaten in einer Kopie, nie Beispieldaten committen).
- Sprache der Seite und Commits: Deutsch.
