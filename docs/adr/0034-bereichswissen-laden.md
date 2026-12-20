# 0034 · Bereichswissen laden statt Bereichsinstanzen starten

17. Dezember 2026 · Entscheidung der Katalogpflege zum Nutzerauftrag zur Arbeit mit Claude Code. Gilt für Architektur und Entwicklung. Ändert die Lieferzeile aus 0014 (`docs/adr/0014-wirkung-und-pr-kette.md`) und die Besetzung aus 0033 (`docs/adr/0033-fachsitzungen.md`). Beide bleiben im Übrigen gültig.

## Anlass

Bisher prüfte pro betroffenem Bereich und Ebene eine eigene Instanz. Jede las Projektregeln, Katalog, Rolle, Skill und Akte neu und gab ein Votum zurück, das die Leitung wieder einlas. Der Aufwand wuchs mit betroffenen Bereichen, Ebenen und Runden. In der ersten Projektlieferung war das zu ressourcenintensiv.

## Entscheidung

- Die Bereichsakten bleiben die strukturierte Ablage je Bereich: Lastenheft, Kriterien, Gegenproben und Entscheidungen. Karte und Ordner bleiben, wie sie sind. Querbezüge führt weiter der Wirkungsindex.
- **Sichtwechsel.** Die Solution beantwortet Bereichsfragen im eigenen Kontext. Sie lädt die Rolle des Bereichsarchitekten und die Akte des Bereichs, entscheidet in dessen Mandat und pflegt die Akte. Aussteller ist „Solution im Sichtwechsel <Bereichs-ID>“. Der Befund ist eine Eigenprüfung, kein unabhängiges Votum.
- Widersprechen sich die Gegenproben zweier Akten, entscheidet die Solution im Mandat. Ändert die Lösung eine Produktzusage, geht die Frage über den Lotsen an den Nutzer.
- Eine eigene Instanz startet nur für die unabhängige Schlussprüfung je Gesamtlieferung oder PR, für den Rechercheur oder auf ausdrücklichen Wunsch des Nutzers.
- Die Schlussprüfung ist genau eine frische Instanz je Lieferung. Sie prüft am selben `B..I` alle betroffenen Wege vom Eigentümer bis zur Solution in der Reihenfolge der Wirkungsprüfung. Sie lädt je Bereich Mandat und Akte selbst und gibt je Prüfweg einen Befund ab.
- Die Solution läuft je Arbeitskopie als eine Fachsitzung nach 0033 weiter. Neue Bereichsfachsitzungen entfallen. Bestehende liefern nur noch offene Rückgaben und werden dann stillgelegt.

## Warum

Eine geladene Akte kostet nur die Akte. Die Unabhängigkeit, die bisher die Kette je Ebene erzeugte, bleibt dort erhalten, wo sie Fehler fängt: am fixierten Lieferstand. Ein Agent, der Entscheidung und Prüfung in einem Kontext hält, bestätigt sich selbst. Deshalb bleibt die Schlussprüfung getrennt.

Grenze: Zwischen Planung und Lieferung gibt es keinen zweiten Blick mehr. Eine Fehlentscheidung der Solution fällt erst in der Schlussprüfung auf und kostet dann eine Korrekturrunde. Das gilt auch für das Systemveto aus ARCH-CONSENT-001: Bis zur Schlussprüfung stellt die Solution Systemzustimmung und eigenes Votum aus. Diesen Rest nimmt der Auftrag bewusst in Kauf. Die Schlussprüfung ermittelt ihren Umfang deshalb selbst aus Diff und Wirkungsgraph. Häufen sich solche Rückläufer, ergänzt eine frische Frühprüfung nur für gemeinsame Verträge die Regel, statt zur Kette pro Ebene zurückzukehren.

## Nachweis und Rückweg

Das Szenario `setups/architektur/scenarios/sichtwechsel.toml` prüft Normalfall und Gegenprobe. Die Fachsitzungsszenarien `setups/architektur/scenarios/fachsitzung.toml` und `setups/entwicklung/scenarios/fachsitzung.toml` erwarten keine neue Bereichsinstanz mehr. Ein Tokengewinn braucht einen eigenen Vergleich: Am nächsten Ticket werden Starts, Fortsetzungen und Verbrauch gegen den bisherigen Lauf gezählt.

Rückweg: Diese Entscheidung zurücknehmen. Dann gelten die Lieferzeile aus 0014 und die Besetzung aus 0033 wieder vollständig. Matt Pococks Originale bleiben unverändert.
