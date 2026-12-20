# Lokaler Abgleich mit GitHub

Die Projektführung führt den Tracker. Der Katalog liest einen bereitgestellten Stand und gibt Entwürfe aus. Die externe Durchführung bleibt beim berechtigten Betreiber. Es gibt keinen Empfänger für Webhooks, keine Hintergrundsynchronisation und keinen Schreibzugriff auf GitHub. Ausnahmen sind ein Pull Request mit Liefermandat nach der [PR-Vorbereitung](../skills/pr-vorbereitung/SKILL.md) und, wenn das Mandat ihn nennt, dort in Schritt 7 der Abschluss gelieferter Issues ohne Marker oder Bindung. Gebundene Issues schließt weiter der Betreiber über den Exportweg. Ohne GitHub-Auftrag und ohne Bindung bleibt die lokale Ticketführung unverändert.

## Wie bleibt ein bestehendes Original erhalten?

Bei lokaler Führung und ausdrücklich beauftragter Weiterarbeit an unveränderten GitHub-Issues ohne Marker prüft der Betreiber die manuelle Zuordnung. Kein Export, keine neue Bindung. Bei einem Marker, einer Bindung, Vormerkung oder Abnahmeakte im Vorhaben gilt weiter der Exportweg. Der Katalog liest nur. Für den Statuskommentar ist ein eigenes Betreibermandat nötig.

1. **Ist es der gleiche Auftrag?** Vergleiche [Bestand](ticketkontext.md#welche-externe-zuordnung-ist-belegt), Original, Plan und Ticket am echten Kopf. Lies alle Kommentare und Vorleistungen. Prüfe Kontext, Rechte, Zuständigkeit, Entscheidungen und fällige Auflagen. Kläre eine abweichende Wirkung vor der Übernahme. Der Betreiber belegt die Sichtung außerhalb des Projekts. Das Werkzeug prüft Konsistenz. Wer den Beleg ausgestellt hat und ob der Abruf vollständig ist, prüfe selbst.
2. **Wer übernimmt?** Nur bei `uebergabe_pruefen` die [Ticketführung](../skills/ticketfuehrung/SKILL.md) anwenden. Status und eine einzige neue Zeile unter `## Comments` festhalten. Muster für den UTC-Tag der Übernahme · `Startabgleich YYYY-MM-DD: Basis <SHA>. Instanz <ID>. <Belege je Vorleistung und offene Prüfungen>`. Der Betreiber merkt die Rückmeldung geschützt vor, prüft unmittelbar vor Versand auf frühere Wirkung und bestätigt den tatsächlichen Kommentar im Original. Bei ungewissem Versand zuerst nachlesen.
3. **Ist genau diese Übernahme bestätigt?** Beide Sichtungen und Abrufe vorlegen. Nur `in_arbeit` trägt die Fortsetzung durch diese Instanz am Startstand. Nach einem Einwand trennt `### Übernahme` den Startabgleich vom Befund. Offene Abnahmeauflagen bleiben bis zur tatsächlichen Prüfung bestehen. Ein Veto zum Start sperrt bereits die Übernahme. Bei jeder Änderung den betroffenen Stand neu beurteilen. Abweichung, fehlender Beleg oder unklare Zuständigkeit sperren. Kein wiederholter Versand.
4. **Wann ist die Arbeit abgeschlossen?** Der manuelle Weg bestätigt ausschließlich die Zuordnung zum Start. Abschlussbeleg, echte CI, Prüfung des PR und Rückmeldung am Original bleiben beim jeweiligen Verantwortlichen. Prüfe die externen Nachweise samt Merge und bestätigter Schließung je Issue gesondert. Ein Kommentar belegt keinen Abschluss.

### Wie prüft der Betreiber die Sichtung?

Wie beim Bestandsvergleich, mit zusätzlichem `kommentare` im vollständigen Abruf. Pro Position und jeder transitiven Vorleistung ein Array aller Originalkommentare in zeitlicher Folge, auch wenn leer. Je Kommentar `id`, `html_url`, `user.login`, `updated_at` und `body`. Originaldaten und die beiden Abrufe bleiben geschützt außerhalb des Repositories.

```sh
python -IB .agentenkatalog/setups/entwicklung/tools/bestandsabgleich.py .scratch/umtausch abruf.json --repo team/projekt --plan <Planhash> --ticket 01 --stand <Git-SHA> --instanz bau-1 --betreiber <Login> --sichtung sicht.json
# Nach dem Statuskommentar mit neuem Abruf und neuer Sichtung zusätzlich
--vorher-abruf abruf.json --vorher-sichtung sicht.json
```

Die externe Sichtung enthält `repository`, `vorhaben`, `plan`, `position`, `nummer`, `github_id`, `inhalt_sha256`, `stand`, `instanz`, `betreiber`, `gesichtet_am` in UTC mit Sekunden und Z sowie den tatsächlichen `befund`. Nur `bestätigt` trägt. Dazu `vorleistungen` je Position mit `lokal` und Sichtung `originale`, sonst leeres Objekt. Mit `tickets.digest` jeweils den vollständigen Abruf als `abruf`, das Kommentarfeld als `kommentare`, den gelesenen Tickettext als `lokal` und die Liste aus Planinhalt, Originalzuordnung und Vorleistungen als `kontext` binden. Keine nachgebaute Zustimmung.

Wortlaut der bestätigten Rückmeldung des Betreibers mit geprüfter nicht persönlicher Instanzkennung und Startcommit

```text
Lokale Umsetzung übernommen. Die fachliche Prüfung und die Abnahme stehen noch aus.

Status: claimed
Instanz: bau-1
Basis: <Git-SHA>
```

## Was wird übergeben?

1. Prüfe Tracker, `AGENTS.md`, `CLAUDE.md`, `.github/`, lokale Rollen und fachliche Vorlagen am Projektstand. Prüfe beim Betreiber Regeln, die im Checkout fehlen. Hat das Projekt einen eigenen Orchestrator oder schreibt Direktarbeit vor, gilt dessen Weg. Ein GitHub-Export ist dann allenfalls eine beauftragte Zuarbeit.
2. Jedes Umsetzungsticket hat einen Titel, `Status`, `Blocked by` mit lokalen Nummern wie `01` oder `None`, `Anforderungen: A1, A2` oder gleichwertige IDs im bestätigten Plan, `What to build` als Feld oder Abschnitt und einzelne prüfbare Checkboxen (`- [ ]` oder `* [ ]`). Fortsetzungen von Feld und Kriterium direkt darunter einrücken. Zielabschnitt und Kriterienliste trennen. Fachliche Details und Einschränkungen müssen im Ziel, in den Kriterien oder im freigegebenen `zusatz` stehen. Prüfe die Übereinstimmung mit der Spec selbst. Interne Antworten ab `## Comments` und `## Answer` bleiben in der Akte. Der Export endet auch bei abweichender Schreibung und Zusätzen auf diesen Überschriften. Ein echter `### Abschlussbeleg` steht unter `## Comments`. Keine doppelten oder unbekannten Votumsfelder. Alle Kurz- und Langformen des Zielstands müssen zusammenpassen.
3. Gib dem Betreiber nur den geprüften Entwurf mit Ziel, Kriterien, Anforderungen, Projektvorlage und bestätigten Issue-Verweisen. Prüfe Datenschutz, Erwähnungen, Pfade, Links, automatische Schließverweise und zwingende Vorlagenfelder. Ein Verweis auf `#81` bildet eine Textreferenz. Native GitHub-Abhängigkeiten, Projektfelder und Zuweisungen separat prüfen. Ein lokaler Status ist kein GitHub-Label.

## Welche Kontexte gehören zum Issue?

Bei einer Übertragung auf mehrere Bereiche liste im Kopf des bestätigten Umsetzungstickets die vereinbarten stabilen IDs, etwa `Kontexte: Web, App`. Dazu pro Kontext Geltungsgrund, Ausnahme, betroffene Anforderungen und Gegenprobe am jeweiligen Original prüfen. Halte ausgeschlossene Bereiche mit Grund in der Spec. Kläre widersprüchliche Bestände mit den Eigentümern. Ein Sammelissue enthält alle gewählten Kontexte. Die Zahl der internen Arbeitsschritte bestimmt nicht die Zahl der externen Issues.

**Ist es eine Frage oder ein Bauauftrag?** Trenne `Type: grilling` strikt von `What to build` und Kriterienlisten. Alle Kontext-IDs stehen in einer einzigen Kopfzeile vor dem nächsten Feld oder einer Leerzeile. Eine Mischform, ein Listenrest in der Folgezeile oder ein Abschnitt `## Kontexte` sperrt Start und Export. Erst die Quelle berichtigen und erneut prüfen.

Für den Export liefert der Betreiber im geschützten Abruf je ID ausschließlich freigegebene Prüftexte und zugehörige Anforderungs-IDs des Tickets, etwa für Ticket `01` mit `Anforderungen: P1, ALT` dieses Feld.

```json
{"kontexte": {"01": {
  "Web": {"ids": ["P1"], "pruefung": "Aktionspreis mit und ohne Rabatt vergleichen"},
  "App": {"ids": ["P1", "ALT"], "pruefung": "Alten Tarif offline erhalten und nach dem Laden erneut prüfen"}
}}}
```

Der Abgleich prüft die exakte Menge und bindet die Prüftexte an den Issue-Inhalt. Ob die Liste vollständig aus dem Kundenauftrag abgeleitet ist, prüft der Lotse mit den Betroffenen. Einzelaufträge ohne Kontextliste behalten ihr Format. Kein automatischer Export von Akten, Notizen oder offenen Fragen. `Type: grilling` führt zur Nutzerklärung. Erhält ein Betreiber ausdrücklich den Auftrag für ein externes Diskussionsissue, muss dessen Text offene Punkte kennzeichnen. Halte die externe Referenz im Record fest. Eine spätere Umsetzungszuordnung braucht den Abgleich am Original.

## Wie läuft ein Abgleich?

Ab Projektwurzel mit Python ab 3.11 in einer vertrauenswürdigen Umgebung. `$abruf` bezeichnet eine vom Betreiber geschützte lokale JSON-Datei. Übergib die erwartete Repository-Identität separat.

```powershell
$tools = '.agentenkatalog/setups/entwicklung/tools'
python -I -B -X utf8 "$tools/github_abgleich.py" .scratch/preise $abruf --repo team/laden
$stand = git rev-parse HEAD
python -I -B -X utf8 "$tools/workflowcheck.py" . $stand --event issues --action opened
python -I -B -X utf8 "$tools/workflowcheck.py" . $stand --event pull_request --action opened --branch dev --path src/preis.ts
```

Ein leerer Beispielbestand ist nur für ein tatsächlich leeres Labor gültig.

```json
{
  "repository": "team/laden",
  "vollstaendig": true,
  "issues": [],
  "vormerkungen": {},
  "bindungen": {},
  "zusatz": {"01": "## Projektangaben\nRundungsregel gemäß Fachentscheid"},
  "pflichtlabels": {"01": ["preise"]},
  "abnahmen": {}
}
```

- Für GitHub.com alle Seiten des offenen und geschlossenen Bestands unmittelbar vor dem Abgleich vollständig einlesen lassen. `vollstaendig` ist die Aussage des Lieferanten. Aus einem Teilabruf lässt sich Abwesenheit nicht ableiten. Keine Zugangsdaten, privaten Abrufe oder Rohkommentare einchecken. Abruf und Quittungen unter Kontrolle der Projektführung halten. Den kommentierten Minimalstand am Ticket im Änderungsrecord referenzieren.
- `issues` enthält REST-Objekte mit `repository_url`, `id`, `number`, `title`, `body`, `state`, `state_reason`, `updated_at`, `comments`, `labels` und `assignees`. Pull Requests nur mit richtigem `pull_request.url`. Titel, URL oder lokale Nummer allein genügen nie. Vorhandenes Issue ohne Marker zunächst manuell im Original zuordnen. Der Betreiber muss die gewünschte Fassung samt Marker bestätigen. Bei verschobenem Issue alte und neue Identität dokumentieren.
- Optionale `zusatz` und `pflichtlabels` nur laut Projektvertrag je lokaler Nummer. Neues Label erst mit der Projektführung klären. Der Entwurf setzt Labels nur bei Anlage. Ein fehlendes Pflichtlabel blockiert. Neue Kommentare und fremde Änderungen immer im Original lesen. Der Zähler enthält keinen Kommentartext.
- Ausgabe je Ticket auswerten. Exit 2 bedeutet ungültiger Eingang, 1 mindestens ein Klärfall, 0 ein auswertbarer Plan. Nur `abgeschlossen: true` bestätigt alle abgebildeten Abschlüsse im vorgelegten Stand. Offene Entscheidungen und `wontfix` einzeln beim Entscheider klären. Die Daten sind weder signiert noch ein Beweis für Vollständigkeit.

### Wie verhindert der Betreiber doppelte Schreibversuche?

1. **Vor jedem Versand** den aktuellen Stand prüfen. Nur wer die ausgegebene `vormerkung` erstmals unter `vormerkungen.01` im geschützten Stand für Repository und Vorhaben sichert, darf genau diesen `payload` einmal senden. Prüfen und Eintragen müssen atomar sein. `entwurf` ist der SHA-256 des Vorschlags.
2. **Anlegen (POST)** setzt eine fehlende Bindung voraus. Zur Vormerkung nach Möglichkeit die zurückgegebenen `id` und `number` ergänzen. Bei verlorener Antwort bleibt `entwurf` allein. Selbst eine vollständige Liste kann nach dem POST noch leer sein.
3. **Ändern oder Schließen (PATCH)** behält die bisherige Bindung. Die Vormerkung enthält zusätzlich `aktion`, `id`, `number` und `basis`. Letztere bindet die Quittung, das lokale Ticket, Pflichtlabels und beim Schließen die Abnahme. Unveränderter Altstand, abweichender Auftrag oder widersprüchliches Original sperren einen zweiten Versand.
4. **Bei jedem Abruf** alle Vormerkungen mitliefern. Erst nach Deckung und Sichtung des Originals die bisherige Quittung archivieren, die neue unter `bindungen.01` sichern und die Vormerkung im selben Vorgang entfernen. Nur nach belegter Nichtausführung darf der Betreiber sie für einen neuen Versuch aufheben. Das Werkzeug speichert nichts. Bei verlorenem Stand zuerst den Versuch rekonstruieren.

| Aktion | Rückweg |
| --- | --- |
| `anlegen`, `aktualisieren` | Betreiber prüft die Fassung, merkt vor und liefert nach der Aktion einen frischen Abruf. Bei Konkurrenz neu lesen. |
| `zuordnen`, `rueckmeldung_pruefen` | Identität und Inhalt samt Antworten prüfen. Nur bei Übereinstimmung die `quittung` unverändert sichern. Anschließend neu abgleichen. |
| `uebergabe_pruefen` | Mandat, Originale, freie Vorleistungen und Empfänger prüfen. Erstübernahme als `claimed` rückmelden. Vor dem Bau die bestätigte Rückmeldung abwarten. |
| `in_arbeit` | Nur mit gültigem Auftrag und belegter Zuständigkeit fortsetzen. Besitzerwechsel beim Lotsen klären. |
| `warten` | Kein Start. Unbestätigte Bindungen sperren auch indirekte Nachfolger. Unabhängige Tickets separat beurteilen. |
| `konflikt`, `pruefen`, `klaeren` | Grund, Empfänger und benötigten Nachweis nennen. Keine Überschreibung. Geänderte Zusage mit Nutzer und Architektur über Grillen, Spec und Plan klären. Bei Widerruf auch gestartete Nachfolger prüfen. |
| `schliessen` | Lokaler Vorschlag. Vor dem Versand Abnahme und gegebenenfalls Integration wie unten prüfen, dann vormerken. |
| `abschluss_pruefen` | Nach Abruf mit `closed/completed` Originale einschließlich Abnahme prüfen und die Abschlussquittung wie oben sichern. |
| `abgeschlossen` | Historischer Abschluss samt Abnahme, Commit, Ticket und Originalen stimmt. Nachfolger prüfen. Weitere Änderungen brauchen ein eigenes Review. |

## Was gehört zur Abnahme?

`abnahmen.01` enthält `basis` und `ziel` als vollständige Git-SHA-1, `pfade` als alle Git-Pfade im Diff ohne Umbenennungserkennung einschließlich Pflege und Ticketänderungen, `anforderungen` als vollständige ID-Liste, `gesichtet_von` als Prüfer, `originale` als Git-Pfade der Originale und `ci` als Liste etwa `[{"name":"Kernprüfung","stand":"<Ziel-SHA>","status":"bestanden","beleg":"Lauf und Fundstelle"}]`. Erfasse jede Pflichtprüfung und verifiziere deren Belege selbst. Lokale Proben ausdrücklich kennzeichnen. Externe Pflichtläufe bleiben bis zum echten Ergebnis offen. Jobnamen müssen auch ohne äußere Leerzeichen eindeutig sein. Vorlagenwerte wie `<Name>` und `<Lauf>` sind kein Beleg.

Bei `architektur/wirkung.json` an Basis oder Ziel den vollständigen JSON-Bericht von `wirkung.cjs` unter `wirkung` einsetzen. Abgleich über beide Git-Bäume, auch für gelöschte oder verschobene Dateien. Jede ID unter `files`, `symbols` und `requires` braucht ihren Eintrag in `requirements` auf derselben Seite. Erkannte Eigentümer erfordern ein bestätigtes Architekturvotum am Ziel. Die vollständige Kette im Original prüfen. Leere Listen lassen die Zuordnung auch dann offen, wenn der Bericht keine Lücke nennt. Zustandsbelege ohne Register an Basis oder Ziel zurückgeben. Bei Lücken oder manuell ergänzten IDs die gesichteten Gegenbelege unter `lueckenbeleg` benennen. Ohne Index alle Zuordnungen manuell belegen. Immer gezielt nach nicht modellierten Aufrufern suchen. Ein Freitext oder eine formal vollständige Liste bestätigt keine fachliche Abdeckung.

Erst den Lieferstand samt Eigentümerpflege committen, danach nur die Abschlussquittungen, Originale und Records nach [Ticketführung](../skills/ticketfuehrung/SKILL.md). Der Belegcommit muss lesbare, gefüllte Originale und bei gemeinsamer Quittung dasselbe Ziel je Ticket enthalten. Den ersten Abschluss und den Wiederabruf in einem sauberen Prüfbaum genau dieses Commits abgleichen. Lokalen PR-Entwurf und Befehlsnotizen getrennt halten. Für historische Abschlüsse erneut den ursprünglichen Diff und den Weg bis zum Belegcommit prüfen. Danach bleiben Ticket und eigene Originale gebunden, auch bei zwischenzeitlichen Eingriffen.

**Bei vereinbartem PR-Weg** vor der Schließung durch den Betreiber, mit Liefermandat durch die liefernde Rolle, Zielbranch, tatsächlichen PR-Kopf, Merge und Pflichtläufe am jeweiligen Stand belegen lassen. Vergleiche den Mergebaum mit dem Belegcommit, bei der ausdrücklich belegten Ausnahme aus [ADR 0037](../../../docs/adr/0037-lieferkoordination.md) mit dem geprüften Integrationsbaum. Halte Basis, Kopf, Belegcommit, gegebenenfalls geprüften Baum und Merge fest. Bei anderem Inhalt Ziel und Abnahme erneuern. Der lokale Vorschlag prüft weder den entfernten Kopf noch den tatsächlichen Merge. Eine fehlende oder alte Quittung verlangt erneute Sichtung. Quittungen nie von Hand passend machen.

## Welche Zustände betrifft der PR?

Liegt `architektur/zustaende.json` an Basis **oder** Ziel vor, ergänze `abnahmen.01.zustandswirkung` um das vollständige JSON des Architekturpartners. Verwende für `$B` und `$I` dieselben vollständigen Commit-IDs wie für `basis` und `ziel` der gesamten Lieferung. Starte aus der Projektwurzel ohne zusätzliche Such-IDs. Nutze beide Setups aus demselben geprüften Katalog und Git über einen absoluten PATH-Eintrag außerhalb des Projekts.

```powershell
python -I -B -X utf8 .agentenkatalog/setups/architektur/tools/zustandswirkung.py $B $I
```

Der Abgleich berechnet den Bericht neu, auch bei historischen Quittungen. Fehlt das Partnerwerkzeug, die Katalogauswahl prüfen. Gleiche die geänderten Pfade (`changed`), Anforderungen (`ids`), Zustände (`states`), Artefakte (`files`), zuständigen Prüfer (`owners`) und die Beziehungen je Stand (`effects`) mit den Originalen ab. Ticket und `anforderungen` müssen alle IDs aus beiden Berichten abdecken. Hole den Befund der Schlussprüfung je betroffenem Eigentümer ein. Bei ermittelten Eigentümern verlangt die Lieferprüfung ein positives Architekturvotum am Ziel. Ob alle nötigen Stellen zugestimmt haben und die Änderung die Kriterien erfüllt, belegen die Originalvoten und die fachlichen Proben.

Der Codebericht allein kennt das Register nicht. Sein Hinweis `architektur/zustaende.json ohne Zuordnung` bleibt im Original. Nur für diese geänderte Metadatei genügt der neu berechnete und geprüfte Zustandsbericht als Zuordnungsbeleg.

Für jede Meldung in `gaps` des Zustandsberichts ist zunächst die Ursache zu klären. Nur Meldungen in `reviewable` erlauben eine einzelne Sichtung am Original. Dazu zählen die Erstaufnahme an B, eine Symbolprüfung mit `wirkung.cjs`, eine ungebundene Vorhabenakte und ein autorisierter Entfall. Übernimm jede Meldung exakt als Schlüssel in `abnahmen.01.zustandsbelege`. Beispiel für **eine** Meldung mit gekürzten Platzhaltern für die beiden vollständigen IDs.

```json
{
  "B architektur/zustaende.json Erstaufnahme prüfen": {
    "stand": "<Basis-SHA>..<Ziel-SHA>",
    "pruefer": "Architektur Shop",
    "mandat": "Zuständigkeit für den Preisvertrag zwischen Kasse und Web",
    "original": ".scratch/preise/voten/architektur.md",
    "begruendung": "Abschnitt 3 belegt über die Aufrufer an B dieselben Empfänger wie im neuen Register."
  }
}
```

`pruefer` und `original` müssen mit Aussteller und Quelle des bestätigten Architekturvotums am Ziel übereinstimmen. Prüfe Mandat, Begründung und Zustimmung im Original. Halte die Meldung im Bericht. Ein pauschaler `lueckenbeleg` gilt hier nicht. Bei fehlender Produktzuordnung, unbekannter ID, fehlender Pflichtdatei am Ziel oder anderer harter Lücke korrigieren und am neuen Stand erneut prüfen.

Welche Meldungen nennt der Zustandsbericht zusätzlich unter `repairs`? Für genau diese Meldungen einschließlich ihrer Entfallbindungen gilt das [besondere Belegformat](../../../shared/knowledge/altbindungen.md) mit allen Eigentümern. Binde je Eigentümer dessen Original am Quittungsstand und prüfe den Inhalt auch bei einer historischen Abnahme erneut. Ein allgemeines Architekturvotum allein reicht dafür nicht.

## Fehlt ein Verbraucher im Index?

Suche bei gemeinsamem Zustand nach Feld, Aufruf oder Dateinamen aus dem Vertrag. Prüfe mindestens den betroffenen Quellbaum und alle plausiblen Nachbarbereiche. Verwende den vollständigen Wirkungsbericht zu denselben Commits.

```powershell
python -I -B -X utf8 "$tools/lieferstand.py" $bericht --wort availableTokens --unter apps --unter packages
```

Der Aufruf durchsucht Textblobs in beiden Git-Bäumen nach festen Begriffen. Er meldet nur Pfade. Exit 1 weist auf Treffer ohne betroffene Datei mit IDs hin. Exit 2 verlangt Ersatz für fehlende Treffer oder unbrauchbare Eingaben. Auch bei Exit 0 die tatsächlichen Leser und Schreiber prüfen. Namenswechsel, generierte Dateien, andere Repositories und dynamische Bindungen benötigen eigene Belege.

Übernimm bei dieser Prüfung die Suchparameter unter `abnahmen.01.suche` als `{"woerter":["availableTokens"],"unter":["apps","packages"]}`. Der Abgleich wiederholt die Suche. Kläre jeden offenen Treffer beim Eigentümer. Pflege fehlende echte Beziehungen und prüfe den neuen Stand. Für belegte Ausnahmen unter `suche.belege.B` und `suche.belege.I` je relativem Git-Pfad den gesichteten Gegenbeleg festhalten. Ein breiter Worttreffer allein macht eine Datei noch nicht betroffen.

## Was würde laufen?

`workflowcheck.py` liest versionierte Blobs. Mit verfügbarem PyYAML 6 werden Auslöser, Filter, Jobabhängigkeiten und Risiken statisch geprüft. Ohne Parser bleibt das Inventar. Bei PR den Zielbranch und jeden geänderten Pfad einzeln angeben. Für `pull_request` den Merge-Stand, bei `pull_request_target` den Standardbranch des Basisprojekts prüfen. Bei mehr als 3.000 Pfaden bleibt der Treffer offen. Diff-Timeout und Pushes mit mehr als 1.000 Commits gesondert beurteilen. `match` betrifft nur das Ereignis. `open`, `risks`, Bedingungen, wiederverwendete Workflows und externe Regeln getrennt beurteilen. Bei `workflow_dispatch` Standardbranch, gewählten Ref, Eingaben, Rechte und mögliche Veröffentlichung prüfen. Nur der Betreiber entscheidet über einen Start. Verlange danach Workflow, Lauf-ID, Versuch, Ziel-SHA, Pflichtjobs und Ergebnis. Ein Tag oder ein allgemeines Grün ersetzt keinen Laufbeleg.
