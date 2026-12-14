# 0027 · Git-Dateibindungen in begrenzten Paketen

12. Dezember 2026 · angenommen für die Projektübernahme ab `c3faff6` · Repository-Pflege

## Anlass und Entscheidung

Im Vorabfall (im lokalen Prüfarchiv) brach die Dateiprüfung mit `spawnSync git ENOBUFS` und Exit 2 ab. Alle 250 Pfade gehören fachlich in die Akte. Die erste Größenangabe war ungenau. Die erneute Zählung mit `git ls-tree -rlz` und die unabhängige Summierung der Objektlängen ergeben für dasselbe Git-Abbild `7d0113c4` jeweils **290.986.831 Bytes**.

[wirkung.cjs](../../setups/architektur/tools/wirkung.cjs) liest vor einer Sammelabfrage die Objektgrößen und gruppiert die Eingaben bis 32 MiB einschließlich Reserve. Es liest größere Einzelobjekte für sich. Das hält die Einzelausgabe begrenzt, ohne das Pufferlimit zu erhöhen, pro Datei einen Prozess zu starten oder große Binärbelege auszulassen. Es kostet bei Sammelabfragen einen zusätzlichen Größenaufruf. Git bleibt lokal und rein lesend. Projektformat, Rechte und Fremdquellen bleiben gleich.

## Belege und Grenzen

- [Regression](../../tests/test_wirkung.py) mit 129 Binärpfaden und 258 MiB Nutzlast. `test_binary_bindings_exceed_one_git_response` scheiterte zuvor mit Exit 2 und besteht mit der Korrektur.
- Originalfall am selben Stand mit `--bindings` wiederholt. 250 von 250 Pfadwerten stimmen mit separat je Git-Blob berechneten SHA-256 überein. Das unabhängige Review bestätigte auch fehlende Objekte und die unveränderte Puffergrenze.
- [Grenzen](../../setups/architektur/knowledge/wirkung.md) bleiben bei einzelnen übergroßen Objekten, dem Gesamtspeicher der Quelltextanalyse und dynamischen Kanten. Bei Rücknahme die vorige Katalogbindung über die Projektübernahme planen und die betroffenen Bindungen manuell prüfen.
