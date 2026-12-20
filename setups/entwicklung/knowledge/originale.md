# Originale aus mattpocock/skills verwenden

Die Originale liegen bytegleich unter `upstream/mattpocock-skills/` am Commit, den `bestand.json` dort nennt. Lizenz ist MIT, der Text liegt in `upstream/mattpocock-skills/LICENSE`. Grundlage sind `docs/adr/0002`, `docs/adr/0003` und `docs/adr/0008` im Katalog.

## Ein Skillname, ein Weg

Ein Skill der Quelle wird immer gleich aufgelöst. Es zählt nicht, ob ein Original ihn mit „call the Skill tool with“ nennt, ein Slash-Befehl wie `/to-tickets` oder der Nutzer beim Namen. Suche den Ordner dieses Namens in `upstream/mattpocock-skills/zuordnung.toml`. Das Feld `einsatz` entscheidet.

| `einsatz` | Welche Skills | Was der Name hier bedeutet |
| --- | --- | --- |
| `setup` | 25 der 27 dokumentierten | Die `SKILL.md` unter `upstream` im aktiven Manifest. Ausgeführt wird sie in der Rolle und an dem Ablaufschritt, der sie verlinkt, mit der `regel` der Zuordnung. |
| `ersetzt` | 2 der 27 dokumentierten | Der lokale Baustein im Feld `lokal`. `setup-matt-pocock-skills` ist der Zweig `einrichten` mit der Projektübernahme, `ask-matt` die Auftragsklassifikation in Schritt 1 des Auftragslotsen. Das Original ist kein Arbeitsweg. |
| `auf-auftrag` | 13 Extras aus `skills/in-progress` und `skills/misc` | Nicht gewählt und damit kein Arbeitsweg. Die Datei wird nicht als Anweisung geöffnet, auch nicht über ihren `pfad`. Siehe „Extras aktivieren“. |

Das Manifest ist die Auswahlgrenze. Ein Name ohne Eintrag in der Zuordnung ist am Pin kein Skill der Quelle. Sage das und frage nach dem gemeinten Ergebnis.

Bei mehreren Aufruforten entscheidet das verlangte Ergebnis. `implement` und `tdd` laufen über `umsetzen`. `pr` ist dort Berichtsvorlage und bei vorliegendem Branch über `fortsetzen` die PR-Vorbereitung. `ask-matt` klassifiziert die Absicht neu. Der Name ersetzt keine Voraussetzung des Zweigs: Ticket, Freigabe, Votum und Review bleiben. Die Rolle nennt dem Nutzer Skill, Einordnung und Weg in einem Satz. Sie leitet nicht still auf einen anderen Skill um und lässt keinen genannten still aus. Verlinkt kein Ablaufschritt ein gewähltes Original, fehlt seine Rollenzuordnung. Dann führt es keine Rolle frei aus, und die Lücke geht an die Katalogpflege.

Ein Original mit `aufruf = "nutzer"` trägt `disable-model-invocation: true`. Die Rolle öffnet es nur, wenn der Auftrag des Nutzers seinen Zweig wählt oder es beim Namen nennt.

Auch verschachtelte Aufrufe über das Manifest auflösen. Fehlt ein natives Skill-Werkzeug, lies den gebundenen Originaltext und führe die Schritte selbst aus. Melde genau diesen Weg. `grill-me` nimmt `grilling` und liest bei Bedarf vorhandenen Code und Akten. Auch Unteraufträge bleiben im Lesemandat ohne Dateiänderung. Bei Dokumentauftrag oder konkretem Produktvorhaben im Bestand außerhalb reiner Gespräche ergänzt `grill-with-docs` das Interview um `domain-modeling`. Auch dann schreibt nur, wer dafür einen Auftrag hat. Für Tatsachen im Interview gilt die frische Instanz des Originals. Für technische Quellenfragen führt der Architekturpartner **denselben** Hintergrundauftrag nach `research` aus. Rücklauf und Ausnahme vom Nutzerentscheid in Schritt 4 von `to-tickets` regeln [Ticketplan](ticketplan.md) und [ADR 0017](../../../docs/adr/0017-entscheidungswege-und-quellenstand.md).

## Extras aktivieren

Ein Extra wird erst durch seine Aktivierung im Katalog zum Arbeitsweg. Sie ist eine Katalogänderung der Katalogpflege im Auftrag des Nutzers und kein Schritt der Rollen dieses Setups.

1. Das Manifest nennt die `SKILL.md` unter `upstream`. Ein Ablaufschritt verlinkt sie und nennt ihre Regel.
2. Die Zuordnung führt den Ordner mit `einsatz = "setup"`.
3. `python shared/tools/check_catalog.py` besteht. Der Check lässt Manifest und Zuordnung nur gemeinsam gelten und verlangt jedes Original, das das Extra mit „Skill tool“ aufruft.

Das Projekt erhält die Aktivierung mit dem Katalogstand über den Zweig `einrichten`. Dort läuft derselbe Check. Bis dahin nennt die Rolle bei einem verlangten Extra seine Einordnung, seine `regel`, diesen Weg und die Katalogpflege als Empfänger. Sie führt es nicht aus, ändert nichts unter `.agentenkatalog/` und setzt nicht von sich aus ein anderes Original an seine Stelle. Einen gewählten Weg zum selben Ergebnis darf sie anbieten. Der Nutzer entscheidet.

## Weitere Wendungen der Originale

| Im Original steht | Das bedeutet hier |
| --- | --- |
| „The issue tracker should have been provided to you“ | `docs/agents/issue-tracker.md` im Projekt. |
| „publish to the issue tracker“ | Die dort beschriebene Operation. Beim lokalen Tracker ist das eine Datei unter `.scratch/`. Ein gewünschtes GitHub-Issue bleibt eine eigene Übergabe über den [GitHub-Abgleich](../skills/github-abgleich/SKILL.md). |
| Ein Verweis auf eine Datei im selben Skillordner | Die Datei neben der `SKILL.md` in `upstream`. |
| Push, Pull Request, Label, Remote | Entfällt ohne Liefermandat und steht im Bericht; mit Mandat Push und PR nach `skills/pr-vorbereitung` Schritt 7, Label und Remote nie. Siehe `capabilities/lokale-wirkung.md`. Einen verlangten Pull Request bereitet `skills/pr-vorbereitung` lokal als Datei vor. Nur bei belegtem GitHub-Ziel und vollständiger Freigabe kommt ein Befehlsvorschlag hinzu. |
| System-Temp bei `handoff` oder `improve-codebase-architecture` | Nutze `.scratch/<feature>/notizen/` im Projekt. Ohne Vorhaben wähle einen passenden lokalen Ordner unter `.scratch/`. |
| Übernahme eines `prototype` | Verweise im Entscheid auf die Probe. Nur ein beauftragter Implementierer schreibt Produktcode. |

## Parallelmodus mit `implement-spec`

`implement-spec` läuft nur, wenn der Nutzer ausdrücklich alle Tickets einer Spec in einer Sitzung verlangt. Der Wunsch wählt die Arbeitsweise. Frühvotum, Ticketfreigabe und Review ersetzt er nicht. Fehlt eine Voraussetzung des Zweigs `umsetzen`, startet kein Kind. Die Grenze der lokalen Wirkung und diese Regeln gelten für jedes Kind und für alles, was ein Kind startet. Der Auftragslotse nennt sie in jeder Übergabe.

Nur für gleichzeitig zugewiesene Zweige eines gemeinsamen Lieferstands legt der Auftragslotse vorher das Zusammenführungsticket an. Den bestehenden Merger und den gemeinsamen Basisstand benennt er nach [Akten](akten.md#parallele-zweige). Bei sequenzieller Bearbeitung gilt das bisherige Layout.

| Im Original steht | Das gilt hier |
| --- | --- |
| „implementer subagent“ je Ticket, der `tdd` aufruft | Jedes Kind ist ein Implementierer nach `delegates` mit genau einem freien Ticket. Ein Bündel läuft nicht als Kind im Parallelmodus. Für getrennte Lieferungen mit eigenem PR gilt stattdessen die [Lieferkoordination](../../../shared/knowledge/lieferkoordination.md), auch bei lokaler Zuarbeit durch Unteragenten. Die getrennte Lieferung startet an der erlaubten entfernten Zielbasis. Nur das Kind einer gemeinsamen Lieferung startet an der Spitze des Integrationsbranchs. Es durchläuft den ganzen Rollenablauf an seinem eigenen Stand `Zi`: Übernahme, Probe an der Basis, Votum vor dem Bau, `implement` mit `tdd`, `code-review`, Schlussreview am eigenen Diff und Lieferbericht. Es liefert am eigenen `Zi`. Abschluss nur mit Beleg nach `knowledge/akten.md`; ist Schlussbeleg oder Pflege offen, bleibt sein Ticket claimed. |
| „Delegate all hands-on work, including debugging“ | Am Produkt arbeitet nur ein Implementierer an seinem Ticket. Eine Aufgabe ohne Ticket wird zuerst ein eigenes Ticket, auch die Fehlersuche und die Korrektur nach dem Abschlussreview. |
| „exploration subagent“ mit Notizen „outside the repo“ | Das Kind liest nur. Seine Notizen liegen unter `.scratch/<feature>/notizen/`. |
| „own worktree“ | Ein Worktree liegt unter der Projektwurzel in einem von Git ignorierten Ordner: am Ort der Projektregel, sonst unter `.scratch/<feature>/worktrees/`. Kein Kind schreibt in Temp- oder Home-Verzeichnisse. Die Akten liegen einmal im Hauptarbeitsbaum unter `.scratch/<feature>/`: Das Kind schreibt dort nur sein Ticket und `aenderung/<NN>.md`, den gemeinsamen Record führt der Integrator. Ist kein solcher Ort ignoriert, laufen die Tickets nacheinander in je einer frischen Instanz auf dem Integrationsbranch im bisherigen Aktenlayout. |
| „merger subagent“ | Der Integrator des Zusammenführungstickets. Sein Ticket ist startfähig, auch wenn Teilbelege der Quelltickets offen sind; fachliche Blocker zwischen Quelltickets bleiben bestehen. Er führt nur konfliktfreie Merges aus. Einen Konflikt löst er nicht selbst, sondern gibt ihn an den zuständigen Implementierer des Quelltickets zurück und integriert nach dessen Korrektur erneut. |
| Draft-PR, PR-Text, Kommentare, „ready for review“ | Entfällt für Kinder und Integrator und steht im Bericht. Mit Liefermandat liefert die Hauptsitzung nach der Integration den Stand `I` als PR nach `skills/pr-vorbereitung` Schritt 7. |
| `code-review` auf dem Integrationsbranch | Der Integrationsstand ist ein eigener Stand. Ein Votum gilt für den Stand, den es nennt, und wandert nicht mit. Proben, `code-review` und Schlussvoten am Integrationsdiff regelt `knowledge/akten.md`. |
| „Communication … should be sparse“ | Gilt für den Kontext, nicht für Belege. Jedes Kind gibt die Rückgabe laut `delegates`. Der Integrator, ohne Parallelität der Auftragslotse, prüft sie gegen Ticket und Änderungsrecord und berichtet je Ticket Stand, Urteile mit Aussteller und Stand, entfallene Schritte und offene Nachweise. |

Wer behebt den Befund? Testbefunde gehen direkt an den zuständigen Implementierer, fehlende Voten an ihre Aussteller. Offene Produktentscheidungen legt der Lotse dem Nutzer im Wortlaut vor. Das betroffene Ticket bleibt offen, und was es fachlich blockiert, startet nicht.

## Vorrang

Projektregel vor Katalogregel vor Original. Die Katalogregel zu einem Original steht in `upstream/mattpocock-skills/zuordnung.toml` im Feld `regel` und am Ablaufschritt, der es verlinkt.

## Bearbeiten

Ein Original wird nicht bearbeitet. Der Katalogcheck vergleicht jede Datei mit dem Bestand. Eine andere Regel gehört in den lokalen Baustein oder in die Projektregel. Ein anderer Stand der Quelle kommt über den Pin-Wechsel der Katalogpflege. Den Auftrag dazu gibt der Auftragslotse im Zweig `einrichten` dorthin weiter und zieht danach den Katalogstand des Projekts nach.
