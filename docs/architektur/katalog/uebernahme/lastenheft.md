# KAT · Projektübernahme

[Elternbereich und Rückweg](../README.md) · [Beschluss 0024](../../../adr/0024-taegliche-quellenpflege.md)

Die Instanz für Übernahme prüft den Übergang zwischen Katalog und Produktprojekt. Ein freigegebener Katalogstand ändert keine bestehende Projektbindung von selbst.

| ID | Nutzerziel und beschlossene Zusage | Nachweis oder Gegenprobe |
| --- | --- | --- |
| Q5 | Den Stand nachvollziehbar und konfliktfrei weitergeben. | Der Tageslauf endet im Katalog. Nur die geprüfte Weiterentwicklung der unveränderten Basis darf übernommen werden. Bei Bruch erhält der Nutzer eine begründete Entscheidungsfrage. |
| Q6 | Projekte einzeln und reproduzierbar aktualisieren. | Nach gesondertem Auftrag sind Einbettung und Update an der Commit-ID prüfbar. Vorlagen, fremde Regeln, Aufrufrichtung und lokale Änderungen bleiben geschützt. |

[Projektübernahme](../../../../shared/skills/projektuebernahme/SKILL.md) · [Projektvorlagen](../../../../setups/entwicklung/knowledge/projektdateien.toml) · [Tests](../../../../tests/test_uebernahme.py)

**Ist und Reichweite** sind in der Abnahme der Einführung (im lokalen Prüfarchiv) an den geprüften Stand gebunden. Bei einem neuen Quellstand die Geltung im zugehörigen ADR neu nachweisen. Eine ausstehende Bestätigung bleibt offen.
