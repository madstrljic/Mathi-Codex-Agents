# ADR 0013: Verantwortung am Integrationsstand

**Status:** Zur Prüfung. Beauftragte Versuchskorrektur zum gesperrten Kandidaten `c5e5e97`. Kein Freigabeanspruch; die Sperre bleibt bis zu drei neuen Schlussvoten am neuen Diff.

## Anlass
An `c5e5e97` fehlten ein Erzeuger des Zusammenführungstickets und ein zulässiger Platz für Eigentümereinträge vor `I`; alle drei Schlussvoten lauten `abweichung`. Rotes T2 stammte aus Fixture-Dateinamen, nicht aus dem Layout.

## Quelle und Stand
- Inspiration: [mattpocock `implement-spec`](../../upstream/mattpocock-skills/skills/engineering/implement-spec/SKILL.md), als Vorlage für die Arbeitsteilung.
- Praxisbeleg: P5 (im lokalen Prüfarchiv) und Nachabnahme zu `c5e5e97` (im lokalen Prüfarchiv).
- Autorisierung: Nutzerauftrag zur Katalogänderung vom 10.12.2026, Wortlaut in `auftrag.json` (im lokalen Prüfarchiv); beauftragtes Ticket 01 (im lokalen Prüfarchiv), dort wird nach `I` auch der Abschlussbeleg geführt. Abnahme steht aus.
- Katalogbasis `c42ca2167a74807c5ccd18b56bbf990e1c572635`; Normtext `setups/entwicklung/knowledge/akten.md`.

## Entscheidung
Nur eine ausdrückliche parallele Zuweisung aktiviert die Schnittstelle. Vorher legt der Auftragslotse genau ein nummeriertes, unabhängig startbares Zusammenführungsticket für einen bestehenden Merger an, mit Verweisen auf Quelltickets und Basis, ohne zyklische Blocker. Parallele Implementierer pflegen nur eigenes Ticket und `.scratch/<feature>/aenderung/<NN>.md`. Der Integrator führt zusammen, lässt die zuständigen Eigentümer vor `I` pflegen und nimmt ihre Beiträge in den integrierten Commit auf, friert `I` ein und holt drei Voten am Diff `B..I`, die jedes getragene Ticket nennen. Nach `I` nur Abschlussbelege unter `.scratch/<feature>/`, sonst neues Ziel mit neuen Voten.

## Alternativen
Pflege nach dem Votum mit Blobnachweis: verworfen, weil das Ziel vom Votenstand abweicht.

## Folgen und Offenes
Bei sequenzieller Lieferung bleibt das Aktenlayout erhalten. Auch dort liegt fachlich erforderliche Eigentümerpflege vor dem Stand der Schlussvoten. Den Prüfstand von T5, T6 und dem Szenariopaar führt das oben verlinkte Ticket.
