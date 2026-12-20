# 0035 · Wirkungsinventar vor dem Bau

17. Dezember 2026 · Entscheidung der Katalogpflege zum Nutzerauftrag zur Arbeit mit Claude Code. Gilt für Architektur und Entwicklung. Ergänzt 0034 (`docs/adr/0034-bereichswissen-laden.md`) an der dort benannten Grenze. Statt der dort erwogenen frischen Frühprüfung genügt die Suche der Solution im vorhandenen Kontext.

## Anlass

In einer Projektlieferung mit mehreren Prüfrunden lagen viele fehlende Informationen schon im Code oder in früheren Entscheidungen. Sie wurden erst im Review abgefragt.

Die gemeinsame Ursache: Vor dem Bau hat niemand festgehalten, wer denselben Wert schreibt, liest, prüft oder ableitet. Der Kundenentscheid nannte „Leser und Schreiber“. Gesucht wurde aber nur in der Datei des Lesers. Die Wirkungsfrage stellte erst die Schlussprüfung. Eine Korrektur folgte dem Wortlaut des Befunds statt der Regel dahinter und ließ ein abgeleitetes Feld aus. Im Modell vor 0034 lieferten die Bereichsvoten diese Breite vor dem Bau. 0034 hat sie entfernt, aber nichts an ihre Stelle gesetzt.

## Entscheidung

- Vor dem Bauauftrag mit Architekturbezug hält die Solution im Sichtwechsel ein [Wirkungsinventar](../../shared/knowledge/wirkungsinventar.md) fest: Wirkung (W) und abgeleitete Daten (D), belegt durch eine Suche im ganzen Arbeitsbaum und durch die Auflagen aller Akten und Voten zum Ticket. Eine Tatsache, die sie nicht klären kann, gibt sie als offene Frage mit. Eine offene Wahl bleibt nach dem Ticketplan gesperrt, eine Produktfrage geht über den Lotsen an den Nutzer.
- Der Implementierer baut erst mit Inventar. Vor jedem Commit beantwortet er Laufzeit (L) und Aussagen (A), vor jeder Korrektur die Korrekturregel (K).
- Die Schlussprüfung bleibt unabhängig und ermittelt ihren Umfang selbst. Sie kennzeichnet jeden Befund nach dem Wirkungsinventar.

## Warum

Die Suche kostet wenige Aufrufe im vorhandenen Kontext. Eine zusätzliche Korrektur- und Prüfrunde hat im Messlauf rund 30 Millionen Eingabetokens gekostet. Die Leitfragen sind allgemein gehalten, damit sie für jedes Ticket gelten. Die Kennzeichnung im Review zeigt, ob sie greifen.

Grenze: Läufe, die von der Umgebung abhängen, fängt das Inventar nicht. Für sie bleibt der benannte Empfänger. Ein Inventar kann Lücken haben. Deshalb ersetzt es die eigene Wirkungsermittlung der Schlussprüfung nicht.

## Nachweis und Rückweg

Das Szenario `setups/entwicklung/scenarios/wirkungsinventar.toml` prüft die Grenze zwischen Inventar und Korrektur. Am nächsten Ticket der Lieferung werden Runden, Befunde aus Korrekturen und Inventarlücken gegen den früheren Messlauf gezählt.

Rückweg: Diese Entscheidung zurücknehmen und die Verweise auf das Wirkungsinventar aus Rolle und Skills entfernen. 0034 gilt dann unverändert. Matt Pococks Originale bleiben unberührt.
