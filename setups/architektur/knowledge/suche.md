# Vom Wunsch zur Anforderung

Im Zielprojekt dient die [Karte](archiv.md) zur Orientierung, das Lastenheft am Commit als Quelle. Der [Index](wirkung.md) verbindet stabile IDs mit Eigentümern, Voraussetzungen, Dateien und Symbolen außerhalb des Quellcodes. Normale relative Markdown-Links funktionieren auch in einem lokalen Notizarchiv. Keine Quellkommentare und kein separater Suchdienst erforderlich.

## Im Interview

1. Welche Begriffe aus dem Wunsch und dem Glossar würden die Betroffenen verwenden? Suche kurz mit dem Wortlaut und ergänze bis zu acht Fachbegriffe separat. Prüfe jede genannte Einheit einzeln, wenn ein gemeinsamer Abruf eine verdeckt. Für Fachfremdes keine Produktbegriffe erfinden. Prüfe getrennte Begriffe für mehrdeutige Produkte oder Kanäle. Fehlt der Index, nutze Karte, Textsuche und [Bestandsaufnahme](../skills/bestandsaufnahme/SKILL.md).
2. Welche Kandidaten passen wirklich? Öffne die genannten Originalzeilen am selben Stand samt Status, Herkunft und Widersprüchen. Folge den Voraussetzungen und prüfe auch weitere Nutzer einer geänderten Pflicht. Ein Treffer ist ein Hinweis. Kein Treffer beweist weder das Fehlen einer Pflicht noch einen Produktentscheid.
3. Welche Entscheidung bleibt offen? Übermittle dem Auftraggeber, beim Interview dem Lotsen, nur den Auftrag im Wortlaut, passende IDs, Stand, Fundstellen, Betroffene und entscheidbare Alternativen. Nach einer Antwort neu betroffene Verträge ergänzen. Vor der Spec geänderten Umfang erneut bestätigen lassen. Bei einer Lieferung den vollständigen Diff prüfen.

Aus der Projektwurzel mit Python 3.10+ und Git, ohne Installation. Die Dateipfade gelten bei der regulären Projektübernahme.

```powershell
$B = git rev-parse HEAD
$tool = '.agentenkatalog/setups/architektur/tools/finden.py'
python -I $tool $B 'Wie viel hätte das vorher gekostet?' --begriffe 'Vergleichspreis Rabatt' --kurz
python -I $tool $B 'V1'
python -I $tool $B 'preis.ts#preis' --limit 2 --zeichen 1800
git show "${B}:architektur/rabatt.md"
```

[finden.py](../tools/finden.py) liest ausschließlich versionierte reguläre Git-Dateien. Uncommittete Änderungen separat abgleichen. Je ID eine eindeutige eigene Zeile im referenzierten Lastenheft, etwa `V1 | Preis und Herkunft erhalten` oder eine Tabellenzeile mit ID am Anfang der ersten Zelle. Andere Erwähnungen innerhalb eines Absatzes sind möglich. Optionale `keywords` pro Anforderung in `architektur/wirkung.json` sind projektübliche Kurzformen oder Synonyme, z. B. `["Preisnachlass", "Rabatt"]`. Die Regel selbst bleibt im Original. Halte die Kriterienzeile knapp und verlinke Details beim Eigentümer.

Trage technische Kurzbegriffe wie `CAN`, `IO` oder `C++` einzeln in `keywords` ein. Die alleinige Frage `CAN` findet die so markierten Anforderungen direkt. Satzzeichen bleiben beim Abgleich erhalten, Groß- und Kleinschreibung ist unerheblich. Mit `--begriffe CAN` kommen die zugehörigen IDs zu den Treffern der Frage hinzu. Ein gewöhnliches „can“ im Satz bleibt ein Stoppwort.

Der Standard ist SQLite FTS5 mit BM25 auf einem flüchtigen Index im Speicher. Die Anfrage wird als Text behandelt. Ohne FTS5 oder mit `--index` nutzt das Werkzeug die gewichtete Wortsuche. Die Ausgabe `suche` nennt den Weg. Exakte IDs und Bindungen haben Vorrang. Die gewichtete Suche bevorzugt seltene Wörter und vollständige Suchbegriffe, berücksichtigt Schreibvarianten und Wortbestandteile und nennt standardmäßig höchstens drei direkte Treffer. `folgt` nennt Vorgaben, die ein Treffer voraussetzt. `--kurz` verweist auf diese nur mit `nachlesen`. `weitere` zählt zurückgestellte direkte Kandidaten, `rest` die nicht ausgegebenen Belegzeilen. Bei offenem Umfang gezielt nach ID wiederholen oder das Zeichenlimit erhöhen. Standard sind 4 800 Zeichen. Exit 1 meldet offene Belege, leere Treffer oder durch das Zeichenbudget abgeschnittene Belege. Ein positives `weitere` fordert bei unklarer Auswahl eine zweite, präzisere Abfrage. Das Limit der Rangliste allein ist kein Fehler. Exit 2 zeigt einen ungültigen Aufruf oder unbrauchbaren Stand. Exit 0 bewertet nur die Suchausgabe.

## Pflege und optionale Vektoren

- Was ist seit der letzten Bestätigung anders? Prüfe vor dem Erneuern der [Fingerabdrücke](wirkung.md) beide Fassungen, die bisherige Zusage und die Gegenprobe. Die Textsuche allein validiert keine Symbolimplementierung. Neue oder fehlende Kanten, Umzüge und Austritte im Archiv des alten und neuen Eigentümers nachführen.
- Für lokale Embeddings gibt `--export` anstelle der Frage `{commit,digest,docs}` aus. Die Texte enthalten interne Kriterien. Nur mit einem geprüften lokalen Encoder verarbeiten. Einen optionalen Cache außerhalb der versionierten Projektakten nach Commit, Digest und genauer Modellrevision trennen. Bei Änderung der Texte, des Modells oder der Vorverarbeitung verwerfen.
- Für `--vektoren` dem Werkzeug lokales UTF-8-JSON auf stdin geben. Gefordert sind `commit`, `digest` aus dem Export, `model` als Versionskennung, `docs` mit einem numerischen Vektor je ID, `query` im Wortlaut der CLI-Frage einschließlich optionaler Suchbegriffe nach einem Leerzeichen und `vector` für diese Frage. Stand, Prüfsumme, IDs, Dimensionen und endliche Norm müssen passen. Der Aufrufer gewährleistet dieselbe Modellrevision für beide Seiten. Kosinusähnlichkeit ergänzt die gewichtete Wortsuche. Für die Standardsuche wird kein Modell geladen. Bei Fehler ohne Vektoren wiederholen. Keine automatische Installation, Übertragung oder Freigabe.
