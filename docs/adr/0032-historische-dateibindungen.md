# 0032 · Historische Fehlbindungen im Lieferdiff einzeln prüfen

Am 17. Dezember 2026 beauftragte der Nutzer die belegte Korrektur im Katalog und ihre Gegenprüfung. Basis des Katalogs ist `fc460261ca2b6c9950e76a10101b76ba7b49eb50`. Der Beschluss ergänzt ADR 0022 und die unabhängigen Schlussprüfungen nach ADR 0031 für Entwicklung und Architektur. Er ändert weder Originalskills noch Produktentscheidungen und Betreiberrechte.

## Anlass und Alternativen

Ein bereits fehlerhafter Index an der unveränderlichen Basis blockiert auch die Lieferung, die ihn korrigiert. Eine vorgeschaltete Einzeländerung träfe auf dieselbe Sperre. Ein verschobener Vergleichsbeginn würde vorherige Änderungen aus der Abnahme entfernen. Eine pauschale Ausnahme für fehlende Dateien, Dokumente oder einen ganzen Altbestand würde echte Verluste verdecken.

## Beschluss

Es gilt der [gemeinsame Prüfvertrag](../../shared/knowledge/altbindungen.md). Der Zustandsbericht lässt alle Meldungen sichtbar und trennt drei Fälle. Ein im alten Baum tatsächlich fehlender Dateipfad braucht die gebundene Historie mit belegten Anforderungen und aktueller Nachfolge. Eine gleichnamige Neuanlage verlangt darüber hinaus eine eigenständige Herkunfts- und Wirkungsprüfung. Ein später zugeordneter Dokumenteinstieg verlangt beide Fassungen und die Prüfung auch der früheren Verbraucher.

Jede alte Dateilücke, jede entfernte Bindung und jede neue Zuordnung in diesem Prüfauftrag benötigt ein Original ihres Eigentümers am selben Gesamtstand. Ein Eigentümer kann mehrere einzeln bezeichnete Paare in einem Original behandeln. Der Empfänger prüft Inhalt, Mandat, Quellen und offene Einwände. Die Lieferprüfung gleicht die gemeldete Zustandswirkung mit den Git-Bäumen und die einzelnen Verweise mit dem jeweiligen strukturierten Original im Belegcommit ab. Eine falsche Zuordnung kann trotz formaler Vollständigkeit bestehen. Die Gegenprobe am Original und die unabhängigen Schlussprüfungen bleiben verpflichtend.

## Prüfung und Übergabe

Im Quellkatalog prüfen `tests/test_zustandswirkung.py` und `tests/test_lieferzustand.py` die Grenzen mit isolierten Git-Ständen. Die beiden Szenarien `altbindung` unterscheiden fehlende Verbraucher von einer falschen Standbindung. Prüfbefehle sind `python -B -m unittest tests.test_zustandswirkung tests.test_lieferzustand` und `python -B shared/tools/check_catalog.py --affected fc460261`. Die Katalogpflege gibt den tatsächlichen Diff mit den Befunden zur unabhängigen Prüfung zurück.

Beide Setups gemeinsam übernehmen, Bindung und Rollen neu lesen. Die neue Einzelprüfung erfordert beide Werkzeuge am selben Katalogstand. Unberührte Fälle behalten ihr bisheriges Belegformat. Beim nächsten Lieferziel die ursprüngliche Basis beibehalten, Berichte neu erzeugen und Voten am neuen Stand einholen.
