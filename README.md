# GanzeBohne.de

Unabhängiger Preisvergleich für ganze Bohnen von Spezialitätenröstern.

- `config/roasters.json` – Liste der Röster (Shopify-Shops)
- `config/site.json` – Einstellungen, Impressum, Affiliate-Links, `launch` (erst `true` setzen, wenn das Impressum ausgefüllt ist)
- `scripts/fetch.py` – liest wöchentlich die öffentlichen Produktdaten (nur Fakten)
- `scripts/build.py` – baut die statische Seite nach `dist/`
- `.github/workflows/update.yml` – läuft jeden Montag automatisch und veröffentlicht auf GitHub Pages

Lokal: `pip install jinja2 && python scripts/fetch.py && python scripts/build.py`

Affiliate-Link für einen Röster eintragen (Beispiel in `site.json`):
`"affiliate": {"19grams": "https://partnerlink.example/?url={url}"}` – der Schlüssel ist der Röster-Slug.
