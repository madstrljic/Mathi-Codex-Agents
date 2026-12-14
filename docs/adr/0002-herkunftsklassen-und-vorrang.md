# 0002 Herkunftsklassen und Vorrang

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag.

## Herkunft

Eigenes Konzept des Katalogs. Anlass ist die Kopie aus ADR 0001. Die Trennung von dokumentierten und weiteren Skills folgt `.claude-plugin/plugin.json` am Pin.

## Entscheidung

`upstream/mattpocock-skills/zuordnung.toml` führt je Skillordner einen Eintrag mit diesen Feldern.

| Feld | Werte | Prüfung |
| --- | --- | --- |
| `pfad` | Ordner relativ zur Kopie | Genau die Ordner mit `SKILL.md` im Bestand |
| `dokumentiert` | `true`, `false` | Gleich der Nennung in `plugin.json` |
| `aufruf` | `nutzer`, `modell` | `nutzer` genau bei `disable-model-invocation: true` im Frontmatter |
| `gruppe` | Gruppe der Übersichtsseite oder Sammelordner | ausgefüllt |
| `klasse` | `original`, `anpassung`, `inspiration` | bei `anpassung` und `inspiration` nennt `lokal` den Baustein |
| `einsatz` | `setup`, `auf-auftrag`, `ersetzt` | `setup` genau dann, wenn ein Manifest das Original wählt |
| `lokal` | Katalogpfad | Datei existiert |
| `regel` | ein Satz | ausgefüllt |

Ein Original wird nie bearbeitet. Braucht ein Schritt eine andere Regel, steht sie im lokalen Baustein, der das Original aufruft. Eine **Anpassung** ersetzt das Original nur, wenn es unter den Katalogregeln nicht unverändert ausführbar ist. Eine **Inspiration** ist ein eigener Baustein mit eigenem Aufbau.

Bei Widerspruch gilt die Projektregel vor der Katalogregel vor dem Original.

`implement` und `pr` bleiben Original. Der Entwurf sah sie als Anpassung und Inspiration vor. Beide sind unverändert ausführbar. `implement` committet lokal. `pr` ist am Pin eine Vorlage für einen Text und öffnet nichts. Die lokalen Regeln dazu stehen in der Rolle Implementierer.

## Alternativen

- **Originale im Katalog nachbearbeiten.** Verworfen. Jeder Pin-Wechsel wäre ein Merge von Hand, und die Herkunft einer Zeile wäre nicht mehr prüfbar.
- **Alle Originale neu schreiben.** Verworfen. Der Nutzer will die Features der Quelle, und ein Update soll sie nachziehen.
- **Klasse nur in der Dokumentation.** Verworfen. Ohne Prüfung veraltet die Tabelle beim ersten Pin-Wechsel.

## Folgen

- Ein neuer Skill der Quelle lässt den Check scheitern, bis er eingeordnet ist.
- Zwei Originale sind ersetzt: `setup-matt-pocock-skills` und `ask-matt`. Siehe ADR 0003 und 0009.
- Die Zuordnung ist die einzige Stelle, an der die Einordnung steht. Das Konzept zitiert sie.
