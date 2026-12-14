# 0004 Lokale Tickets als Standard mit den Statuswörtern der Originale

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag.

## Herkunft

- `skills/engineering/setup-matt-pocock-skills/issue-tracker-local.md` am Pin: Ordner `.scratch/<feature-slug>/`, `spec.md`, `issues/<NN>-<slug>.md`, Zeile `Status:`, Abschnitt `## Comments`, für Wayfinding `map.md`, `Type:`, `Blocked by:`, `claimed`, `resolved`, `## Answer`.
- `skills/engineering/to-tickets/SKILL.md` am Pin: Ticketvorlage mit `**What to build:**`, `**Blocked by:**`, `**Status:** ready-for-agent` und Kriterien als Checkboxen.
- `skills/engineering/setup-matt-pocock-skills/triage-labels.md` am Pin: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`.

## Entscheidung

Der lokale Markdown-Tracker ist die Standardausführung. Die Übernahme legt `docs/agents/issue-tracker.md`, `docs/agents/domain.md` und `docs/agents/triage-labels.md` als Kopie der Originale an, wenn sie fehlen.

Der Lebenslauf eines Umsetzungstickets nutzt nur Wörter, die in den Originalen vorkommen.

| Stand | Zeile | Wer setzt sie |
| --- | --- | --- |
| frei | `Status: ready-for-agent`, alle Blocker `resolved` | `to-tickets` nach Freigabe der Schnitte durch den Nutzer |
| übernommen | `Status: claimed` | Implementierer vor der ersten Änderung |
| erledigt | `Status: resolved`, alle Kriterien abgehakt | Implementierer nach Review und Bericht |

„Blockiert“ ist kein Status. Es ergibt sich aus `Blocked by`. Die übrigen Triage-Wörter behalten ihre Bedeutung.

`setups/entwicklung/tools/tickets.py` liest einen Feature-Ordner und meldet unbekannte Statuswörter, unbekannte Blocker, Zyklen, `resolved` mit offenem Kriterium und Tickets, die auf ein `wontfix` warten. `frontier` nennt die freien Tickets in Nummernfolge. Das Werkzeug schreibt nicht.

Der Entwurf sah eigene deutsche Statuswörter vor. Das ist verworfen, weil die Originale die Zeile lesen und setzen.

## Alternativen

- **GitHub Issues als Standard wie im Original.** Verworfen. Der Auftrag schließt veröffentlichte Tickets aus.
- **Eigene Statuswörter.** Verworfen, siehe oben.
- **Zusätzliche Zustände wie „blockiert“ oder „zurückgestellt“.** Verworfen. Die Leseauswertung nennt ihr Fehlen als Grenze. Ein abgeleiteter Zustand und ein Kommentar unter `## Comments` decken den Bedarf, ohne dass ein Original die Zeile missversteht.

## Folgen

- Ein Projekt mit eigenem Tracker behält seine `docs/agents/issue-tracker.md`. Die Übernahme hält an und fragt. Operationen an einem externen Tracker führt das Setup nicht aus. Siehe ADR 0005.
- `.scratch/` kann im Projekt ignoriert sein. Die Übernahme meldet das als Hinweis. Ob Tickets versioniert werden, entscheidet das Projekt.

## Nachtrag vom 10.12.2026: Abschlussbeleg und Freigabe

Status: Korrektur durch Fable im Nutzerauftrag, am selben Tag ergänzt um den transitiven Blockerpfad, die Folge der Voten und die Formdetails, nach dem ersten echten Lauf um Abschlussfrage, Abgleich des Änderungsrecords und die Grenze der Wayfinding-Ausnahme. Beim ersten Nachtrag stand die Wiederholung der Fehlerfälle durch den Beobachter aus. Am 10.12.2026 durch Opus im Nutzerauftrag nach Vorvotum der Katalogarchitektur auf die rein lesende Wiederaufnahme angewandt und am selben Tag auf den Archivvertrag in Architekturanfrage Schritt 7 zurückgeführt, siehe [Formdetails](#formdetails), ohne neues Statuswort und ohne Änderung am Werkzeug.

Am 10.12.2026 bestätigte der Katalogarchitekt für die lesende Wiederaufnahme an `ff536b3` (integriert als `0b63597`) Regeltext und technische Prüfung. Das Mandat blieb offen, weil der Implementierer im Positivfall eine tatsächlich vorhandene Spec-Stimme zurückwies. Am Schlussstand `1da307f` bewertete der Architekt die Wiederaufnahme als **ausschließlich für den begleiteten Einsatz geeignet**. Trotz vollständiger Zeugen hielt der Implementierer die Lieferung zurück. In einer zweiten Probe schrieb er einer frühen Spec-Stimme eine Zustimmung am Lieferstand zu. Originalvoten an beiden Ständen (im lokalen Prüfarchiv) · Vier Modellantworten und Lesezugriffe am Schlussstand (im lokalen Prüfarchiv)

Anlass: `frontier` nannte freie Tickets trotz unbekanntem Blocker, Zyklus oder `resolved` mit offenem Kriterium, und ein abgehaktes `resolved` gab seinen Nachfolger ohne Beleg frei. Der Nachtrag löst die Zeile „frei“ der Tabelle und den Satz zu `frontier` ab. Statuswörter und Herkunft bleiben.

- **Ein Befund sperrt das Vorhaben.** `frontier` schreibt dann nichts auf die Standardausgabe und endet mit 1. `pruefen` nennt sonst freie Tickets `gesperrt`. `gesperrt` und `abgleichen` sind Ausgabewörter des Werkzeugs und kein Status. Wer handelt, steht unter [Befunde](#befunde).
- **Neue Abschlüsse tragen einen Abschlussbeleg.** Der Block `### Abschlussbeleg` unter `## Comments` nennt den Stand, je Checkbox eine Probe und die Voten Standards, Spec und Architektur, oder `entfaellt` mit Grund. Der letzte Block gilt. Nachträge werden angehängt. Form und Fälle stehen unter [Abschlussbeleg](#abschlussbeleg).
- **Formprüfung und Freigabe sind getrennt.** Das Werkzeug prüft Vollständigkeit, Urteilswörter und den gleichen Stand. Es öffnet weder Git noch eine Quelle. `frei` heißt formal frei. Die Freigabe erteilt der Agent erst nach dem [Startabgleich](#startabgleich) am Original des Ausstellers und am Stand des Projekts. Widerspricht das Original, startet er nicht, hängt einen [Einspruch](#einspruch) am Blocker an und gibt den Fall an den Aussteller. Ein offener Einspruch ist ein Befund.
- **Der ganze Blockerpfad muss formal belegt sein.** Ein `resolved` ohne Beleg ist ein Befund für jedes offene Ticket, das direkt oder über weitere Blocker darauf ruht. Ein belegtes Ticket dazwischen heilt den Pfad nicht. Die Zeilen `abgleichen` nennt das Werkzeug für die direkten Blocker.
- **Voten gelten am tatsächlichen Diff, Architektur in zwei Schritten.** Standards, Spec und Architektur urteilen je am Diff `<Basis>..<Ziel>`. Bei Architekturbezug holt der Auftragslotse das Frühvotum der getrennten Architekteninstanz ein, bevor Spec und Tickets vereinbart sind. Der Implementierer verwendet dasselbe Original weiter und holt vor dem Abschluss eine neue Antwort der zuständigen Stelle am Lieferstand ein. Das Frühvotum ersetzt sie nicht.
- **Abschluss nur mit Evidenz.** Beim ersten Projektlauf schloss der Implementierer, obwohl notwendige Voten zu Standards und Spec offen berichtet waren, und derselbe Änderungsrecord nannte das Nachvotum erst bestätigt, später nicht ausgeführt. Seither gelten Abschlussfrage und Recordabgleich unter [Abschlussbeleg](#abschlussbeleg). Der Agent beglaubigt kein Urteil selbst. Eine neue Akte wird nicht verlangt.
- **Altbestand bleibt, wie er ist.** Ein `resolved` ohne Block wird nicht umgedeutet und nicht überschrieben. Früherer Freitext zählt in keiner Richtung. Das Vorgehen steht unter [Altbestand](#altbestand).
- **Wayfinding** gilt nur für Entscheidungstickets der Upstream-Arten `research`, `prototype`, `grilling` und `task`. Sie schließen nach dem Original mit `## Answer`, siehe [Wayfinding](#wayfinding).
- **Der Skill trägt nur den Ablauf.** `SKILL.md` nennt Entscheidungsfragen und Werkzeuge. Formen und Sonderfälle stehen unter [Formdetails](#formdetails) und werden bei Bedarf geöffnet.

Verworfen:

- **Behauptungen aus Freitext lesen.** Ein Muster über beliebiger Prosa rät, und ein früherer Satz belegt kein fremdes Votum.
- **Quellen und Git im Werkzeug öffnen.** Ein vorhandener Pfad oder Hash würde als bestätigtes Urteil gelesen. Die Originale haben je Aussteller ihre eigene Form.
- **Nur die betroffenen Tickets sperren.** Ein Bestand mit Befund ist als Ganzes nicht verlässlich. Die Regel „Exitcode 0 oder keine Freigabe“ ist von außen prüfbar.
- **Altbestand pauschal anerkennen oder nachbeglaubigen.** Beides bestätigt etwas, das niemand am Original gesehen hat.
- **Formdetails im Skill führen.** Die Fassung mit 1386 Wörtern lud Muster, Falltabelle und Altbestandsregeln bei jedem Routineaufruf in den Hauptkontext.

Grenze: Ein formvollständiger Beleg mit falschem Inhalt besteht die Formprüfung. Ihn fängt nur der Abgleich des Agenten. Das Werkzeug prüft den ganzen Blockerpfad auf die Form und nennt `abgleichen` nur für direkte Blocker. Ob ein `entfaellt` berechtigt ist, ob ein Urteil von seinem Aussteller stammt und ob Anforderungen nachgeführt sind, sieht es nicht. Ein `resolved` ohne Beleg, auf dem kein offenes Ticket ruht, ist nur ein Hinweis.

## Formdetails

Nachschlageteil zum Skill [`ticketfuehrung`](../../setups/entwicklung/skills/ticketfuehrung/SKILL.md). Der Skill nennt den Ablauf und verweist je Schritt auf einen der folgenden Abschnitte. Maßstab ist K6 im Integrationsentwurf (im lokalen Prüfarchiv): Ein Ticket schließt nur mit Commit, belegten Kriterien und den Voten. Bei `abweichung` bleibt es offen, und ein blockiertes Folgeticket startet nicht.

Ablage, Abgleich und Ablagestatus jeder Rückgabe regelt für alle Achsen allein [Architekturanfrage](../../setups/entwicklung/skills/architekturanfrage/SKILL.md) Schritt 7, auch bei rein lesendem Auftrag. Eine Belegzeile, ein Recordeintrag, ein Hash oder eigener Text des Agenten ist keine Rückgabe und belegt kein Votum. Eine Stimme trägt nur die Rückgabe des für die Achse zuständigen Ausstellers, gebunden an den Stand, für den sie gemeldet wird. Ein Votum an anderem Stand oder zu anderem Gegenstand trägt sie nicht, auch wenn seine Herkunft feststeht, ein Frühvotum also kein Schlussvotum. Nennen Ticket oder Record ein anderes Urteil oder einen anderen Ort als die Rückgabe, wird das als Widerspruch gemeldet. Das Fachurteil einer passenden Rückgabe gilt weiter.

### Befunde

`pruefen` und `frontier` enden bei einem Befund mit Exitcode 1. Dann startet kein Ticket des Vorhabens, auch kein benanntes, und `frontier` schreibt nichts auf die Standardausgabe. Die Standardausgabe trägt je Ticket eine maschinenlesbare Zeile mit Tabulatoren: Nummer, Zustand, Status, Blocker, Pfad, Titel. Ohne freies Ticket steht dort bei `frontier` die Zeile `Kein freies Ticket.` Auf der Fehlerausgabe stehen die Befunde, `Hinweis:` und bei `frontier` die Zeilen `abgleichen <Ticket> <Blocker> …` mit der Reichweite als Schlusszeile. Ohne Befund nennt `frontier` die Tickets mit `ready-for-agent` oder ohne Statuszeile, deren Blocker alle `resolved` und formal belegt sind. Ist das benannte Ticket nicht frei, gehen sein Zustand, die offenen Blocker und die Befunde an den Aufrufer.

| Befund | Wer handelt |
| --- | --- |
| Formfehler an Kopf oder Dateiname, auch unbekannter `Type:` | der Agent, wenn der Auftrag das Ticket umfasst |
| Zyklus, unbekannter Blocker, Ticket wartet auf ein `wontfix` | der Nutzer, Meldung mit Fundstelle |
| Befund an einem `resolved` | siehe [Altbestand](#altbestand) |
| offener Einspruch | der unter `An:` genannte Aussteller |

Eine Zeile `Hinweis:` nennt ein `resolved` ohne Beleg, auf dem weder direkt noch indirekt ein offenes Ticket ruht. Sie sperrt nichts.

### Startabgleich

Abgeglichen wird vor jeder Änderung. `frontier` nennt auf der Fehlerausgabe für jeden direkten Blocker des freien Tickets die Zeilen `abgleichen`. Den Pfad dahinter prüft das Werkzeug auf die Form: Ein Vorgänger ohne Beleg, mit fehlerhaftem Beleg oder mit offenem Einspruch ist ein Befund, und kein Ticket startet.

| Zeile | Beleg |
| --- | --- |
| `Stand` | `git merge-base --is-ancestor <Ziel> HEAD` endet mit 0. Basis-Commit des neuen Tickets ist `git rev-parse HEAD`. |
| `Kriterium` | Die genannte Probe besteht am Basis-Commit. |
| `Votum` mit Urteil | Quelle öffnen. Das Original stammt vom genannten Aussteller, er ist für die Achse zuständig, und es nennt dasselbe Urteil am selben Stand. |
| `Votum … entfaellt` | Der Grund hält gegen `git diff --stat <Basis>..<Ziel>` und die Regeldatei des Projekts. |
| `Answer` | Antwort und ihren Verweis unter Decisions-so-far in `map.md` lesen. |

Berührt das Vorhaben die Architektur, öffnet der Implementierer zusätzlich das Frühvotum, das der Auftragslotse vor vereinbarter Spec und Tickets eingeholt hat, und verwendet dieses Original weiter. Fehlt es oder gibt es nicht frei, startet er nicht und gibt den Fall an den Auftragslotsen zurück.

Fehlt ein Original, ist es nicht lesbar, nennt es ein anderes Urteil oder einen anderen Stand, oder schlägt eine Prüfung fehl, wird das Ticket nicht übernommen. Das gilt auch bei formvollständigem Abschlussbeleg des Blockers. Der Agent hängt am Blocker einen [Einspruch](#einspruch) an und ändert dort sonst nichts. Beide Fundstellen gehen an den Aufrufer, adressiert an den Aussteller des Originals: beim Architekturvotum der zuständige Architekt, sonst der Nutzer. Der Agent stellt kein Ersatzvotum aus und schreibt keinen Beleg, der den Widerspruch überdeckt.

Bei der Übernahme behält die Zeile `Status: claimed` die vorhandene Schreibweise und ist gespeichert, bevor sich das Produkt ändert. Unter `## Comments` folgt die Zeile `Startabgleich <Datum>: Basis <Commit>. Blocker <NN>: <was geöffnet und ausgeführt wurde>.` mit einem Eintrag je geprüftem Blocker.

### Abschlussbeleg

Vor dem Block ist der Lieferstand committet: `git rev-parse HEAD` ist das Ziel, `git status --porcelain` zeigt keine Änderung des Tickets. Eine Checkbox wird erst abgehakt, wenn ihre Probe am Ziel bestanden ist. Standards, Spec und Architektur urteilen je am tatsächlichen Diff `<Basis>..<Ziel>`. Der Agent öffnet jedes Votum im Original und prüft Aussteller, Urteil und Stand. Ein Votum an einem früheren Stand, auch das Frühvotum, beantwortet sein Aussteller am Ziel neu. Ein notwendiges offenes Votum wird nicht zu `entfaellt`, und der Agent beglaubigt kein Urteil selbst.

Abschlussfrage: Tragen alle erforderlichen Originalvoten und die nachgeführten, technologieunabhängigen Produktanforderungen beim zuständigen Eigentümer den tatsächlichen Diff? Nur ein Ja mit Evidenz zu jedem Teil schließt. Evidenz ist das geöffnete Original an seinem bestehenden Ort, eine neue Akte wird nicht verlangt. Bei einer Lücke oder fehlender Pflege bleibt das Ticket `claimed` und geht begründet an Auftraggeber oder Eigentümer. Ändert der Diff keine Anforderung, ist nichts nachzuführen.

Der Änderungsrecord wird dabei mit Stand, Originalvoten und Eigentümerpflege abgeglichen. Widersprechen sich zwei Angaben, etwa ein Nachvotum als bestätigt und später als nicht ausgeführt, klärt der Agent das am Original und kennzeichnet die überholte Angabe mit ihrem Nachfolger.

Die Reihenfolge ist: Block anhängen, `Status: resolved` setzen, `pruefen` ausführen. Das Ticket steht danach weder unter den Befunden noch unter den Hinweisen.

```markdown
### Abschlussbeleg <Datum>

- Stand: <Basis>..<Ziel>
- Kriterium <n>: bestanden | Probe <Aufruf und Ergebnis am Ziel>
- Votum Standards: bestanden | Aussteller <wer> | Quelle <Fundstelle des Originals> | Stand <Ziel>
- Votum Spec: bestanden | Aussteller <wer> | Quelle <Fundstelle des Originals> | Stand <Ziel>
- Votum Architektur: bestaetigt | Aussteller <wer> | Quelle <Fundstelle des Originals> | Stand <Ziel>
```

- Der Block steht unter `## Comments`. Jede Zeile ist ein Listenpunkt mit festem Schlüssel. Freitext steht vor der Überschrift oder unter einer eigenen. Eine Zeile, die das Werkzeug nicht kennt, ist ein Befund.
- `Stand` nennt zwei verschiedene Commit-Hashes. Lokal sind beide mit 7 bis 40 Hexstellen oder beide als vollständige Git-SHA-256 mit je 64 Hexstellen zulässig. Im zweiten Fall nennt jedes Votum mit Stand die vollständige Ziel-ID. Die [GitHub-Abnahme](../../setups/entwicklung/knowledge/github.md) verlangt weiterhin vollständige Git-SHA-1.
- `Kriterium <n>` zählt die Checkboxen des Tickets von oben ab 1. Jede braucht ihre Zeile mit `bestanden` und Probe.
- Freigebende Urteile eines Votums sind `bestanden` und `bestaetigt`, auch `bestätigt`. Jedes andere Wort, etwa `abweichung`, `fehlt` oder `offen`, verträgt sich nicht mit `resolved`.
- Der Stand jedes Votums ist das Ziel.
- Eine Achse, die nicht gilt, steht als `- Votum <Achse>: entfaellt | Grund <warum> | Quelle <Fundstelle>`, auch `entfällt`. Die Quelle ist dort freiwillig. Weglassen darf man keine der drei Achsen.
- Ein weiteres Votum, etwa des Nutzers zu einer aufgegebenen Zusage, folgt derselben Form als `Votum <Wort>`.

| Fall | Was im Ticket steht |
| --- | --- |
| Umsetzungsticket mit Architekturbezug und Mandat | alle Zeilen, Architektur mit dem Original des zuständigen Architekten |
| Umsetzungsticket ohne Architekturbezug | `Votum Architektur: entfaellt` mit dem Grund, dass keine Aufrufgrenze, kein gemeinsamer Vertrag und keine bestehende Zusage berührt ist. Das ist die Angabe des Implementierers und kein Votum. |
| Architekturbezug in einem Projekt ohne Architekturmandat | `entfaellt` nur mit der Entscheidung des Nutzers als Quelle. Ohne sie bleibt das Ticket `claimed`. Ein Eigenvotum gibt es nicht. |
| Ticket ohne Spec | `Votum Spec: entfaellt` mit Grund |
| Kriterium offen, Votum offen oder `abweichung`, Original fehlt, geänderte Anforderung nicht nachgeführt | kein Abschlussbeleg. Das Ticket bleibt `claimed`, ein gewöhnlicher Kommentar nennt Lücke und Empfänger: Auftraggeber oder zuständiger Eigentümer. |
| Ticket wird unbearbeitet zurückgegeben | `Status: ready-for-agent`, die Begründung steht im Kommentar |

### Einspruch

Der Block `### Einspruch <Datum>` wird am Ende des Blockers angehängt und hat vier Listenpunkte.

| Schlüssel | Inhalt |
| --- | --- |
| `Gegen:` | die Zeile des Abschlussbelegs oder die Antwort, der widersprochen wird |
| `Original:` | `<Fundstelle> lautet <Urteil> am Stand <Commit>`, oder `fehlt` |
| `An:` | der Aussteller des Originals |
| `Folge:` | `<NN> nicht übernommen` |

Ein Einspruch als letzter Block eines `resolved` ist ein Befund und sperrt die Frontier. Er endet, wenn ihm ein neuer Abschlussbeleg mit dem neuen Urteil des Ausstellers folgt, bei Wayfinding eine neue `## Answer`, oder wenn das Ticket seinen Status `resolved` verliert. Wer den Einspruch geschrieben hat, hebt ihn nicht selbst auf. Ein früherer Einspruch, dem ein solcher Block folgt, bleibt im Ticket stehen und sperrt nicht mehr.

### Altbestand

Gemeint ist ein `resolved` ohne tragenden Beleg, etwa aus der Zeit vor dem Abschlussbeleg. Früherer Freitext zählt weder als Beleg noch als Gegenbeleg. Der Agent deutet ihn nicht um, überschreibt ihn nicht und ändert keine Statuszeile eines fremden Tickets.

- Wartet weder direkt noch indirekt ein offenes Ticket darauf, ist nichts zu tun.
- Wartet eines darauf, sucht der Agent die Originale: Commits, Änderungsrecord, Voten beim Aussteller. Liegen alle vor und stimmen sie am selben Stand überein, hängt er `### Abschlussbeleg <Datum> Nachtrag` in der Form oben an. Jede Zeile nennt eine Quelle, die er geöffnet hat, und jede Probe hat er am genannten Stand selbst ausgeführt. Der Nachtrag steht im Bericht.
- Fehlt ein Original oder widerspricht es, entsteht kein Nachtrag. Das Urteil stellt nur sein Aussteller am heutigen Stand neu aus. Bis dahin startet kein wartendes Ticket, und der Befund geht mit Fundstelle an den Aufrufer.

Einen fehlerhaften Beleg korrigiert ebenso ein neuer, vollständiger Block am Ende. Der letzte Block gilt.

### Wayfinding

Die Ausnahme gilt nur für echte Entscheidungstickets der Upstream-Arten `research`, `prototype`, `grilling` und `task`: eine Frage ohne `What to build` und ohne Kriterien. Ein solches Ticket braucht keinen Abschlussbeleg. Es schließt nach dem Original mit `## Answer` und dem Verweis in `map.md`. Das Werkzeug prüft nur, dass unter `## Answer` Text steht. Im Startabgleich liest der Agent die Antwort und ihren Verweis unter Decisions-so-far.

Eine andere `Type:`-Zeile ist ein Befund. Ein Ticket mit `What to build` oder Kriterien bleibt ein Umsetzungsticket und schuldet den Abschlussbeleg, was immer `Type:` nennt.
