# 0029 · Rückfragen und Issue-Übergabe über Sitzungsgrenzen

14. Dezember 2026 · Ergänzt [0004](0004-lokale-tickets-als-standard.md) und [0025](0025-github-anlage-vormerken.md). Basis `32383e0`. Matt Pococks Originale am Stand `dc4eb4d` bleiben unverändert.

## Anlass

Der Nutzer berichtete über ausbleibende Fragen und eine unvollständige Übertragung von Erkenntnissen in ein Issue. Im beobachteten Folgeauftrag lief der Dokumentationszweig. Das erste Frageschema wurde abgewiesen, das korrigierte angenommen. Vor der Verdichtung und bis zur lokalen Übergabe war keine fachliche Antwort belegt. Der lokale Tracker führte eine Frage. Erst eine gesonderte Anweisung führte laut Sitzungsbericht zur externen Anlage. Der Empfang einer Anzeige ist aus dem Werkzeugbeleg nicht ableitbar.

## Entscheidung

Der Lotse prüft nach Aufgabenwechsel und Unterbrechung den Auftrag neu. Die Klärungsrunde ergänzt die Originale `grilling`, `grill-me` und `grill-with-docs`. Sie trennt Aufruf, Antwort, Produktfreigabe, Schnitt und externes Ziel. Fragen bleiben im Gespräch sichtbar. Im Schreibauftrag verweist die vorhandene Akte auf offene Punkte. Eine zweite Datenbank, ein obligatorischer Hook oder ein zweiter Tracker würden weitere Zustände erzeugen.

Eine freie Frage erlaubt ein Interview. Sie erlaubt keinen Bau. Im GitHub-Abgleich bekommt ein Sammelauftrag je vereinbartem Kontext einen eigenen Prüftext und zugehörige Anforderungs-IDs. Ein fehlender Teil sperrt den Entwurf. Die fachliche Vollständigkeit prüfen Nutzer, Lotse und betroffene Architekten gegen den ursprünglichen Auftrag. Die Projektführung entscheidet weiterhin über Außenwirkung. Änderungen an alten Skillkopien bleiben eine eigene Projektentscheidung. Die lokale Übernahmeanleitung nennt dafür die vom Werkzeug unterstützten Optionen.

## Prüfung und Rückweg

Die Fälle `interview-folgeauftrag`, `interview-wiederaufnahme`, `interview-teilantwort` und `issue-kontexte` unter `setups/entwicklung/scenarios/` prüfen Wechsel, fehlende Antwort, Teilantwort und unvollständige Übergabe. `tests/test_tickets.py` und `tests/test_github_abgleich.py` prüfen den maschinellen Anteil. Keine Änderung der installierten Originale oder Produktakten durch diese Entscheidung. Ein früheres Paket kennt die Kontextprüfung nicht. Bei einer Rücknahme zuerst die Ausgabe solcher Entwürfe anhalten und offene Übergaben am Original abgleichen. Nur die Agentenänderung gezielt zurücknehmen.
