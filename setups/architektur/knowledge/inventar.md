# Komponenten im Git-Baum suchen

Bei der [Bestandsaufnahme](../skills/bestandsaufnahme/SKILL.md) zuerst die Übersicht lesen. Dann einen auffälligen Ordner oder ein Wort eingrenzen. Das [Inventar](../tools/inventar.py) benötigt Python 3.10+ ohne Zusatzpakete und Git im vertrauenswürdigen Suchpfad. Aus der Git-Wurzel des Zielprojekts starten. `<Katalog>` bezeichnet die eingebundene Katalogwurzel und `<SHA>` die vollständige lokale Commit-ID.

Bei vorhandener Auswahl und Lockdatei zählt die Gesamtansicht `.agentenkatalog/` getrennt unter `ausgelassen.agentenkatalog`. Mit `--pfad .agentenkatalog` lässt sich der Teilbaum gezielt prüfen.

```text
python -I <Katalog>/setups/architektur/tools/inventar.py <SHA>
python -I <Katalog>/setups/architektur/tools/inventar.py <SHA> --pfad apps/shop --details
python -I <Katalog>/setups/architektur/tools/inventar.py <SHA> --wort rabatt
```

Das Werkzeug liest Commit-Typ und Baum per Git einschließlich `ls-tree -r -z`. Es liest keine Dateiinhalte, startet keinen Projektcode und sperrt Nachladen und Git-Ersetzungen. Index, Arbeitsbaum und nicht versionierte Dateien bleiben außen vor. `ausgelassen` zählt Links (120000) und Submodule (160000) nach Modus. Bei ungültigem Stand, fehlendem Baum, ungültigem UTF-8 oder unbekanntem Ordner endet es mit Code 2. Die Quelle klären und erneut prüfen.

## JSON auswerten

- `ordner` zählt Dateien nach den ersten maximal zwei Ordnerebenen. `marker` nennt bekannte Projektdateien wie `go.mod`, `package.json` oder `*.csproj`. Das sind mögliche App- oder Paketgrenzen.
- `geschwister` gruppiert Kinder mit gleichen relativen Pfaden. Mindestens zwei Pfade müssen in allen genannten Kindern vorkommen und mindestens die Hälfte der Dateien jedes Kindes abdecken. Größere Gruppen haben Vorrang. Die Zahlen bei `kinder` zählen Dateien. Die Fundstelle ergibt sich aus `unter`, Kind und einem Pfad in `gemeinsam`.
- `wortfamilien` zeigt gleiche Wörter aus Dateinamen in mehreren Ordnergruppen, sortiert nach Gruppen- und Dateizahl. Die Übersicht nennt zwei Beispielpfade je Wort. Trennzeichen und Wechsel von Klein- zu Großbuchstaben trennen Wörter. Die letzte Dateiendung, Wörter unter drei Buchstaben sowie `test`, `tests`, `spec` und `index` entfallen.
- `weitere` zählt gekürzte Einträge. `--details` liefert alle Gruppen, ihre Belege und die Dateiliste. `--pfad` setzt den Bezugsordner für alle Ausgabepfade, mit Git-Schreibweise ohne abschließenden Schrägstrich. `--wort` begrenzt die regulären Dateien auf ein ganzes Wort. Beide Filter lassen sich kombinieren. Die Gruppen werden im Ausschnitt neu berechnet.

Vor der Zuordnung am selben Stand Verträge, Rollen, tatsächliche Aufrufer und abweichende Beispiele prüfen. Ähnliche Testdateien können unabhängige Funktionen betreffen. Fehlende Namensgleichheit schließt gemeinsame Pflichten nicht aus. Gib dem zuständigen Architekten Stand, Kandidaten, geprüfte Fundstellen und offene Fragen zurück. Der Elternbereich entscheidet über den Zuschnitt.
