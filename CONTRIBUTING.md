# Änderungen am Katalog

## Bevor du änderst

Arbeite im vertrauenswürdigen Katalog-Checkout. Lies [AGENTS.md](AGENTS.md), das [Manifest der Katalogpflege](setups/repo-pflege/setup.toml) und dessen Einstieg. Prüfe `git status -sb`. Notiere den vollständigen Ausgangscommit mit `git rev-parse HEAD`, die betroffenen Anforderungen sowie Normalfall und Gegenprobe. Stelle fest, ob eine neue Regel allen Projekten oder nur einer Instanz dient.

| Absicht | Vorgehen |
| --- | --- |
| Neue oder geänderte Rolle | [Rollenentwurf](setups/repo-pflege/skills/rollen-entwurf/SKILL.md), kurze Leitfragen, tatsächlicher Rückweg und registrierte Fälle |
| Neue Entscheidung oder Ablösung | Nächste Nummer im [ADR-Verzeichnis](docs/adr/README.md), Vorgänger und Folgewirkung verlinken |
| Änderung von Matt Pocock | [Quellenpflege](setups/repo-pflege/knowledge/quellenpflege.md). Nie in der Originalkopie editieren. Die [Zuordnung](upstream/mattpocock-skills/zuordnung.toml) steuert Abweichungen. |
| Projekt übernehmen oder aktualisieren | [Anleitung im README](README.md#in-ein-projekt-übernehmen) und [Projektübernahme](shared/skills/projektuebernahme/SKILL.md) |
| Katalogwissen ändern | Zuständige [Bereichsakte](docs/architektur/katalog/README.md), [Glossar](GLOSSARY.md) und [Änderungsverlauf](CHANGELOG.md) prüfen. Frühere Ergebnisse datiert erhalten. |

## Prüfen

Git und Python ab 3.11 im isolierten Katalog verwenden. Die vollständige Suite nutzt auch Node, eine vertrauenswürdige TypeScript-Compilerdatei außerhalb des Projekts und für die Workflowprüfung PyYAML. Stelle diese Voraussetzungen aus deiner geprüften Umgebung bereit. Prüfe die für den jeweiligen Stand geltenden Abhängigkeiten und übersprungene Tests.

```powershell
$basis = '<vollständiger Ausgangscommit>'
python -IB -X utf8 shared/tools/herkunft.py pruefen
python -IB -X utf8 shared/tools/herkunft.py modus mattpocock-skills
python -IB -X utf8 shared/tools/check_catalog.py --affected $basis
python -B -X utf8 -m unittest discover -s tests -p test_skillwege.py -v
$env:ARCH_TYPESCRIPT = (Resolve-Path -LiteralPath '<geprüfter Pfad zu typescript.js>').Path
python -B -X utf8 -m unittest discover -s tests -v
git diff --check $basis
```

Wiederhole geändertes Verhalten in frischen Sitzungen über die vorgesehenen Einstiege. Gib nur die Eingabe aus `python shared/skills/szenario-pruefung/scripts/auftrag.py <Fall.toml>` weiter. Stelle für die Prüfung Ergebnis und originales Soll getrennt bereit. Nach Fehlern denselben Fall erneut durchführen. An der Transferprüfung (im lokalen Prüfarchiv) lässt sich das Vorgehen nachvollziehen.

## Tageslauf nach einem Umzug einrichten

1. Prüfe im neuen Checkout mit `git status -sb` und `git rev-parse HEAD`, ob Branch und Stand dem freigegebenen Katalog entsprechen. Den [lesenden Vergleich](setups/repo-pflege/knowledge/quellenpflege.md) einmal mit dem vorgesehenen Branch und der unabhängig bestätigten Quelladresse ausführen.
2. Prüfe in Codex die Automation „Matt Pococks Skills täglich abgleichen“. Aktualisiere die bestehende Zuordnung zu Gerät, absolutem Checkout, Branch und Zielchat. Bei einem Gerätewechsel den alten Lauf zuerst anhalten. Falls keine Automation besteht, richte einen täglichen Auftrag für den verlinkten Ablauf ein. Hier gilt 08:00 Uhr Ortszeit.
3. Übernimm die feste Quelladresse aus dem autorisierten Auftrag. Verlange die Rückfrage bei unklarer oder brechender Änderung und begrenze die Freigabe auf lokale Katalogcommits nach [ADR 0024](docs/adr/0024-taegliche-quellenpflege.md). Gleiche die gespeicherte Konfiguration und nach dem ersten Auslösen den tatsächlich geprüften Stand ab. Halte die neue Bindung separat von den historischen Nachweisen fest.

## Freigeben und übergeben

Lass die Architektur die betroffenen Zusagen am tatsächlichen Diff prüfen. Der [Szenario-Prüfer](shared/agents/szenario-pruefer/AGENT.md) beurteilt die Nachweise unabhängig. Nenne fehlende Antworten und offene Risiken. Merke nur die beauftragten Dateien vor und vergleiche `git diff --cached --check` und `git diff --cached` mit dem freigegebenen Umfang. Ein autorisierter Commit enthält die Änderung, ihre Entscheidung und reproduzierbare Nachweise. Das Zielprojekt erhält anschließend nur auf eigenen Auftrag die **Katalog-ID**. Ein eigener Übernahmecommit macht den Rückweg nachvollziehbar.
