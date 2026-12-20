# Vom Lieferdiff zum Prüfweg

Der Eigentümer pflegt in `architektur/wirkung.json` die fachlichen Beziehungen. Die [Analyse](../tools/wirkung.cjs) liest bei jedem Aufruf die Codebeziehungen neu aus zwei Git-Bäumen und gibt den Teilgraphen als JSON zurück. Das Lastenheft bleibt maßgeblich. Den Graphen weder als zweite Spezifikation noch als Freigabe behandeln.

Sind `agentenkatalog.json` und `.agentenkatalog/manifest.lock.json` vorhanden, bleiben eingebettete Werkzeuge außerhalb des Produktgraphen. Ihre Dateien bleiben im Diff sichtbar. Prüfe sie getrennt mit `uebernahme.py pruefen`. Unzugeordnete Änderungen bleiben offen.

## Fachliche Zustandswechsel

Welche Anforderungen teilen denselben Zustand? Ergänze für ihre Schreiber, Leser und Schutzregeln die [Zustandsprüfung](zustandswirkung.md) mit `architektur/zustaende.json`. Suche beim Planen ab der bekannten ID. Liegt die Datei an Basis oder Ziel vor, prüfe beim Review beide vollständigen Berichte für denselben Diff. Gleiche die vereinigten IDs und Prüfwege mit den Originalen ab. Die statische Codeanalyse wertet `zustaende.json` nicht aus.

Ist die Reihenfolge Teil des Vertrags? Ergänze bei der betroffenen Anforderungs-ID etwa `"transitions": [{"from":"offen","event":"buchen","to":"erledigt","guards":["Q1"],"steps":["speichern","Kalender melden"]}]`. Vorbedingungen referenzieren IDs aus `requires`. Ohne Vorbedingung gilt `guards: []`. Die Schritte stehen in fachlicher Reihenfolge. Die Analyse prüft die Struktur und ermittelt bei Änderungen die betroffenen IDs. Das Lastenheft erklärt das Ergebnis. Der Eigentümer prüft die tatsächliche Reihenfolge mit einer positiven und einer unterscheidenden negativen Probe.

## Im Zielprojekt einrichten

Versioniere die Zuordnungen zusammen mit der jeweiligen Änderung. Beispiel für einen Ausschnitt mit Preisgrenze, Zustandsänderung und Anzeige in einem anderen System.

```json
{
  "version": 1,
  "parents": {"shop": null, "preise": "shop", "rabatt": "preise", "web": "shop", "stand": "preise"},
  "relations": [
    {"from": "rabatt", "kind": "reports_to", "to": "web"},
    {"from": "rabatt", "kind": "writes", "to": "stand"},
    {"from": "web", "kind": "reads", "to": "stand"}
  ],
  "requirements": {
    "V1": {"owner": "rabatt", "ref": "architektur/rabatt.md", "requires": ["P1"]},
    "P1": {"owner": "preise", "ref": "architektur/preise.md", "requires": ["Q1"]},
    "Q1": {"owner": "shop", "ref": "architektur/shop.md", "requires": []},
    "W1": {"owner": "web", "ref": "architektur/web.md", "requires": ["Q1"]}
  },
  "symbols": {
    "preis.ts#preis": ["V1"],
    "preis.ts#eintragen": ["P1"],
    "preis.ts#liste": ["P1"],
    "web.ts#anzeige": ["W1"]
  },
  "files": {"test/preis.test.ts": ["V1"]}
}
```

- `parents` registriert jede stabile Bereichs-ID einmal mit ihrem primären Elternbereich. Jede Kette endet mit `null` bei ihrer Solution. Portfolioverträge zusätzlich bei den zuständigen Solutions und der Enterprise-Instanz abgleichen.
- `relations` ist in v1 optional. Beide Enden müssen in `parents` stehen. `reports_to` führt vom Kind zu einem weiteren Elternbereich, `contains` in Gegenrichtung. Im Beispiel dient dieselbe Komponente Rabatt den Systemen Preise und Web. Sie behält einen Eigentümer und eine Akte. Die Hierarchie muss über alle Kanten hinweg zyklenfrei sein.
- Trage auch fachliche Beziehungen ohne Codekante ein. `from` nutzt (`uses`), liest (`reads`), schreibt (`writes`), startet (`triggers`) oder beobachtet (`observes`) das Ziel `to`. Hier teilen sich Rabatt und Web den Preisstand. Begründe diese Beziehungen beim Eigentümer. Nutzungszyklen sind zulässig.
- `requirements` nennt je eindeutiger ID Eigentümer, versionierten Belegpfad ab Git-Wurzel und die direkt vorausgesetzten IDs. `V1` setzt `P1` voraus, damit auch `Q1`. Beide Beziehungen müssen zyklenfrei sein. Schreibe die ID als eigenes Wort, etwa in die erste Tabellenspalte. Die erste Fundzeile ist eine Lesehilfe. Verifiziere Inhalt, Status und Gültigkeit am Original.
- `symbols` ordnet benannte Deklarationen auf Modulebene über `Pfad#Name` einer oder mehreren IDs zu. `files` gilt für ganze Dateien einschließlich sonst nicht einzeln zugeordneter Symbole. Nutze dies nur bei belegter gemeinsamer Geltung, etwa für einen Test. Verwende exakte Git-Pfade mit `/`. Keine Platzhalter. Bei Umzug, Entfall oder Hochstufung die aktive Zuordnung ändern und die [Historie im Archiv](archiv.md) pflegen.

## Start und Rückgabe

Aus der Git-Wurzel mit vertrauenswürdig installiertem Node, Git und einer vorab geprüften TypeScript-Compilerdatei außerhalb des Zielprojekts. Git muss über einen absoluten `PATH`-Eintrag außerhalb des Projekts erreichbar sein. Das Werkzeug verwirft geerbte `GIT_*`-Variablen für den Git-Aufruf. Erprobt mit Node 24.14.0, Git 2.45.2 und TypeScript 5.9.3. Beide Stände müssen als lokale Commits vorliegen. Beispiel für PowerShell mit dem letzten Commit und seinem ersten Elternstand.

```powershell
$env:ARCH_TYPESCRIPT = (Resolve-Path -LiteralPath '<geprüfter Pfad zu typescript.js>').Path
$B = git rev-parse HEAD^
$I = git rev-parse HEAD
$tool = '.agentenkatalog/setups/architektur/tools/wirkung.cjs'
node $tool $B $I
node $tool --kurz $B $I Q1
node $tool $I $I Q1
node $tool $I $I 'preis.ts#liste'
node $tool --bindings $I
node $tool --stellen $B $I
node $tool --stellen $I $I 'preis.ts'
```

Ersetze Compilerpfad und Stände durch die vereinbarten Werte. Für den PR die fixierte Basis des ganzen Lieferumfangs verwenden. Die Suche nach ID, Symbol oder Datei ergänzt den Diff. Mit zweimal demselben Commit erhältst du eine reine Suche. Eine ID führt auch zu den auf ihr aufbauenden Kriterien, ein Symbol über seine IDs zu den Voraussetzungen und Eigentümern.

Für eine erste Übersicht bei großen Bäumen liefert `--kurz B I [Suche]` dieselbe Prüfung und denselben Exit in einer JSON-Zeile. `diff` zählt die Pfade. Je Seite stehen Commit, `levels`, `ids` und unter `counts` die Anzahlen der Startpunkte, Symbole, Dateien und Codekanten samt Kantenarten. Bei einem Index mit `relations` zählt `counts.relations` die erfassten Bereichsbeziehungen im Ausschnitt gesondert. `gaps.total` zählt alle erkannten Lücken des Stands, auch außerhalb der Suche. `byKind` gliedert sie nach Art. `examples` zeigt höchstens fünf Beispiele aus verschiedenen Arten mit je bis zu 200 Zeichen, `omitted` zählt die übrigen Meldungen. Für das Urteil denselben Aufruf ohne `--kurz` auswerten. Die kurze Ausgabe spart Lesekontext, der Prüfaufwand bleibt vergleichbar.

1. Vergleiche `diff` mit dem vollständigen Lieferumfang. Jeder Pfad erscheint auf den Seiten, auf denen er existiert. Prüfe bei Umzügen die Löschung in `B` und die Anlage in `I`, gleiche beide über die IDs und den Lebenslauf ab. Prüfe auch alte Aufrufer. Test-, Archiv- und Hilfsdateien gehören zum Diff.
2. Folge je Stand von `seeds` über `edges` zu `symbols` und `files`. Eine Kante führt vom Nutzer zum Ziel mit Art, Zeile beim Nutzer und gegebenenfalls Bedingungsausdruck. Beispielhaft erreicht eine Änderung an `preis` über den Aufruf von `eintragen` dessen Schreibziel `liste` und von dort rückwärts den Leser `anzeige`. Überprüfe am Code, ob die Wirkung tatsächlich eintritt.
3. Prüfe `relations` am Original. Für die Suche nach Beteiligten verfolgt das Werkzeug fachliche Beziehungen in beide Richtungen. So erreicht der Schreiber über den Zustand auch den Leser. Jede ID wird einmal besucht. Bei neu erreichten Bereichen sind ihre Anforderungen Prüfkandidaten. Von dort verfolgt die Prüfung auch abgeleitete Kriterien, deren Bindungen und Aufrufer bis zu weiteren Fachbeziehungen. Prüfe bei einer reinen Bereichsverknüpfung manuell, welche ihrer Symbole konkret betroffen sind. Die Zuordnung allein belegt keine konkrete Codewirkung. Reine Änderungen im Index erfassen geänderte Eltern am Kind sowie entfernte Kanten in `B` und neue in `I`. Umsortieren der Beziehungen allein ändert den Prüfweg nicht.
4. Lies die Belege unter `requirements` und gleiche geltende Standards und Ausnahmen ab. Erst nach den fachlichen Wirkungen folgen Voraussetzungen und alle Elternwege. Ein gemeinsamer Vorfahr zieht keine Geschwister hinzu. Führe für den PR die Prüfwege beider Stände zusammen. `levels` ordnet nach dem längsten Weg zur Solution. Im Beispiel prüfen zuerst Rabatt und Stand, danach Preise und Web, zuletzt Shop. Gemeinsame Eltern prüfen einmal nach allen betroffenen Kindern. Hole die Zustimmung jedes betroffenen Systems am selben Stand ein. Kläre bei Zuständigkeitswechsel das alte und neue Mandat. Gib Originalvoten und Lücken an die [Wirkungsprüfung](../skills/wirkungspruefung/SKILL.md) zurück.

Vertauschte benannte Deklarationen auf Modulebene sind im Diff auch bei gleichen Symbolfingerabdrücken Startpunkte. Der Vergleich erfasst die relative Reihenfolge gemeinsamer Namen derselben Datei. Wandert eine Deklaration über eine freie Anweisung, prüfe zusätzlich die Datei. Die tatsächliche Reihenfolge zur Laufzeit bleibt am Original zu prüfen.

Bei einer reinen Ergänzung einer bestehenden benannten Reexport-Liste wie `export { preis, spanne } from './preise'` bleiben die Sammeldatei und die neu exponierten Ziele Startpunkte. Das gilt bei eindeutig aufgelösten lokalen Deklarationen, bereits vorhandenem Wertexport und unverändertem übrigen Modul. Entfernte, ersetzte oder umgeleitete Exporte, Sternexporte und zusätzliche Moduleffekte führen weiter zur breiten Prüfung. Offene benannte relative Reexports in geänderten Dateien erscheinen als Lücken. Prüfe dynamische und externe Konsumenten gesondert.

Die Zahl der Startpunkte sagt wenig über die Zahl der erreichbaren Wirkungen aus. Ein geändertes Lastenheft nimmt alle auf diese Datei verweisenden Kriterien und deren abhängige Zusagen mit. Verfolge unerwartet breite Ergebnisse auch über `ref` und `requires`. Ändern sich zwei Verpflichtungen unabhängig? Verlinke ihre Belege als eigene Markdown-Dateien im selben Bereich mit getrennten `ref`. Behalte IDs, Eigentümer und echte Abhängigkeiten. Prüfe bei der Trennung auch den umgekehrten Fall. Eine Änderung jeder Pflicht muss ihre eigenen Verbraucher weiter erreichen.

## Wo steht die Deklaration zu einer ID?

Für die Suche ab einem einzelnen Zustand oder Kriterium nutze den [Belegpfad](belegpfad.md). Zum Vergleich aller direkten Symbolbindungen liefert `--stellen B I` eine JSON-Zeile mit der TypeScript-Version und den Seiten `B` und `I`. Suche je Seite unter `symbols` nach allen Einträgen mit der gesuchten ID. Nur direkte Bindungen an benannte Deklarationen auf Modulebene zählen. Der normale Wirkungsbericht bezieht auch Dateizuordnungen in den Prüfweg ein. Im Stellenbericht stehen sie separat unter `files` für die gelesenen Quellpfade.

Beispiel für einen Ausschnitt einer Seite mit zwei direkten Bindungen und einer zusätzlichen Dateizuordnung.

```json
{
  "symbols": {
    "preis.ts#preis": {"file":"preis.ts","name":"preis","start":12,"end":17,"ids":["V1","P1"]}
  },
  "files": {"preis.ts":["Q1"]}
}
```

Öffne am jeweiligen `commit` die Zeilen `start` bis `end`, beide ab 1 und einschließlich. Die Spanne folgt dem TypeScript-Deklarationsknoten ohne vorangestellte Kommentare. Bei mehreren Variablen derselben Anweisung erhält jede ihre eigene Spanne. Nach Verschiebung neu abrufen. Eine entfernte Bindung bleibt auf der alten Seite nachweisbar. Kläre ihren Verbleib selbst bei unverändertem Code.

Bei einer Destrukturierung zählt der tatsächlich gebundene Name, auch in verschachtelten Objekt- und Arraymustern. In `const buchen=()=>1, {lesen: anzeigen}=obj` sind das `buchen` und `anzeigen`. Die Stelle des zweiten Namens umfasst das Bindungselement `lesen: anzeigen`. Eine zweite Deklaration desselben Namens sperrt Stelle und Fingerabdruck auch bei unveränderter erster Zeile. Im Wirkungsbericht bleibt der Prüfweg mit `line: null` offen. Prüfe bei Destrukturierung zusätzlich die gesamte Anweisung und ihre gemeinsame Datenquelle.

Für die Bestandsaufnahme ergänzt `--stellen B I Pfad` die ungebundenen Deklarationen dieses einen exakten Git-Pfads mit `ids: []`. Unter `methods` stehen zusätzlich eindeutige Methoden mit Bezeichner und Körper direkt in benannten Klassen, etwa `preis.ts#Warenkorb.summe`. Ihre `ids` bleiben leer. Sie dienen nur zum Nachlesen. Dateibindungen und Klassenbindungen belegen keine einzelne Methode. Prüfe die passende Pflicht am Original, bevor du eine Moduldeklaration unter `symbols` einträgst.

Ein gleichnamiges Feld, ein Getter oder Setter oder eine weitere Methode lässt die Methodenstelle offen. Der Vergleich erfasst Bezeichner und Zeichenkettenliterale. Prüfe dynamisch berechnete Namen, Zuweisungen und geerbte Mitglieder am Original.

Bei fehlender oder mehrdeutiger Deklaration oder Syntaxfehlern liefert `gaps` den Grund. Prüfe bei einer Dateisuche auch einen auf einer Seite fehlenden Pfad. Unbekannte IDs entfallen, bei doppelten Indexschlüsseln bleiben alle Bindungen offen. Der Abruf liest Index, Anforderungsbelege und die ausgewählten Quellen. Er prüft weder Fingerabdrücke noch Aufrufketten. Dafür folgen Bindungsprüfung und vollständige Wirkungsprüfung am selben Stand.

## Bindungen ohne Codekommentare prüfen

1. Ordne im Index dem Kriterium etwa `preis.ts#preis` unter `symbols` und einen externen Vertrag wie `vertraege/Preise.md` unter `files` zu. Ein `ref` allein prüft nur das Vorkommen der ID. Committe den Stand und rufe `node $tool --bindings $I` mit dessen vollständiger ID auf. Die einzige JSON-Zeile enthält `commit`, die ermittelbaren SHA-256-Werte in `fingerprints` und die Liste `gaps`. Dieser Kurzlauf liest nach der Baumliste nur Index, Belege und gebundene Dateien. Er untersucht keine Aufrufketten oder Importe.
2. Prüfe je Vorschlag Inhalt, Pflicht und Eigentümer am Original. Übernimm nach Klärung das vollständige Objekt `fingerprints` neben `files` in den Index. Das Werkzeug schreibt nichts. Während der Einführung bleibt ein v1-Index ohne dieses Feld lesbar und liefert Vorschläge ohne Driftvergleich. Sobald das Feld existiert, braucht jeder Schlüssel aus `symbols` und `files` genau einen Wert aus 64 kleinen Hexzeichen. Fehlende, zusätzliche, ungültige oder veraltete Einträge erscheinen auch beim normalen Diff in `gaps`. Dort fällt auch die Entfernung des gesamten Felds seit der Basis auf.
3. Bei Drift gleiche die Änderung mit der Vereinbarung ab. Entscheide mit dem Eigentümer, ob die Implementierung zu korrigieren oder die Bindung samt fachlichem Beleg fortzuschreiben ist. Fehlende und mehrdeutige Deklarationen liefern keinen Vorschlag. Bei Umzug den neuen Pfad selbst zuordnen, bei Löschung die bisherige Pflicht und deren Nachfolge klären. Versioniere nach der Prüfung und wiederhole Kurzlauf und vollständigen Diff an der neuen Commit-ID.

Der Symbolwert bindet den UTF-8-Text der gesamten Anweisung auf Modulebene gemäß TypeScript `getText()`. Vorangestellte Leerzeilen und Kommentare ändern ihn nicht. Formatierung im Inneren, ein geänderter Funktionskörper bei gleichem Namen und Änderungen in derselben Mehrfachdeklaration ändern ihn. Der Dateiwert bindet die exakten Git-Bytes einschließlich Zeilenenden. Der Index selbst eignet sich wegen Selbstbezug nicht als Dateibindung. Gleiche Werte garantieren keine fachliche Gleichheit, etwa bei geänderten Abhängigkeiten oder vertauschten IDs.

## Reichweite und Lücken

Exit **0** bedeutet keine erkannten Lücken im untersuchten Ausschnitt. Bei **1** die `gaps` je Stand abarbeiten. Bei **2** nennt `error` das Ausführungshindernis. Ein fehlender Index, unbekannte Kanten oder nicht erfasste Änderungen lassen die Zuständigkeit offen. Für jede Lücke am Original Pfad, Zeile, Stand, Aufrufer, Wirkung, Kriterium und zuständigen Eigentümer ermitteln. Die konkrete Gegenprobe samt Ergebnis vom Implementierer verlangen. Manuellen Abgleich mit Beleg und Restlücke an den Auftraggeber zurückgeben. Korrigierte Zuordnungen und neue Lieferstände erneut prüfen.

Ein fehlendes Blob-Objekt oder ungültiges UTF-8 beim Textlesen lässt den betroffenen Pfad offen (Exit **1**). Lesbare Teile bleiben prüfbar. Aus einem unlesbaren Index folgen keine Zuordnungen und aus einer unlesbaren Quelle keine Symbolwerte. Auch fehlende Verweise auf solche Dateien können weitere Lücken verursachen. Vor einem Urteil die fehlenden Objekte bereitstellen oder die Kodierung klären und erneut prüfen.

Das Werkzeug liest Index, Belege und Quelltext als UTF-8 aus Git, ohne Checkout, Projekt-Build oder Laden von Paketen aus dem Zielprojekt. Der Compiler löst statische JS/TS-Verweise im virtuellen Dateibaum auf. Gemeinsam genutzte Modulvariablen werden als ganzer Zustand verfolgt. `read/write` umfasst auch vermutete Änderungen anhand von Methodennamen wie `push` oder `set`. `condition` zeigt den nächsten erkannten Bedingungsausdruck. Eine Kante kann mehr Leser erreichen als eine konkrete Ausführung.

Ordne Qt-Übersetzungen mit Endung `.ts` unter `files` zu. Die Analyse erkennt je Stand `<!DOCTYPE TS>` nach optionaler XML-Deklaration und ein umschließendes `<TS>…</TS>` mit möglichen Attributen. Sie prüft die Dateibindung und gegebenenfalls den Fingerabdruck. Symbolbindungen und Modulimporte daraus bleiben offen. Prüfe XML-Inhalt und Verbraucher gesondert. Bei unklarer Signatur bleibt die TypeScript-Prüfung aktiv.

Klassen und innere Funktionen werden bei ihrer äußeren Deklaration betrachtet. Der Graph kann dynamische Aufrufe, indirekte Mutation, externe Pakete, Pfad-Aliase, andere Sprachen, Datenbank-, Ereignis- und Dienstgrenzen übersehen. Prüfe diese sowie Änderungen am Arbeitsstand immer zusätzlich. Beim Lesen teilt das Werkzeug Git-Objekte nach Größe in Pakete bis 32 MiB auf. Größere Einzelobjekte liest es separat. Bei fehlendem Zugriff oder zu großen Eingaben (256 MiB je Git-Ausgabe einschließlich Kopf) denselben Prüfweg manuell belegen.
