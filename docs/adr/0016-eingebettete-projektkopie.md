# 0016 · Produktprojekte können den gewählten Katalogstand einbetten

Beschlossen am 12. Dezember 2026. Ergänzt [0009](0009-pinwechsel-und-projektuebernahme-als-werkzeuge.md) und [0012](0012-geschuetzte-projektuebernahme.md).

## Bedarf und Entscheidung

Ein normaler Produktklon soll ohne Zugriff auf den Katalog ausreichen. Das Submodul bleibt für bestehende Projekte und vollständige Kataloge verfügbar. Eine Zentralinstallation oder ein Pflichtdienst würde vom Rechner und dessen aktuellem Stand abhängen. Eine Komplettkopie würde auch die Versuche und die fachfremden Setups transportieren.

Bei `--modus eingebettet` besitzt jedes Projekt eine eigene, regulär versionierte Kopie unter `.agentenkatalog/`. Ihre Pfade und Aufrufwege bleiben gleich. Das Werkzeug liest ausgewählte Git-Blobs aus dem geprüften Commit. Es übernimmt Rollen und Delegierte, referenzierte Hilfen, Werkzeuge, gewählte Skillordner samt Beilagen, Einrichtungsdateien, Herkunft, Lizenz und die direkt referenzierten Katalogentscheidungen. Nur die Szenarien entfallen im Laufzeitmanifest. Ein TOML-Vergleich sichert die übrigen Felder. Ein optionaler Partner wird nur bei Auswahl mitinstalliert. Rohdaten der Originale bleiben unverändert, auch bei CRLF-Checkouts. Der Bestand der Quelle darf mehr Dateien nennen als die Aktivierung.

Im ersten Laborstand führten Links der Katalogentscheidungen aus dem Produktklon heraus. Format 2 beschränkt die Auslieferung auf die im gewählten Material benannten Entscheidungen. Die dortigen historischen Versuchsbelege bleiben über den ausgeschriebenen Katalogpfad am Commit nachvollziehbar. Die fachlich nötigen Links führen zu lokalen Dateien. Das Werkzeug rekonstruiert Format 1 für den Abgleich beim Update weiter.

## Betrieb und Grenzen

* Der Einstieg führt über die Projektregeln zum gewählten Manifest und Auftrag. Fachakten, Kriterien, Tickets und Entscheidungen des Produkts stehen außerhalb der Kopie. Beziehungen zwischen Produkten verwenden Kürzel, Commit, Pfad und ID. Die [Karte](../../setups/architektur/knowledge/archiv.md) hält Geltung und Nachfolge fest. Kein automatischer Zugriff auf andere Repositories.
* In `agentenkatalog.json` stehen die Auswahl, die Vorlagenstände und bei Einbettung Commit sowie SHA-256 der Lockdatei. `.agentenkatalog/manifest.lock.json` enthält Format, logische Quelle, Commit, Auswahl, Ursprünge und SHA-256 je ausgelieferter Datei. Pfade des Rechners und Zugangsdaten bleiben lokal. Das Werkzeug prüft Integrität, keine Signatur. Der Vertrauensanker ist die vom Nutzer gewählte Werkzeugkopie.
* Nur für Installation oder Update wird ein sauberer Katalog-Checkout gebraucht. Er muss beim Update auch den alten Commit enthalten. Vor einer Ersetzung oder Entfernung vergleicht das Werkzeug den alten Umfang erneut mit der aus Git abgeleiteten Auswahl. Ein passend umgeschriebenes Lock allein kann damit keine fremden Dateien zur Löschung bestimmen. Ein späterer Formatwechsel braucht eine Lesefassung für den alten Stand. Lokale Änderungen im verwalteten Baum, ungeklärte Kollisionen und Abwahl halten an. Projektvorlagen behalten ihren Drei-Wege-Abgleich.
* Vorhandene Bindungen bleiben erhalten. Ein Wechsel des Modus ist eine eigene Migration. Der Katalogcheck prüft den vollständigen Quellstand vor der Installation. Die reduzierte Kopie hat mit `pruefen` eine lokale Bestandsprüfung. Beide ersetzen kein Fachreview.
* Ein Katalogupdate erhält einen eigenen Produktcommit. So kann die Architekturprüfung die Werkzeugänderung vom Produktdiff trennen. Inventar und Symbolgraph zählen den verwalteten Baum separat oder lassen ihn als Produktquelle aus. Der vollständige Diff bleibt sichtbar.
