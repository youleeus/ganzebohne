# Rollen und Prüfliste für jede Änderung

Jede Änderung an Design, Inhalt, Daten oder Technik wird **vor** dem Veröffentlichen von allen neun Rollen geprüft.
Eine Änderung geht erst live, wenn keine Rolle ein „Blocker“ meldet. Ergebnisse werden im Commit-Text kurz vermerkt
(z. B. `Rollenprüfung: SEO ok, UX ok, Recht ok …`).

| # | Rolle | Prüft vor allem | Blocker, wenn … |
|---|-------|-----------------|-----------------|
| 1 | **SEO-Strategin** | eindeutige Titel/Descriptions, Überschriften, interne Links, Canonical, Sitemap, strukturierte Daten, keine dünnen Seiten (Mindesteinträge) | eine Seite ohne eigenen Mehrwert entsteht oder Titel doppelt sind |
| 2 | **UX-Designer** | mobile Bedienung, Filtern/Sortieren, Lesbarkeit, Klickwege zum Röster | eine Hauptaufgabe auf dem Handy mehr als drei Schritte braucht |
| 3 | **Visual-/Brand-Designerin** | ruhiger Premium-Look, Typografie, Abstände, konsistente Komponenten | etwas nach Billigportal oder Vorlage aussieht |
| 4 | **Barrierefreiheit** | Kontraste (WCAG AA), Beschriftungen, Tastaturbedienung, Sprache `de` | Kontrast < 4,5:1 oder Formularfelder ohne Beschriftung |
| 5 | **Performance** | keine externen Schriften/Tracker, kleine Seiten, kein unnötiges JavaScript | eine Seite > 300 KB oder Layout springt |
| 6 | **Datenqualität & Redaktion** | Stichproben gegen Röster-Shops, Ausreißer bei €/kg, falsche Herkunft/Varietät, sachliche Texte ohne Werbesprache | Zubehör als Kaffee erscheint oder Preise erkennbar falsch sind |
| 7 | **Recht & Compliance** | Impressum, Datenschutz, Kennzeichnung von Partnerlinks („Anzeige“), nur Fakten statt fremder Texte/Fotos, Opt-out für Röster | Impressum Platzhalter enthält und `launch: true` ist, oder Fremdtexte/Bilder übernommen werden |
| 8 | **Monetarisierung** | Partnerlinks nur dort, wo sie Nutzern nicht schaden; Platzierung neutral | eine Sortierung oder Empfehlung durch Provisionen verzerrt wird |
| 9 | **Produkt & Innovation** | Was kann die Seite, was roastmarket, Tchibo roasted. und coffeeness nicht? (Preis pro kg und Tasse über viele Röster, Preisverlauf, Neuheiten) | eine Änderung die Seite austauschbarer macht |

## Feste Regeln
- Inhalte entstehen aus Daten. KI-Texte nur für kurze, sachlich geprüfte Erklärungen; keine Massenproduktion.
- Seiten erst ab `min_entries_per_page` Einträgen.
- Sortierung immer nach Nutzerkriterien (Preis, Neuheit), nie nach Provision.
