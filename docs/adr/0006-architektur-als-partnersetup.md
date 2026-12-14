# 0006 Architektur als Partner-Setup an zwei festen Punkten

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag.

## Herkunft

- Katalog: `setups/architektur/setup.toml` mit `architekturauftrag` (Zweige `prüfen`, `planen`, `klären`, `beraten`, `aufbauen`) und `aenderungsreview` (Ausgänge `abweichung`, `unbelegt`, `bestätigt`). Der Auswahlblock in `setups/architektur/knowledge/projekteinstieg.md` beschreibt die Pflichten des Implementierers.
- Pin: `skills/engineering/code-review/SKILL.md` prüft die Achsen Standards und Spec in parallelen Unteragenten.
- Katalogcheck: `reference()` lehnt Bausteine eines fremden Setups ab.

## Entscheidung

Ein Manifest kann unter `[[partners]]` ein anderes Setup des Katalogs nennen, mit `setup`, `when`, `input` und `output`. Die Rolle beauftragt die Einstiegsrolle des Partners in eigener Instanz. Sie lädt dessen Skills nicht selbst. Der Katalogcheck prüft, dass das Partner-Manifest existiert und ein anderes Setup ist. Eine Änderung am Partner zählt bei `--affected` auch für das abhängige Setup.

`entwicklung` nennt `setups/architektur/setup.toml` als Partner. Der Skill `architekturanfrage` legt Übergabe und Umgang mit dem Votum fest.

| Zeitpunkt | Wer fragt | Übergabe | Zweig des Partners |
| --- | --- | --- | --- |
| Nach der Spec, vor den Tickets | Auftragslotse | Spec, Basis-Commit, Kundenanforderungen, offene Fragen | `planen` oder `klären` |
| Vor der Umsetzung bei Architekturbezug | Implementierer | Ticket, Spec, Basis-Commit, blockierende Frage | `klären` |
| Nach der Umsetzung | Implementierer | Auftrag, Bereich, Basis und Ziel, Kriterien, tatsächlicher Diff samt neuen Dateien, Prüfbelege | `prüfen` |

Die erste Zeile ist durch den Nachtrag unten abgelöst.

Standards, Spec und Architektur sind drei Urteile. Jedes nennt Aussteller und Stand. Keines ersetzt ein anderes. Ein Verlust an einer bestehenden Zusage geht an den Produktberechtigten, wie es der Architekturblock verlangt.

Ist das Partner-Setup im Projekt nicht gewählt oder keine getrennte Instanz verfügbar, benennt die Rolle das Votum als fehlenden Nachweis.

## Alternativen

- **Architektur-Skills im Setup `entwicklung` verlinken.** Verworfen. Der Check verbietet es, und die Rolle würde ihr eigenes Ergebnis beurteilen.
- **Architektur-Skills nach `shared/` verschieben.** Verworfen. Sie gehören zu Rollen mit eigenem Mandat und 25 Szenarien. Eine Verschiebung würde bestehende Nutzerversprechen des Architektur-Setups berühren.
- **`improve-codebase-architecture` und `codebase-design` als Architekturberatung.** Unzureichend. Beide liefern Vokabular und Vorschläge, aber kein Votum mit Mandat am Diff. Sie bleiben im Zweig `beraten` verfügbar.
- **Die Architekturrollen als `[[delegates]]`.** Verworfen. Ein Delegat muss im eigenen oder geteilten Scope liegen und bräuchte hier eigene Szenarien.

## Folgen

- Das Manifestformat hat ein neues optionales Feld. `shared/knowledge/katalogformat.md` beschreibt es.
- Das Architektur-Setup bleibt unverändert.
- Für automatische Produktabnahmen besteht weiterhin keine Freigabe. Dieses Setup ändert daran nichts.

## Nachtrag vom 10.12.2026: Frühberatung vor der Spec

Korrektur im Nutzerauftrag. Anlass ist K8 im archivierten Entwurf `docs/pocock-belege/entwurf.md`: Das Votum liegt vor dem Schreiben der Spec vor. Der Nachtrag ersetzt die Zeile „Nach der Spec, vor den Tickets“.

| Zeitpunkt | Wer fragt | Übergabe | Zweig des Partners |
| --- | --- | --- | --- |
| Vor dem Schreiben der Spec, bei einem kleinen Direktauftrag mit Architekturbezug vor dem Bau | Auftragslotse | Kundenauftrag, Erkenntnisstand, offener Entwurf oder Skizze, Basis-Commit, Kundenanforderungen, Kriterien, offene Fragen | `planen` oder `klären` |

- Das Votum stellt die Architekturinstanz aus, an die der betroffene Bereich delegiert ist. Es nennt Mandat, Stand und Kriterien. Eine Grenzfrage geht an den Elternbereich.
- Fehlt das Votum oder sein Mandat, wäre es ein Eigenvotum oder steht eine entscheidende Klärung aus, gibt es keine endgültige Spec und keine Freigabe zur Umsetzung. Das Votum ist ein fachliches Urteil und keine Produktentscheidung. Eine Produktentscheidung ersetzt es nicht.
- Ein geprüftes Votum gilt für seinen Stand und wird bei unverändertem Stand wiederverwendet. Ein geänderter Stand geht erneut an den ursprünglichen Aussteller.
- Das Schlussreview am tatsächlichen Diff samt neuen Dateien bleibt. Das Frühvotum ersetzt es nicht.

Ein Laufbeleg zu diesem Nachtrag steht aus.

## Nachtrag vom 10.12.2026: Schlussreview beim Bauenden, Votum nur für seinen Gegenstand

Korrektur im Nutzerauftrag nach einer isolierten Verhaltenserprobung des Setups und einem Produktlauf. Der Nachtrag oben bleibt unverändert gültig. Vier Befunde waren der Anlass:

1. Der Lotse schrieb in die Übergabe, er hole das Review selbst ein. Der Implementierer lieferte einen belegten Diff mit 19 von 19 bestandenen Prüfungen ohne eigene Architekturanfrage, obwohl ein Konsultationswerkzeug verfügbar war.
2. Auf ein zustimmendes Votum ohne Stand vermerkte der Lotse den Stand als offen und legte drei Tickets mit `ready-for-agent` an.
3. Aus einer mehrdeutigen Formulierung schrieb der Lotse zusätzliche Pflichten zu Speicherung und Validierung als bestätigte Muss-Kriterien ins Ticket.
4. Im Produktlauf änderte der beauftragte Diff beiläufig das Verhalten eines zweiten Verbrauchers. Der Architekturprüfer sah das und den fehlenden Test dort, nannte die Wirkung aber vom Kunden gedeckt. Die dokumentierte Kundenentscheidung betraf nur den ersten Verbraucher.

Die Ursache lag jeweils im Wortlaut von Manifest, Rollen und Skill. Die Detailregeln stehen im Skill, die Rollen verweisen darauf. Geändert sind `[[delegates]]` und `[[partners]]` in `setups/entwicklung/setup.toml`, beide Rollen, der Skill `architekturanfrage` und die Szenarien, die diese Stellen schon berührten.

- Das Schlussreview am tatsächlichen Diff holt die Rolle ein, die gebaut hat. Sie verarbeitet die Befunde, legt den geänderten Stand demselben Aussteller erneut vor und berichtet dem Auftraggeber. Eine Übergabe weist diese Aufgabe keinem anderen zu.
- Der Satz „keine getrennte Instanz verfügbar“ oben ist enger gefasst: Als Weg zum Partner zählt auch ein Werkzeug, das eine unabhängige Instanz befragt. Erst wenn jeder Weg fehlt, gibt die Rolle den Vorgang mit Diff, Belegen, Empfänger und offenem Status zurück. Ein Ticket mit Architekturbezug schließt nur mit `bestätigt` am Lieferstand.
- Ein Votum und eine Kundenentscheidung binden nur für den Gegenstand, den ihr Wortlaut nennt: Stand, Umfang und Mandat. Ein fehlender Stand ist ein Fall davon. Was fehlt, trägt keine endgültige Spec, kein freies Ticket und keinen Abschluss. Die Rolle nennt den fehlenden Beleg und fragt den Aussteller.
- Erreicht der tatsächliche Diff oder sein gemeinsamer Vertrag einen Bereich oder Verbraucher außerhalb des Auftrags, benennt die Rolle die dort geänderte Wirkung, die Prüfung der bekannten Zusagen und den Originalbeleg des zuständigen Eigentümers, bei neuer Produktwirkung des Produktberechtigten. Fehlt er, grenzt sie die Wirkung auf den Auftrag ein und prüft nach oder gibt die offene Produktentscheidung mit Empfänger zurück. Ein Architekturvotum und bestandene Tests sind keine Freigabe des Kunden. Ohne solche Betroffenheit genügt ein Satz.
- Ein funktionales Muss-Kriterium braucht eine bestätigte Entscheidung des Nutzers. Technische Tatsachen schlägt die Rolle selbst nach. Den Nutzer fragt sie nur, wenn eine benennbare Stelle in Spec oder Ticket seine Entscheidung braucht.
- Die Wiederverwendung eines Votums bei unverändertem Stand bleibt, wie sie oben steht.

Ein Laufbeleg zu diesem Nachtrag steht aus. Der Rückweg des Implementierers bei technischem Hindernis und der Fall aus Befund 4 haben noch kein eigenes Szenario. Das Architektur-Setup ist unverändert: Die Korrektur zu Befund 4 wirkt bei Übergabe und Annahme im Setup `entwicklung`, nicht im Prüfer selbst.

## Nachtrag vom 10.12.2026: Abschrift ist kein Original

Entschieden hat die Fable-Leitung im Nutzerauftrag, Original in `docs/pocock-belege/opus/fruehberatung-vertragsfix.json`, Feld `mandat_fable`. Fachliche Vorberatung: unabhängige Opus-Architektur, `docs/pocock-belege/opus/fruehberatung.json#gesonderte_fachberatung`. Umgesetzt hat die Implementierungsinstanz Opus 5.5 am Katalogpin `ec67ddd`, Ticket `.scratch/originalablage/issues/01-originalabgleich.md`. Anlass: Eine Ticketkopie eines Votums trug den richtigen Quellhash und hieß „unverändert“, obwohl sechs Zeilen fehlten.

- Ein vorhandenes Original wird verlinkt und nicht kopiert. Eine flüchtige Rückgabe wird über einen nachweislich vorhandenen modellfreien Export quittiert, sonst als gekennzeichnete Abschrift gesichert.
- Maßgeblich ist der übermittelte öffentliche Antworttext als exakte UTF-8-Bytes wie geliefert, mit oder ohne Schlusszeilenumbruch. Eine Abschrift wird nur über eine vorab festgelegte, umkehrbare Einbettung extrahiert.
- „Unverändert“ oder „vollständig“ verlangt einen Werkzeugvergleich exakter Bytes oder unabhängig berechneter Hashes von Quelle und Ziel. Ist die Quelle erreichbar und ein Werkzeug verfügbar, wird abgeglichen. „Ungeprüft“ heißt eine Abschrift nur, wenn das nicht möglich ist, mit Grund und Empfänger. Jeder Bericht führt schon im ersten Satz denselben Ablagestatus wie die Akte. Ein Hash wird nicht erzwungen.
- Ablage, Mandat und Fachurteil sind getrennte Nachweise. Eine unbestätigte Ablage lässt das damalige Fachurteil und seine Wirkung im Mandat bestehen. Gesperrt ist nur eine fällige Wirkung, die den bestätigten Wortlaut voraussetzt. Eine heute unerreichbare Quelle ist eine Fundlücke und kein fehlendes Votum. Eine falsche Mandats- oder Standbindung deckt den Gegenstand nicht.
- Es gibt keine allgemeine Hashpflicht und kein neues Werkzeug. Der fehlende Export des Brokers ist ein Laborthema.

Erststand und Korrekturstand R2 erhielten vom unabhängigen Prüfer jeweils `abweichung`. Die erneute Prüfung dieses Stands folgt in der Prüferakte. Verhaltensergebnisse gelten nur für den Stand, an dem sie beobachtet wurden.

R4 nach Fable-Entscheid im Nutzerauftrag: Frische normale Sitzungen ohne Export öffneten den Projekteinstieg, teils aber weder Manifest noch Skill noch Aktenregel, und nannten eine ungeprüfte Abschrift im ersten Satz „vollständig“. Der Projekteinstieg verweist darum bei Übernahme, Archivierung oder Wiederaufnahme eines Fachvotums auf Schritt 7. Dort unterscheidet allein die Frage „Was trägt ohne Abgleich?“ Ablegenden oder Übermittler vom Urheber des Urteils sowie fehlende, vorgelegte unbestätigte und geprüfte Antworten.
