# Akten im Zielprojekt

Jede Entscheidung steht an genau einem Ort. Berührt sie zwei Orte, steht sie beim Eigentümer, und der andere Ort verweist darauf. Grundlage ist `docs/adr/0007-ein-ort-je-entscheidung.md` im Katalog.

| Akte | Pfad | Format | Wer schreibt |
| --- | --- | --- | --- |
| Tracker-Regel | `docs/agents/issue-tracker.md` | Original `issue-tracker-local.md` | Projekt |
| Fachlicher Projektstart | bestehende Karte und Eigentümerakten, sonst `architektur/README.md` als Einstieg | [Baum und Wiederaufnahme](projektstart.md) | Solution und Eigentümer mit Auftragslotse |
| Spec | `.scratch/<feature>/spec.md` | Original `to-spec` | Auftragslotse |
| Karte eines großen Vorhabens | `.scratch/<effort>/map.md` | Original `wayfinder` | Auftragslotse |
| Aufteilung | `.scratch/<feature>/plan.json` | [Ticketplan](ticketplan.md) | Lotse mit Nachweisen der Entscheider |
| Ticket | `.scratch/<feature>/issues/<NN>-<slug>.md` | Original `to-tickets` | Auftragslotse legt an, Implementierer führt |
| GitHub-Abgleich | geschützte lokale Ablage außerhalb des Git-Baums | [Abruf, Bindungen und Nachweise](github.md) | Projektführung, nur bei Bedarf |
| Antwort auf eine Ticketfrage | im Ticket unter `## Comments` oder `## Answer` | Original `issue-tracker-local.md` | wer das Ticket führt |
| Änderungsrecord | `.scratch/<feature>/aenderung.md` | siehe unten | Vor dem Bau bei beauftragter Planung der Lotse, ab Übergabe der Implementierer |
| Teilrecord eines parallelen Zweigs | `.scratch/<feature>/aenderung/<NN>.md` | wie Änderungsrecord, nur das eigene Ticket | paralleler Implementierer |
| Vorbereiteter Pull Request | `.scratch/<feature>/pr.md` | erste Zeile Titel, danach Text nach Original `pr`. Entwurf und Befehlsnotiz im Record bleiben außerhalb des geprüften Belegcommits. | wer `skills/pr-vorbereitung` ausführt |
| Begriff | `GLOSSARY.md` im zuständigen Kontext, bei mehreren Kontexten Einstieg über `GLOSSARY-MAP.md` | Original `domain-modeling/GLOSSARY-FORMAT.md` | wer `domain-modeling` ausführt |
| Entscheidung zu Produkt oder Code | `docs/adr/` | Original `domain-modeling/ADR-FORMAT.md` | wer `domain-modeling` ausführt |
| Architekturentscheidung mit Mandat | Architekturarchiv, Pfad im Architekturblock der Regeldatei | Vorgabe des Architektur-Setups | zuständiger Architekt |

`docs/agents/domain.md` im Projekt hat Vorrang, wenn sie Glossar und ADR an anderer Stelle führt.

## Änderungsrecord

Der Record enthält Verweise und Belege. Entscheidungen stehen nicht darin.

```markdown
# Änderungsrecord: <Vorhaben>

| Ticket | Basis | Ziel | Commits | Standards | Spec | Architektur | Offene Nachweise |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [03](issues/03-export.md) | `a1b2c3d` | `d4e5f6a` | 2 | bestanden, code-review am Ziel | bestanden, code-review am Ziel | bestätigt, Bereichsarchitekt Export am Ziel | keine |

## Lieferberichte

### 03, 10.12.2026

<Bericht nach der Vorlage des Originals `pr`: Summary, Evidence mit Vorher und Nachher, Merge Danger>
```

Jedes Urteil nennt Aussteller und Stand. Ein fehlendes Urteil steht als „fehlt“ mit Grund in der Zeile. Bei einer Gesamtlieferung oder einem PR verlinke in der Architekturspalte alle Einzelvoten je Pfad bis zur Solution. Jedes nennt Ticket, Kriterien, ADR, B, I, Prüfgrundlage, Grenze und Restfragen. Eine gemeinsame Instanz kann mehrere Pfade ausdrücklich abdecken.

Jedes Urteil verweist auf seine Originalrückgabe, auch bei einem Halt: auf die dauerhafte Akte mit relativem Pfad und Stand, auf die Quittung eines modellfreien Exports oder auf die gekennzeichnete Abschrift im Ticket unter `## Comments`, ohne Ticket im Record unter dem Verweis. Dieser Text ist ein Beleg mit Herkunft und keine zweite Akte der Entscheidung. Die Zeile führt den Abgleichsstatus getrennt vom Urteil und Hashes nur, soweit es sie gibt. „Unverändert“ gilt erst nach dem Abgleich aus Schritt 7. Ist die Quelle erreichbar und ein Werkzeug verfügbar, wird abgeglichen. „Ungeprüft“ steht nur, wenn das nicht möglich ist, mit Grund und Empfänger. Jeder Bericht führt schon im ersten Satz denselben Ablagestatus wie die Zeile. Ist die Quelle heute nicht erreichbar, steht diese Fundlücke mit Empfänger in der Zeile. „Fehlt“ steht nur, wenn kein Votum vorlag oder Schritt 6 es als fehlend wertet. Einzelheiten in [Schritt 7 der Architekturanfrage](../skills/architekturanfrage/SKILL.md).

## Wirkungsnachweise

1. **Welche Pflichten trägt das Ticket?** Verlinke in R2 des [Plans](ticketplan.md) die erwarteten Wege von der Kriterien-ID über Aufrufe oder geteilte Zustände bis zu indirekten Verbrauchern. Nenne betroffene Artefakte, Eigentümer, Eltern und offene Fragen. R4 verweist auf Probe und Gegenfall. Beim Direktauftrag stehen die Verweise im Ticket.
2. **Welche Folgen zeigt der Diff?** Gleiche im Record Plan und Befund des Architekturpartners je Stand ab. Liegt `architektur/zustaende.json` an Basis oder Ziel vor, verlange neben der Codeanalyse den vollständigen Zustandsbericht für `B..I`. Alle IDs beider Berichte gehören zum Prüfauftrag im Ticket. Trenne geänderte Zusagen von weiter geltenden Pflichten und bloßen Prüftreffern. Suche unabhängig nach fehlenden Verbrauchern. Ohne Index belege die Wege am Original.
3. **Was bleibt offen?** Prüfe jede entfernte Bindung und Zustandsrolle einzeln. Für jede Meldung aus `reviewable` des Zustandsberichts verweise auf Originalvotum, Aussteller, Mandat, Stand und Begründung. Andere Lücken dieses Berichts verlangen eine Korrektur. Nenne Widersprüche und fehlende Prüfungen samt Empfänger auch im lokalen PR-Entwurf. Bei GitHub-Bezug gilt zusätzlich das [Abnahmeformat](github.md#welche-zustände-betrifft-der-pr).

## Eine Anforderung ändert sich

Eine Anforderung ändert der Nutzer, ein Architekturvotum sein Aussteller. Die Spec wird fortgeschrieben und nicht ersetzt. Die geänderte Stelle nennt Datum, Aussteller und Anlass. Ändert das den Stand, für den ein Votum gilt, geht die geänderte Spec an dessen Aussteller. Jedes betroffene Ticket erhält die neuen Kriterien und einen Kommentar mit Verweis auf die Stelle. Ein Ticket in Arbeit bleibt bis dahin `claimed` und ruht. Der Änderungsrecord nennt die Voten mit ihrem neuen Stand. Verlinke in beide Richtungen über IDs von der Anforderung über ADR, Richtlinie und Ticket zu Bindung, Probe, Record und Schlussurteil. Alte Zuordnungen mit Nachfolger am alten Stand erhalten.

## Parallele Zweige


1. Weist der Auftrag gleichzeitig laufende Zweige ausdrücklich parallel zu? Nein: Es gilt unverändert das Layout oben, die Liste endet hier.
2. Hat der Auftragslotse vor der Verteilung genau ein Zusammenführungsticket unter `issues/` angelegt, nummeriert, unabhängig startbar, mit eigenem Implementierer als Integrator? Quelltickets und Basis `B` stehen darin als Verweise, nie als Blocker; Fachabhängigkeiten bleiben unverändert. Nein: nicht verteilen.
3. Schreibt jeder parallele Implementierer nur sein Ticket und seinen Teilrecord? `aenderung.md` schreibt allein der Integrator; er führt zusammen und verantwortet Gesamtlieferung und Rückmeldung. Produktwissen schreibt nur der fachliche Eigentümer.
4. Ist vor `I` alles integriert, von den betroffenen Eigentümern gepflegt oder angenommen und committet? Grenzkonflikte gehen an den gemeinsamen Elternbereich, Produktentscheide an den Nutzer.
5. Ist der endgültige Stand `I` eingefroren, samt Produkt- und Anforderungsarchiv? Erst dann urteilen drei unabhängige Achsen einschließlich der vollständigen Architekturkette am Diff `B..I`, jedes im ausdrücklichen Mandat, mit Original und Rückweg.
6. Ändert sich nach `I` mehr als Abschlussbelege im eigenen `.scratch/<feature>/`? Ja: neues Ziel und drei neue Voten am neuen Diff; die alten bleiben unverändert referenziert, nie umgewidmet.
7. Nennt jeder Abschlussbeleg, auch je Quellticket, Zuständigkeit, Scope und Stimmen am jeweiligen Ziel, und bei integrierter Lieferung der Prüfer ausdrücklich jedes vom Urteil getragene Ticket? Nein: kein Abschluss, das Ticket bleibt `claimed`.

## Fortsetzen

Wer eine Arbeit fortsetzt, liest Spec oder Karte, die Statuszeilen der Tickets und den Änderungsrecord. Eine eigene Fortsetzungsakte gibt es nicht. Das Original `handoff` dient der Übergabe eines laufenden Gesprächs.

**Was ist noch offen?** Bei beauftragter Ablage verweise in Karte oder Record auf Frage-ID, Kontext, Empfehlung, Antwortbeleg oder offenen Empfänger und letzten Stand. Notiere Zieltracker, Anzahl, nächste Aktion, Versandstatus und gegebenenfalls Repository und Issue-Nummer. Keine privaten Rohantworten oder Abrufe übernehmen. Bei bestehendem `Type: grilling` gehören Antworten in die Ticketakte. Vor der Fortsetzung mit dem letzten Nutzerwortlaut abgleichen. Eine abweichende oder später eingetroffene Antwort nur auf die passende Frage anwenden.
