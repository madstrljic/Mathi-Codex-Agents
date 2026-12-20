# Mathi-Codex-Agents

Sieben Rollen unterstützen die Entwicklung, Architekturprüfung und Pflege von Softwareprojekten. Für ein bestehendes Git-Projekt kombiniere `entwicklung` und `architektur`. Das Übernahmewerkzeug zeigt zuerst die geplanten Änderungen und meldet Konflikte mit vorhandenen Projektregeln.

## Rollen und auswählbare Setups

| Setup | Rollen | Aufgabe |
| --- | --- | --- |
| [Entwicklung](setups/entwicklung/setup.toml) | Auftragslotse, Implementierer | Anforderungen klären, Tickets planen und Änderungen am tatsächlichen Diff prüfen |
| [Architektur](setups/architektur/setup.toml) | Architekturleitung, Bereichsarchitekt, Rechercheur | Betroffene Komponenten, Schnittstellen und bestehende Anforderungen ermitteln |
| [Repository-Pflege](setups/repo-pflege/setup.toml) | Repository-Pfleger | Rollen, Skills, Quellen und Projektübernahmen pflegen |
| [Szenario-Review](setups/szenario-review/setup.toml) | Szenario-Prüfer | Ergebnisse und Testnachweise unabhängig beurteilen |

## Parallele Lieferung

Die [Lieferkoordination](shared/knowledge/lieferkoordination.md) verbindet freigegebene Tickets, ihre Arbeitskopien und die Nachprüfung am PR. [ADR 0037](docs/adr/0037-lieferkoordination.md) erklärt, wann ein Vergleich genügt und welche Entscheidungen das Zielprojekt trifft.

## Katalog prüfen

Klonen und anschließend im Katalogordner mit Git und Python ab 3.11 prüfen.

```powershell
git clone https://github.com/madstrljic/Mathi-Codex-Agents.git
cd Mathi-Codex-Agents
python -IB -X utf8 shared/tools/check_catalog.py
```

Der Katalog enthält [Skills von Matt Pocock](upstream/mattpocock-skills/bestand.json) mit der [zugehörigen MIT-Lizenz](upstream/mattpocock-skills/LICENSE). Die [Skillübersicht](docs/entwicklung/skillwege.md) zeigt, welche davon zum Einsatz kommen. Einen Zeitplan für Updates richtet der Klon nicht ein.

Diese öffentliche Fassung übernimmt die wiederverwendbaren Dateien aus dem lokalen Katalogstand `986dc86cedd68c9d4c9cb027b33d79bd125fa170` vom 20. Dezember 2026. Verwende für die Einbettung die Commit-ID aus diesem öffentlichen Klon. Sie hat eine eigene Git-Historie. Die Dokumentation ist für die Weitergabe gekürzt. Private Dialoge, Projektarchive und Versuchsprotokolle sind ausgenommen. Die Ticketprüfung verwendet im öffentlichen Klon vier synthetische Tickets. Die zusätzliche Prüfung der Originale setzt das lokale Archiv voraus. Fachliche Abnahmen bleiben beim zuständigen Projektteam.

[Dokumentation](docs/README.md) · [Umfang](SCOPE.md) · [Glossar](GLOSSARY.md) · [Änderungen](CHANGELOG.md) · [Beiträge](CONTRIBUTING.md)


## In ein Projekt übernehmen

### Eigenständige Projektkopie

Für einen normalen Klon ohne Katalogzugriff wähle **eingebettet**. Beispielauftrag an den Pfleger im Katalog: „Übernimm Entwicklung und Architektur eingebettet in ../Pegelbuch.“ Für ein reines Architekturprojekt reicht `architektur`. Die Auswahl bleibt je Repository unabhängig.

Aus einem sauberen, vertrauten Katalog-Checkout mit Git und Python ab 3.11 in ein Git-Projekt übernehmen.

```powershell
$tool = 'shared/tools/uebernahme.py'
python -I $tool plan --projekt ../Pegelbuch --modus eingebettet --setups entwicklung architektur
python -I $tool anwenden --projekt ../Pegelbuch --modus eingebettet --setups entwicklung architektur
```

Prüfe Regeldateien, Änderungen und neu angelegte Dateien. Versioniere die beiden Einstiege samt eventuellen Verweiszielen, `agentenkatalog.json`, den gesamten Ordner `.agentenkatalog/` einschließlich Lock und die gewählten Projektvorlagen gemeinsam im Produkt-Git. Das Werkzeug nimmt keinen Commit vor. Die lokalen Lastenhefte und Entscheidungen bleiben in `architektur/`. Nach einem gewöhnlichen Klon genügt im vertrauten Produktprojekt diese Kontrolle.

```powershell
python -I .agentenkatalog/shared/tools/uebernahme.py pruefen
```

Die Agenten steigen über `AGENTS.md` oder `CLAUDE.md` ein, öffnen nur das zuständige Manifest, die Rolle und den aktuellen Arbeitsschritt. Die Prüfsummenliste liest das Werkzeug. Für eine fachliche Frage genügt oft die [Kurzsuche](setups/architektur/knowledge/suche.md) mit anschließendem Blick ins zuständige Lastenheft. Git und Python reichen für die Suche. Die optionale JS/TS-Analyse benötigt zusätzlich Node und TypeScript.

**Update aus dem vertrauten Katalog-Checkout** mit altem und neuem Commit. Nach einem Quellenwechsel zuerst den [Herkunftswechsel](setups/repo-pflege/skills/herkunftswechsel/SKILL.md) im Katalog abschließen. Für jedes Zielprojekt separat planen und nur bei konfliktfreiem Plan aktualisieren.

```powershell
$ziel = git rev-parse HEAD
python -I $tool plan --projekt ../Pegelbuch --ziel $ziel
python -I $tool aktualisieren --projekt ../Pegelbuch --ziel $ziel
python -I $tool pruefen --projekt ../Pegelbuch
```

Bei getrennten Kataloghistorien muss der ausführende Checkout sowohl den gebundenen als auch den neuen Commit lesen können. Prüfe im Zielprojekt zusätzlich die Zuordnungen des bisherigen und des neuen Bestands, wenn ein Wirkungsindex existiert. Prüfe den Diff und den Einstieg im neuen Klon. Bei lokalen Änderungen in der Kopie, fremden Dateien, Abwahl oder Moduswechsel hält die Übernahme an. Lokale Anpassungen gehören außerhalb der verwalteten Kopie. Für gleichzeitige Änderungen an Projektvorlagen gelten die Konfliktoptionen unten. Vor dem Commit auf eigene Änderungen achten. Nach einem separaten Übernahmecommit lässt sich dessen Wirkung als eigener Git-Revert zurücknehmen. [Entscheidung und Vertrauensgrenzen](docs/adr/0016-eingebettete-projektkopie.md)
