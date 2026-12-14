# 0007 Ein Ort je Entscheidung

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag.

## Herkunft

- Pin: `skills/engineering/domain-modeling/SKILL.md` mit `ADR-FORMAT.md` und `GLOSSARY-FORMAT.md`. `skills/engineering/setup-matt-pocock-skills/domain.md` nennt `GLOSSARY.md` und `docs/adr/` als Ablage.
- Katalog: `setups/architektur/knowledge/archiv.md` und `entscheidung.md` beschreiben das Architekturarchiv im Projekt.
- Katalog: `docs/architektur/workflow-vergleich.md`, Abschnitt zu verworfenen Fortsetzungsvarianten. Eine getrennte Fortsetzungsakte senkte die Lesearbeit nicht.

## Entscheidung

Jede Entscheidung steht an genau einem Ort. `setups/entwicklung/knowledge/akten.md` nennt ihn.

| Art | Ort | Wer schreibt |
| --- | --- | --- |
| Begriff | `GLOSSARY.md` | wer `domain-modeling` ausführt |
| Entscheidung zu Produkt oder Code | `docs/adr/` | wer `domain-modeling` ausführt |
| Architekturentscheidung in einem Bereich mit Mandat | Architekturarchiv | der zuständige Architekt |
| Antwort auf eine Frage im Ticket | Ticket, `## Comments` oder `## Answer` | wer das Ticket führt |
| Lieferstand und Voten | `.scratch/<feature>/aenderung.md` | Implementierer |

Berührt eine Entscheidung zwei Orte, steht sie am Ort ihres Eigentümers. Der andere Ort verweist darauf. Der Änderungsrecord enthält nur Verweise, Stände und Belege.

Eine eigene Fortsetzungsakte gibt es nicht. Wer fortsetzt, liest Spec, Tickets und Änderungsrecord. `handoff` bleibt für die Übergabe eines laufenden Gesprächs.

## Alternativen

- **Alle Entscheidungen in `docs/adr/`.** Verworfen. Das Architekturarchiv hat eigene Eigentümer und einen eigenen Lebenslauf.
- **Alle Entscheidungen im Architekturarchiv.** Verworfen. Das Setup `entwicklung` muss ohne Partner nutzbar sein.
- **Entscheidungen im Änderungsrecord sammeln.** Verworfen. Sie wären nach Abschluss des Features nicht mehr auffindbar.

## Folgen

- Die Akten wachsen an bekannten Stellen. Ein Verweis ersetzt die Wiederholung.
- Der Check prüft diese Regel nicht. Die Szenarien verlangen die Fortschreibung.
