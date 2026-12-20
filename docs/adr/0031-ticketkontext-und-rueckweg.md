# 0031 · Ein gemeinsamer Abruf und ein direkter Rückweg

Am 17. Dezember 2026 im Auftrag des Nutzers entschieden. Ausgangsstand `034503ce9dcefa82ab39289a8f276907100cfd8a`. Ergänzt [0003](0003-auftragslotse-statt-router.md) für den Rollenwechsel und ADR 0030 im Quellkatalog für mehrere Tickets. Matt Pococks Originale, lokale Trackerwahl, Betreiberrechte und unabhängige Abnahme bleiben unverändert.

## Warum?

Eine frühe Zustimmung enthielt weitere Bedingungen. Ein gemeinsamer Clientpfad war im Plan präziser beschrieben als im direkten Blockerfeld. Der Fund einer Testdatei sagte nichts über die dort geprüfte Route. Mehrfach kopierte Listen veralten bei Pfadwechseln.

## Was gilt?

- Die Hauptsitzung plant mit der Solution und den zuständigen Bereichen. Nach belegter Startprüfung übernimmt sie durch ausdrücklichen Rollenwechsel selbst genau ein Ticket oder übergibt getrennt. Unabhängige Empfänger können parallel arbeiten. Eine gemeinsam bearbeitete Datei hat jeweils einen Schreibverantwortlichen. Die Zusammenführung bleibt vorab geregelt.
- Ein [gemeinsamer Abruf](../../setups/entwicklung/knowledge/ticketkontext.md) verbindet die vorhandenen IDs am Commit mit Mandat, Eltern, Regeln, Zuständen, Symbolen und Testpfaden. Eine planbezogene Pfadfolge ergänzt den Bestand für noch nicht selbst erkennbare Überschneidungen. Änderungen der Wirkung erfordern Nachprüfung an den Originalen.
- Tester melden direkt an den Implementierer. Die für die Abweichung zuständige Fachrolle klärt vor dem geänderten Ansatz. Bei Grenzkonflikt entscheiden die beteiligten Stellen mit der gemeinsamen Elterninstanz. Nur offene Produktentscheidungen gehen an den Kunden. Die Rechteprüfung bleibt davon getrennt.
- Eine spätere Auflage bleibt auch nach Zustimmung offen. Korrektur und ursprüngliche Gegenprobe gehen wieder an alle tatsächlich Betroffenen, bei Unklarheit an alle bisherigen Stellen. Standards, Spec und jeder Architekturpfad bis zur Solution prüfen unabhängig am gleichen tatsächlichen Stand. Weder der Rollenwechsel noch der Abruf erteilen eine Freigabe.
- Der lokale Identitätsvergleich für bestehende GitHub-Issues erzeugt keine automatische Bindung. Abweichungen und vorgemerkte Vorgänge gehen an den Betreiber. Kein neuer Tracker oder Versandweg.

## Nachtrag am 17. Dezember · Bestand ohne Beschreibungsänderung

Der normale Export verlangt einen Marker im Text. Bestehende, separat geführte Originale können deshalb selbst nach bestätigter Identifikation nicht ohne Inhaltsänderung über diesen Weg starten. Ein Titelabgleich wäre mehrdeutig. Ein Umzug des Trackers würde die lokale Führung ändern.

Der [manuelle Weg](../../setups/entwicklung/knowledge/github.md#wie-bleibt-ein-bestehendes-original-erhalten) erhält Original und lokale Führung. Ein berechtigter Betreiber prüft und belegt die Zuordnung am vollständigen Abruf, dann die tatsächliche Statusrückmeldung am zweiten Abruf. Eine abweichende Rückmeldung sperrt. Die Belege bleiben außerhalb des Projekts. Das kostet einen weiteren Lesevorgang pro Start. Nur ein belegter Start kann zur Umsetzung führen. Automatische Bindung, Statusversand und Abschluss sind ausgeschlossen. Die beiden Wege sind nicht austauschbar.

## Wann gelten die Altregeln?

Für eine Gesamtlieferung einschließlich eines einzelnen seriellen Tickets und für jeden PR ersetzen die drei Pflichtachsen die Ausnahmen zu `entfaellt` aus [0004](0004-lokale-tickets-als-standard.md). Beim Direktauftrag trägt das Ticket die Spec. Ohne unabhängige Prüfung oder Architekturmandat bleibt die Lieferung offen. Für frühere Quittungen gilt der damalige Vertrag. Ein Nachweis, der nur einen Teil betrifft, darf als solcher fortbestehen.

## Wie wird das geprüft?

Im Quellkatalog prüfen die Szenarien `direkter-rueckweg` und `geteilte-datei` die Rollen. Tests für Ticketkontext, Einwände und Bestandsabgleich prüfen die Werkzeuge. Bei fehlender Zuordnung die Quelle berichtigen und die frühere Anfrage wiederholen. Vor einem Update den alten Katalogstand sichern und nach der Installation die Bindung und beide Einstiege neu lesen.
