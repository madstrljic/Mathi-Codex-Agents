# KAT · Entwicklung

[Elternbereich und Rückweg](../README.md) · [Beschluss 0024](../../../adr/0024-taegliche-quellenpflege.md)

Die Instanz für Entwicklung beurteilt, was ein Anwender oder ein weiterer Skill nach der Änderung tun darf und muss. Maßgeblich sind der Projektauftrag und die freigegebenen Rollen.

| ID | Nutzerziel und beschlossene Zusage | Nachweis oder Gegenprobe |
| --- | --- | --- |
| Q3 | Verträge vor dem Import fachlich bestätigen lassen. | Ein Text, der plötzlich eine Veröffentlichung verlangt, stoppt trotz technisch unauffälligem Vergleich. Die ursprüngliche lokale Lieferung bleibt möglich. |
| Q4 | Original und lokale Entscheidung pro Skill auffindbar halten. | Jedes gewählte Original ist erreichbar. Ersetzungen führen zum lokalen Einstieg. Die verlinkten Quellen, die Zahl der Schritte und der Commit stimmen mit der Auswahl überein. |
| E1 | Zusätzliche Rückfragen auf ungeklärte Wirkungen begrenzen. Pflichturteile, erkennbare Konflikte und Rückwege erhalten. | [ADR 0030](../../../adr/0030-beratung-und-belegpfade.md) und [Kombinationsfall](../../../../setups/architektur/scenarios/kombinierte-wirkung.toml) |
| E2 | Vom Zustand aus die konkrete Kriterien- und Codefassung in beiden Richtungen finden. Unbelegte Bindungen kenntlich machen. | [Belegpfad und Gegenproben](../../../../tests/test_belegpfad.py) |
| E3 | Historische Fehlbindungen nur mit Originalen aller Eigentümer je Pfad und ID am exakten Lieferdiff klären. | [ADR 0032](../../../adr/0032-historische-dateibindungen.md), [Git-Bäume](../../../../tests/test_zustandswirkung.py) und [Lieferprüfung](../../../../tests/test_lieferzustand.py) |
| E4 | Eine Fachsitzung je Arbeitskopie und Mandat fortsetzen, Diskussionen nach Ticket, ID und Stand trennen. | [ADR 0033](../../../adr/0033-fachsitzungen.md), [Gegenproben](../../../../tests/test_fachsitzung.py) |
| E5 | Freigegebene unabhängige Arbeit fortsetzen, geänderte Basis und Folgediff getrennt bewerten. | [ADR 0037](../../../adr/0037-lieferkoordination.md), [Szenario](../../../../setups/entwicklung/scenarios/lieferkoordination.toml), [Git-Proben](../../../../tests/test_basisvergleich.py) |

[Rolle](../../../../setups/entwicklung/agents/auftragslotse/AGENT.md) · [Skillwege](../../../entwicklung/skillwege.md) · [Vertragsprobe](../../../../setups/repo-pflege/scenarios/vertragsbruch.toml) · [Tests](../../../../tests/test_skillwege.py)

**Ist und Reichweite** sind in der Abnahme der Einführung (im lokalen Prüfarchiv) an den geprüften Stand gebunden. Bei einem neuen Quellstand die Geltung im zugehörigen ADR neu nachweisen. Eine ausstehende Bestätigung bleibt offen.
