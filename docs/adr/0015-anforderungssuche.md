# 0015 · Anforderungen am Code auffinden und prüfen

Angenommen am 12. Dezember 2026 für begleitete Beratung und Prüfung. Ergänzt [0014](0014-wirkung-und-pr-kette.md). Versuch und Gegenproben (im lokalen Prüfarchiv)

## Entscheidung

Der Eigentümer hält den gültigen Text einer Anforderung einmal in einer versionierten Markdown-Akte. `architektur/wirkung.json` im Projekt verbindet ihre ID mit Eigentümer, Original, Voraussetzungen, Dateien und benannten Deklarationen. Der Projektcode braucht keine zusätzlichen Verweiskommentare. Mit eigenen Belegdateien lassen sich unabhängig veränderbare Verträge im selben Bereich trennen. Die Karte führt zu den Akten.

Vor der ersten abhängigen Frage in [grill-with-docs](../../upstream/mattpocock-skills/skills/engineering/grill-with-docs/SKILL.md) gibt der Lotse der zuständigen Architektur den Wortlaut und getrennte Fachbegriffe. Die Architektur prüft Kandidaten, fehlende Nachbarn und widersprechende Originale am selben Stand. Sie nennt Suchweg, Absender und Rückweg. Der Lotse kennzeichnet eigene Ergänzungen. Die Produktwahl bleibt beim Auftraggeber. Bei einer Änderung folgen die Eigentümer beiden Diffseiten bis zu den Verbrauchern. Ein geänderter Fingerabdruck löst die fachliche Gegenprobe aus. Erneuern erst nach Prüfung.

## Abgewogene Wege

- Git-Markdown mit relativen Links bleibt diffbar und in einem Editor oder einem lokalen Notizarchiv lesbar. Ein Ordnerinventar allein verwechselt gleich aufgebaute Seiten mit fachlichen Geschwistern. Ein eigener Wissensdienst würde Betrieb und Aktualisierung verlangen.
- Bei exakter ID oder Bindung gewinnt der direkte Abruf. Bei Freitext verwendet [finden.py](../../setups/architektur/tools/finden.py) SQLite FTS5 im RAM, bei fehlendem Modul eine gewichtete Wortsuche. Wortlaut mit Fachbegriffen lieferte auf den 24 letzten Fragen 21 vollständige Ergebnisse, der Wortlaut allein 20. Der Unterschied von einem Fall rechtfertigt keine allgemeine Rangfolge. Bei knapperem Kontext zuerst die Kurzform, danach nur einschlägige Originale.
- Der lokale mehrsprachige Vektorversuch blieb unter diesem Ergebnis. Ein geprüfter Cache kann als weiterer Kanal dienen. Die Standardsuche benötigt weder Modell noch Netzwerk. Bei Standwechsel wird der Cache verworfen. Ein dauerhaft parallel gepflegter Graph hätte hier keine zusätzlichen Originale geliefert. [wirkung.cjs](../../setups/architektur/tools/wirkung.cjs) leitet die statische Sicht aus Git ab.
- Die Dokumentgrenze beeinflusste den Prüfumfang stärker als die Änderung der Exportanalyse. Die separate Planungsakte erhielt die Pflichten und verhinderte im Preisfall eine sachfremde Ausweitung. Vor einer Trennung muss die Gegenprobe zeigen, dass eine echte Vertragsänderung ihre Verbraucher weiterhin erreicht.

## Folgen und Revisionsanlass

Die [Projektübernahme](../../README.md) aktualisiert Werkzeuge und Rollen gemeinsam über den Katalogcommit. Die Fachakte bleibt im Zielprojekt. Die Integration liegt in den eigenen Rollen und Skills. Die gebundenen Originale von Matt Pocock bleiben unverändert. Bei einem Quellenwechsel prüft der Pfleger die Zuordnung und wiederholt die Übergabe vom Interview bis zur Abnahme. Eine neue Sprache, ein deutlich größerer Bestand oder wiederholt verfehlte Begriffe rechtfertigen eine neue Vergleichsprobe mit frischen Fragen. Automatische Produktfreigabe folgt aus keinem Suchergebnis.
