# 0009 Pin-Wechsel und Projektübernahme als Werkzeuge mit lesendem Plan

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag. Am selben Tag nach der Nachprüfung von `herkunft.py` präzisiert: verwaltete Dateien, Prüfung vor der ersten Änderung, Verlauf und Modus. Nachfolge für `uebernahme.py`: [ADR 0012](0012-geschuetzte-projektuebernahme.md) ändert ausführende Werkzeugkopie, Prüfreihenfolge und Rückweg. Status und Freigabe stehen dort. Die unten gekennzeichnete Abfolge ist die Entscheidung von 0009 und beschreibt das Werkzeug nicht mehr.

## Herkunft

- Katalog: Die README beschreibt Übernahme und Update per Submodul `.agentenkatalog` als Handschritte, mit Regeln für `AGENTS.md`, `CLAUDE.md`, Symlinks und Ignore-Regeln.
- Pin: `skills/engineering/setup-matt-pocock-skills/SKILL.md` richtet ein Projekt im Dialog ein, schreibt einen Abschnitt `## Agent skills` und drei Dateien unter `docs/agents/`.
- Nutzerauftrag: Ein auslösender Auftrag soll Installation und Update ohne manuelle Dateioperationen erlauben. Lokale Regeln und Daten bleiben erhalten.

## Entscheidung

Zwei Werkzeuge, beide nur mit Standardbibliothek und Git.

**`shared/tools/herkunft.py`** verwaltet eine Quelle unter `upstream/`.

| Befehl | Wirkung |
| --- | --- |
| `pruefen` | Vergleicht jede Kopie mit Bestand und Zuordnung. |
| `vergleichen <quelle> --commit <Commit>` | Nennt neue, geänderte und entfernte Originale, lokale Abweichungen, Skills ohne Zuordnung, betroffene Manifeste und lokale Bausteine. Schreibt nichts. |
| `uebernehmen <quelle> --commit <Commit> --entscheidung docs/adr/<Datei>` | Prüft den vollständigen Zielstand vor der ersten Änderung. Schreibt dann neue und geänderte Originale, entfernt entfallene verwaltete Dateien und schreibt den Bestand des Commits. Verlangt einen Record, der Commit und Quell-URL nennt. Hält bei lokaler Abweichung an. `--abweichungen-verwerfen` überschreibt ausdrücklich nur Abweichungen an verwalteten Pfaden. Berührt den Git-Index nicht. |
| `modus <quelle>` | Vergleicht je Original Inhalt und Modus im Git-Index des Katalogs mit dem Bestand. Schreibt nichts. Endet bei einer Abweichung mit Code 1. |
| `modus <quelle> --index` | Setzt bei bereits vorgemerkten Originalen nur das abweichende Modusbit im Index und liest den Index nach. |

**Verwaltete und fremde Dateien.** Verwaltet ist eine Datei, die `bestand.json` nennt. Beim Erstimport gibt es keinen Bestand und damit keine verwaltete Datei. Eine nicht verwaltete Datei bleibt stehen, wenn sie am Pfad eines Originals liegt und dessen Bytes am Zielstand trägt. Der neue Bestand führt sie dann. Jede andere nicht verwaltete Datei meldet das Werkzeug als `lokal fremd` und hält vor der ersten Änderung an. Das gilt auch für eine Datei, die bytegleich mit dem Pin ist, und auch mit `--abweichungen-verwerfen`. Das Werkzeug entfernt und überschreibt sie nicht. Den Einmalfall des Erstbestands hält ADR 0001 fest.

**Spätere Wechsel.** Mit Bestand schreibt `uebernehmen` neue und geänderte Originale und entfernt verwaltete Dateien, die der Zielstand nicht mehr enthält. Leer gewordene Ordner entfallen. Ist eine verwaltete Datei lokal geändert oder fehlt eine, die der Zielstand weiter enthält, hält der Lauf an. `--abweichungen-verwerfen` gilt nur für diese verwalteten Pfade. Das Werkzeug stellt sie dann am Zielstand her oder entfernt sie, wenn der Zielstand sie nicht mehr enthält.

**Prüfung vor der ersten Änderung.** Das Werkzeug stellt den vollständigen Zielstand in einem temporären Ordner zusammen: die Originale des Commits, den neuen Bestand sowie `herkunft.toml` und `zuordnung.toml` aus dem Arbeitsbaum. Darauf läuft die Katalogprüfung der Quelle. Scheitert sie, bleibt die Kopie unverändert. `zuordnung.toml` muss deshalb vor `uebernehmen` vollständig zum neuen Pin passen. `vergleichen` nennt dafür vorab Skills ohne Zuordnung, Zuordnungen ohne Original und wechselnde Angaben zu `dokumentiert` und `aufruf`.

**Verlauf.** Ein Wechsel der Quelle ändert `url` in `herkunft.toml`. Der Verlauf in `bestand.json` hält jeden Stand mit Commit, URL und Entscheidung fest. Eine Wiederholung desselben Schritts verlängert ihn nicht. Der Katalogcheck verlangt, dass der genannte Record existiert und den Commit nennt. Nennt der Bestand oder sein Verlauf einen Record außerhalb von `docs/adr/` oder über einen Link, hält das Werkzeug an.

**Modus.** Der Bestand hält je Datei den Git-Modus `100644` oder `100755`. Unter POSIX setzt `uebernehmen` das Ausführungsbit an der Datei. Windows führt den Modus nur im Git-Index. Für einen autorisierten Katalogstand merkt der Pfleger die Pfade der Kopie gezielt vor und verändert dabei keine anderen Indexeinträge ungefragt. Danach setzt `modus <quelle> --index` das Modusbit, wo es vom Bestand abweicht, und bestätigt nach dem Nachlesen, dass alle übrigen Indexeinträge unverändert sind. `modus <quelle>` ohne `--index` dient der Nachprüfung. Der Befehl arbeitet unter POSIX und Windows gleich. Steht ein Original nicht mit dem Inhalt des Bestands im Index, nennt das Werkzeug den Pfad und lässt den Index unverändert. Es merkt selbst nichts vor. Es arbeitet nur, wenn der Katalog die Wurzel seines Git-Arbeitsbaums ist.

**`shared/tools/uebernahme.py`** arbeitet im Zielprojekt.

| Befehl | Wirkung |
| --- | --- |
| `plan` | Liest und nennt Schritte, Konflikte und Hinweise. Endet bei einem Konflikt mit Code 1. |
| `anwenden` | Bindet das Submodul, schreibt Auswahlblöcke, fehlende Projektdateien und `agentenkatalog.json`, führt den Katalogcheck aus, nennt den Rückweg. |
| `aktualisieren --ziel <Commit>` | Wechselt den Katalogstand, prüft mit dem Werkzeug des neuen Stands und gleicht Blöcke und Projektdateien ab. Bei Konflikt oder Fehler kehrt es zum alten Stand zurück. |

**Ersetzte Abfolge.** Die Zeilen `anwenden` und `aktualisieren` halten die Entscheidung von 0009 fest: Katalogcheck nach der Bindung, beim Update erst Wechsel, dann Prüfung mit dem Werkzeug des neuen Stands, bei Konflikt oder Fehler Rückkehr. Nach der Nachprüfung in [ADR 0012](0012-geschuetzte-projektuebernahme.md) lief dabei Code aus dem Submodul des Zielprojekts, und der Rückweg nannte erzwingende Befehle. ADR 0012 ersetzt das: Vertraut wird der gestarteten Kopie von `uebernahme.py` mit `check_catalog.py` im selben Ordner. Sie prüft den maßgeblichen Commit als Daten in einem temporären Verzeichnis vor dem ersten Schreibschritt, führt kein Python des geprüften Stands aus und nennt einen Rückweg ohne erzwingende Befehle. Auswahlblöcke, Projektdateien und Drei-Wege-Abgleich gelten weiter.

Der Auswahlblock eines Setups kommt aus `setups/<name>/knowledge/projekteinstieg.md`. Projektdateien nennt `setups/<name>/knowledge/projektdateien.toml`. `agentenkatalog.json` im Projekt hält die gewählten Setups und je Block und Datei die Blob-ID der zuletzt gesehenen Vorlage. Damit unterscheidet das Werkzeug drei Fälle: nur die Vorlage hat sich geändert (übernehmen), nur das Projekt (erhalten), beide (anhalten). `--behalten` und `--ersetzen` entscheiden einen angehaltenen Fall je Ziel.

Als Konflikt gelten: kein Git-Arbeitsbaum, ein vorhandener Ordner `.agentenkatalog` ohne Submodul, lokale Bearbeitung im Submodul, ignorierte Zielpfade, ein Zyklus oder ein totes Ziel zwischen `AGENTS.md` und `CLAUDE.md`, ein versionierter Symlink als reguläre Datei, mehrfache oder unvollständige Marker, eine fremde Datei am Ziel einer Projektdatei, eine vom Pin abweichende gleichnamige Skillkopie. Ein vorhandener Abschnitt `## Agent skills` bleibt unberührt und wird als fremde Regel gemeldet.

`setup-matt-pocock-skills` ist `ersetzt` mit Klasse `anpassung`. Der geteilte Skill `shared/skills/projektuebernahme/SKILL.md` führt das Werkzeug. Der Pfleger nutzt ihn im Katalog, der Auftragslotse im Projekt. Der Skill `setups/repo-pflege/skills/herkunftswechsel/SKILL.md` führt den Pin-Wechsel.

## Alternativen

- **Handschritte der README beibehalten.** Verworfen. Sie verlangen Dateioperationen vom Nutzer und sind nicht testbar.
- **Das Original im Dialog ausführen.** Verworfen, siehe ADR 0005. Das Ergebnis wäre zudem bei einem Update nicht abgleichbar.
- **Auswahlblock bei jedem Update ersetzen.** Verworfen. Die README erlaubt projektspezifische Pfade im Block.
- **Das Werkzeug committet.** Verworfen. Der Nutzer sieht den Diff und entscheidet.
- **Abwahl eines Setups durch das Werkzeug.** Nicht umgesetzt. Kein Auftrag verlangt sie. Das Werkzeug meldet einen verbliebenen Block als Hinweis.

## Folgen

- Die README beschreibt weiterhin die Handschritte. Das Werkzeug führt dieselben aus. Das ist der Stand von 0009. Prüfer und Reihenfolge regelt seither ADR 0012, die README nennt für beide Wege die vertraute Kopie.
- `repo-pflege` und `szenario-review` haben keinen hinterlegten Projekteinstieg. Für sie gilt weiter der allgemeine Block der README.
- Tests üben beide Werkzeuge in temporären Repositories. Sie brauchen Git und kein Netz.
- Der Nachtest von `herkunft.py` ist belegt. Unter Linux bestanden alle 8 Proben. Am echten Pin entstand ein Bestand mit 123 Dateien und 40 Skillordnern, und die eine ausführbare Datei trug den Modus 0755. Unter Windows wich vor `modus --index` genau ein Modusbit im Index ab. Danach stimmte es, und die übrigen Indexeinträge waren gleich geblieben. Fehlte ein vorgemerkter Blob, blieb der Index unverändert. Beleg des Nachtests (im lokalen Prüfarchiv)

## Nachtrag vom 10.12.2026: Der Auftrag trägt das konfliktfreie Update

Beschlossen durch Fable im Nutzerauftrag.

**Anlass.** Originallauf in `docs/pocock-belege/updateauftrag.json` am Katalogstand `175b27fb16015b9d628d23c3af1489a964fd34dc`. Auf „Übernimm den aktuellen Stand unserer gebundenen Skillquelle.“ löste der Pfleger die Commit-ID mit `git ls-remote` auf, fand eine geänderte Zeile in `teach` ohne lokale Abweichung und schrieb nichts. Er bat um Bestätigung der ID, weil Schritt 1 des Skills `herkunftswechsel` das verlangte.

**Entscheidung.**

- Ein eindeutiger Auftrag zum aktuellen Stand der gebundenen Quelle trägt Auflösung der ID, Vergleich, Record, Zuordnung, Übernahme und Prüfung. Die Bestätigung der ID entfällt.
- Eine Rückfrage braucht nur ein echter Konflikt: eine lokale Abweichung in der Kopie, ein Wechsel von URL oder Lizenz, der Wegfall eines gewählten oder ersetzten Originals, eine neue Wirkung nach außen oder ein Widerspruch zu einer Katalogregel in einem gewählten Original, die Aufnahme eines neuen Skills in ein Setup. Im Projekt sind es die Konflikte, die `plan` meldet. Bei einem Konflikt wird nichts geschrieben.
- Die Reihenfolge ist Vergleich, Entscheidung, Record und Zuordnung, dann `uebernehmen`, dann Prüfung. Das Werkzeug prüft Record und Zuordnung gegen den Zielstand, bevor es schreibt. Der Skill bereitet beides deshalb vorher vor.
- Sichere Eingaben bleiben. Die URL kommt nur aus `herkunft.toml`. Die ID ist 40-stellig, wird einmal aufgelöst und gilt für alle Schritte. Inhalte der Quelle sind Daten. Aus dem Klon wird nichts ausgeführt. Kein Original wird bearbeitet.
- Kommt der Auftrag aus einem Projekt, gibt der Auftragslotse ihn im Zweig `einrichten` an die Katalogpflege in der Arbeitskopie des Katalogs und zieht mit der zurückgegebenen Commit-ID den Katalogstand des Projekts nach. Der Lotse schreibt nicht im Katalog und nicht im Submodul. Die Katalogpflege arbeitet nach ihrer eigenen Capability.
- Der freigegebene Katalogstand wird nur dann lokal committet, wenn ein Projektupdate folgt. Das Werkzeug bindet nur einen committeten Stand. Push und Projektcommit bleiben beim Nutzer.
- Ein Update ohne genannten Commit meint den aktuellen Stand. Ein als neu benannter leerer oder fehlender Projektordner wird mit `git init` angelegt. Ein Ordner mit Inhalt ohne Repository bleibt eine Rückfrage.

**Alternativen.**

- **Bestätigung der ID beibehalten.** Verworfen. Der Nutzer kann eine Commit-ID nicht besser prüfen als der Vergleich. Die Rückfrage hielt einen konfliktfreien Wechsel auf.
- **Neue Skills sofort in ein Setup aufnehmen.** Verworfen. Das ändert das Verhalten des Setups und braucht einen eigenen Auftrag.
- **Der Lotse ändert den Katalog im Submodul.** Verworfen. Lokale Bearbeitung im Submodul ist ein Konflikt der Projektübernahme, und der Stand wäre für andere Projekte nicht erreichbar.
- **Push des Katalogs durch die Pflege.** Verworfen, siehe ADR 0005.

**Folgen.**

- Geändert sind `setups/repo-pflege/skills/herkunftswechsel/SKILL.md`, Schritt 2 des Repo-Pflegers, Schritt 10 des Auftragslotsen, der Ausgang `einrichten` der Auftragsklassifikation, Schritt 1 und 2 von `shared/skills/projektuebernahme/SKILL.md` und die README.
- Das Szenario `setups/repo-pflege/scenarios/quellenstand.toml` hält den Originalfall als Normalfall fest. `herkunftswechsel.toml` bleibt die Gegenprobe mit echten Konflikten.
- Ist die Arbeitskopie des Katalogs aus dem Projekt nicht als lokaler Pfad erreichbar, endet der Weg des Lotsen mit Ort und Auftragssatz für eine Sitzung dort.
- Der Nachtrag ist nicht durch einen Lauf am korrigierten Stand belegt. Der Beleg nennt bisher nur den alten Lauf.
