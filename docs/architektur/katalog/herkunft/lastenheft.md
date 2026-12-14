# KAT · Herkunft

[Elternbereich und Rückweg](../README.md) · [Beschluss 0024](../../../adr/0024-taegliche-quellenpflege.md)

Die Instanz für Herkunft prüft die Originale als Daten. Sie entscheidet keine Produktregel.

| ID | Nutzerziel und beschlossene Zusage | Nachweis oder Gegenprobe |
| --- | --- | --- |
| Q1 | Täglich nur die gebundene Quelle und den beauftragten Branch prüfen. | Gleicher Stand mit intaktem Index bleibt unverändert. Abweichung, fehlende Quelle oder falscher Branch ergibt Halt. |
| Q2 | Ausgewählte Originale und Begleitdokumente getrennt vergleichen. | Dateiinhalt, reiner Moduswechsel, Lizenz, geändertes Plugin, Aufrufrecht, Folgeaufruf und gebrochene Historie werden sichtbar. Kein fremder Code läuft. |

[Vorprüfung](../../../../shared/tools/quellencheck.py) · [Herkunftswechsel](../../../../shared/tools/herkunft.py) · [Tests](../../../../tests/test_herkunft.py)

**Ist und Reichweite** sind in der Abnahme der Einführung (im lokalen Prüfarchiv) an den geprüften Stand gebunden. Bei einem neuen Quellstand die Geltung im zugehörigen ADR neu nachweisen. Eine ausstehende Bestätigung bleibt offen.
