# Änderungen am Agentenkatalog

Die Einträge führen zu den Entscheidungen und Git-Ständen im Katalog. Frühere Commit-IDs beziehen sich auf das lokale Ursprungsrepository. Die Quell-IDs von Matt Pocock und die Katalog-IDs sind getrennte Versionsreihen. [Einbindung und Updates](README.md#in-ein-projekt-übernehmen) · [Entscheidungsregister](docs/adr/README.md)

## 20. Dezember 2026

[Gesamtauftrag](docs/adr/0037-lieferkoordination.md) · Ein Auftrag für alle abgestimmten Tickets trägt auch serielle Nachfolger, Korrekturen und die Wiederaufnahme. Die Planansicht zeigt den erfassten Umfang. Die fachliche Prüfung gilt weiter je Ticket.

[ADR 0037](docs/adr/0037-lieferkoordination.md) · [Lieferkoordination](shared/knowledge/lieferkoordination.md) prüft vorab Basis und Branchregel, setzt unabhängige Aufträge fort und grenzt Berichtskorrekturen ein. Der [Basisvergleich](shared/tools/basisvergleich.py) belegt den Beitrag bei weitergezogener Basis. Neutrale Verweise schützen vor vorzeitigem Issue-Abschluss am Standardbranch und bei fehlendem Mandat.

## 19. Dezember 2026

[ADR 0036](docs/adr/0036-lieferung-mit-mandat.md), Nachtrag Issue-Abschluss · Der PR-Text verweist mit `Closes #<Nummer>` auf jedes gelieferte Issue. Nennt das Mandat den Issue-Abschluss, schließt die liefernde Rolle ungebundene Issues nach dem Merge selbst, gebundene gehen über den Exportweg an den Betreiber, mit PR, Merge-Commit und Restpunkten, auch wenn die Basis nicht der Standardbranch ist.

## 18. Dezember 2026

[ADR 0036](docs/adr/0036-lieferung-mit-mandat.md), Nachtrag Parallelbetrieb · Getrennte Bündel ohne große technische Überlappung laufen auf Nutzerwunsch parallel in eigenen liefernden Hauptsitzungen, je mit eigenem PR. Ein Koordinator gibt Folgetickets nach dem Merge ihrer Blocker frei.

[ADR 0036](docs/adr/0036-lieferung-mit-mandat.md), Nachtrag · Konfliktdateien gehen vor der Auflösung ins Wirkungsinventar, ihre Auflagen gelten. Die Schlussprüfung läuft parallel zu den Checks. Pflichtchecks zählen auf jedem lokalen Runner mit dem Label des Mandats. Ein instabiler Test außerhalb des Diffs, der an der Basis grün war, erlaubt eine Wiederholung am selben Kopf.

## 17. Dezember 2026

[ADR 0036](docs/adr/0036-lieferung-mit-mandat.md) · Fachlich zusammenhängende Tickets gehen als ein Bündel in einen Durchlauf und einen PR. Nennt das Projekt ein Liefermandat, eröffnet die liefernde Rolle als Hauptsitzung den PR selbst. Sie approvt und mergt ihn erst bei grünen Pflichtchecks und `bestätigt` der Schlussprüfung am selben Kopf.

[ADR 0035](docs/adr/0035-wirkungsinventar.md) · Vor dem Bau hält die Solution ein [Wirkungsinventar](shared/knowledge/wirkungsinventar.md) fest: wer denselben Wert schreibt, liest, prüft oder ableitet. Der Implementierer beantwortet vor jedem Commit und jeder Korrektur feste Leitfragen. Die Schlussprüfung kennzeichnet Inventarlücken.

[ADR 0034](docs/adr/0034-bereichswissen-laden.md) · Die Solution beantwortet Bereichsfragen im Sichtwechsel und lädt dafür Rolle und Akte des Bereichs selbst. Eine eigene Instanz startet nur noch für die unabhängige Schlussprüfung je Lieferung und für Recherchen. Die Prüfwege bis zur Solution bleiben vollständig.

[ADR 0033](docs/adr/0033-fachsitzungen.md) · [Fachsitzungen](shared/knowledge/fachsitzungen.md) bleiben je Mandat über Tickets hinweg erreichbar. Der lokale Index trennt Fragen und sperrt konkurrierende Starts.

[ADR 0032](docs/adr/0032-historische-dateibindungen.md) · Architektur und Entwicklung prüfen [historische Fehlbindungen](shared/knowledge/altbindungen.md) je Pfad und ID am tatsächlichen Lieferdiff. Der Bericht behält alle Meldungen. Eigentümer belegen Nachfolge und frühere Verbraucher im Original.

[Bestandsissues](setups/entwicklung/knowledge/github.md#wie-bleibt-ein-bestehendes-original-erhalten) lassen sich mit getrennter Sichtung und bestätigter Statusrückmeldung übernehmen. Die Beschreibung bleibt erhalten.

[ADR 0031](docs/adr/0031-ticketkontext-und-rueckweg.md) · [Ticketkontext](setups/entwicklung/knowledge/ticketkontext.md) verbindet den bestätigten Plan mit Rollen, Fachakten und Prüfpfaden. Der Hauptchat darf den Bau ausdrücklich übernehmen. Einwände und spätere Auflagen bleiben bis zur Gegenprobe und erneuten unabhängigen Prüfung offen. Bestehende GitHub-Issues lassen sich ohne Schreibzugriff vergleichen.

## 16. Dezember 2026

[ADR 0030](docs/adr/0030-beratung-und-belegpfade.md) · Die Umsetzung liest vorhandene Belege direkt. Eigentümer prüfen neue Nutzung und kombinierte Wirkung. Der [Belegpfad](setups/architektur/knowledge/belegpfad.md) verbindet Kriterien und Zustandsrollen mit Dateien und JS/TS-Deklarationen am Commit. Version 1 des Zustandsindex unterstützt optionale Zwecke. Für die Übernahme neuer Zweckangaben zuerst die Werkzeuge aktualisieren.

## 14. Dezember 2026

[ADR 0029](docs/adr/0029-rueckfragen-und-issue-kontexte.md) · [Klärungsrunde und Issue-Übergabe](docs/entwicklung/skillwege.md). Der Lotse nimmt offene Fragen und Folgeaufträge wieder auf. Die Ticketwerkzeuge unterscheiden Gespräch und Bau. Sammelissues prüfen die erklärte Kontextliste. Die Anleitung zur Projektübernahme korrigiert die Optionen für separat installierte Skillkopien.

[ADR 0028](docs/adr/0028-setup-quellstand.md) · Quellstand `8497ce4` → `dc4eb4d`. Der aktualisierte Einrichtungstext bleibt durch die lokale Projektübernahme ersetzt. Bei einem späteren Projektupdate kann eine separat installierte frühere Kopie dieses Skills eine Entscheidung erfordern. Prüfung (im lokalen Prüfarchiv)

## 12. Dezember 2026

### Dateibindungen im Projektstart

[ADR 0027](docs/adr/0027-grosse-dateibindungen.md) · Die Wirkungsprüfung verteilt umfangreiche Git-Bestände auf mehrere Lesevorgänge. Alle Belegpfade bleiben erhalten.

### GitHub-Abgleich

Nachprüfung (im lokalen Prüfarchiv) · `24244a9` sichert die Rückwege und die Lieferprüfung ab. `246d070` unterscheidet einen vollständigen Lesebefund von einem unvollständigen Issue-Entwurf.

[Entscheidung 0026](docs/adr/0026-github-rueckwege.md) erweitert den Schutz auf Änderungen und Schließungen. Der [Betreiberablauf](setups/entwicklung/knowledge/github.md) verlangt die Vormerkung bei jedem Versand. Der Abgleich prüft offene Vorleistungen entlang der Kette, vollständige Ticketangaben und historische Lieferbelege. Der PR-Entwurf bleibt außerhalb des geprüften Git-Stands.

[Entscheidung 0025](docs/adr/0025-github-anlage-vormerken.md) führt eine Vormerkung für ausstehende Issue-Anlagen ein. Der Betreiber muss sie vor dem Senden sichern und dem lokalen Prüfer bis zur bestätigten Zuordnung vorlegen.

### Tägliche Quellenpflege

Der Katalog prüft die gebundene Quelle, ihre Dokumentation, die lokale Auslegung und den Rückweg bei möglichen Vertragsbrüchen. Ein kompatibler Kandidat erhält erst nach der Prüfung eine lokale Freigabe. Die Projektbindungen bleiben unverändert. [Entscheidung 0024](docs/adr/0024-taegliche-quellenpflege.md) · Prüfung und Git-Bezug (im lokalen Prüfarchiv)

| Katalogstand | Wirkung |
| --- | --- |
| `0b2a230` | Dokumentationsstruktur, Bereichsverantwortung und Tageslauf eingeführt |
| `1b08434` | Katalogpflege als Verbraucher von Architekturänderungen erfasst |
| `54f3e86` | Quelladresse vor dem Abruf mit dem unabhängig festgelegten Auftrag abgeglichen |

### Übertragbarkeit und Architektur

| Katalogstand | Wirkung | Nachweis |
| --- | --- | --- |
| `0302698` | Herkunft, Interviewwege, Plattformgrenzen und Übernahmen an fremden Projektformen geprüft | [0023](docs/adr/0023-projektgrenzen.md) · Transferbericht (im lokalen Prüfarchiv) |
| `90f7fb2` | Schreiber, Schutzregeln und Leser eines Zustands gemeinsam verfolgen | [0022](docs/adr/0022-geteilte-zustaende.md) |
| `5c88011` | Bestehende und neue Projekte fachlich über Interview und Anforderungsbaum aufnehmen | [0021](docs/adr/0021-fachlicher-projektstart.md) |
| `5e9806e` | Lokale Tickets, GitHub-Nachweise und Abnahme am selben Stand verbinden | [0020](docs/adr/0020-github-abgleich.md) |
| `652eaef` | Eigenständige Einbettung als Alternative zum Submodul | [0016](docs/adr/0016-eingebettete-projektkopie.md) |

### Skillquelle aktualisiert

Katalog `a21f856` übernahm [den Vergleich von 1fffdf0 auf 8497ce4](https://github.com/mattpocock/skills/compare/1fffdf0c54d934d4cde43044cdf7477ec5284dfd...8497ce434abe59d36dc159ef47d46b4f84912c4f). Zu den Auswirkungen gehören Verweise auf Entscheidungen, Tracker-Vorlagen und die Prüfung von Testdoubles. [Entscheidung 0017](docs/adr/0017-entscheidungswege-und-quellenstand.md) · [Bestand mit Historie](upstream/mattpocock-skills/bestand.json)

## 10. Dezember 2026

`175b27f` integrierte die [erste Originalauswahl](docs/adr/0001-gepinnte-originalkopie-mattpocock-skills.md). `da7b2dc` verankerte die [kontrollierte Aktualisierung](docs/adr/0009-pinwechsel-und-projektuebernahme-als-werkzeuge.md). `b3c3841` dokumentierte die [geschützte Projektübernahme](docs/adr/0012-geschuetzte-projektuebernahme.md).
