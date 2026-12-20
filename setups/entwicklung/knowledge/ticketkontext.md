# Wer entscheidet und wer prüft?

Im Ticket genügen `Anforderungen: A1, A2`, der bestehende Planbezug und ein Verweis unter `## Comments` auf diesen Weg. Kriterien und echte Ausnahmen stehen weiter im Auftrag. Keine Kopie von Rollen, Regeln oder Prüflisten.

## Was lese ich gemeinsam?

Aus der Projektwurzel für Codex und Claude Code, ohne Netzwerk oder Produktstart. Ohne Nummern gilt das ganze Vorhaben. `--stand` wählt eine volle Commit-ID statt HEAD.

```sh
python -IB .agentenkatalog/setups/entwicklung/tools/ticketkontext.py .scratch/umtausch 01 02 --kurz
python -IB .agentenkatalog/setups/entwicklung/tools/ticketkontext.py .scratch/umtausch 01 02
```

- **Welche Zusage gilt?** Die aktuelle lokale Akte liefert Planhash, Ticket, Kriterien, Vorleistungen und Einwände. Lies in `plan.json` beim Ticket `abfolge`, `fehler`, `vorgaben`, `adr` und die Originale der `pruefung`. Die Git-ID bindet nur die eingecheckten Quellen. Nach Änderung beide Stände erneut vergleichen.
- **Wer antwortet?** `anforderungen` nennt pro ID Eigentümer, Originalpfad, Zeile und gegebenenfalls Symbolstellen. `bereiche` verweist auf Rolle und Eltern, `rollen` auf den Projekteinstieg. `gemeinsam` ist der engste gemeinsame Zuständige der ermittelten Eigentümer und Plansysteme. Bei einem konkreten Konflikt nur den gemeinsamen Elternbereich der Streitparteien einschalten. Ein unverknüpfter Pfad bleibt offen.
- **Was wirkt mit?** `zustaende` nennt Schreiber, Leser und Gegenproben. `pfade` und `testpfade` bündeln direkte Dateibindungen nach Pfad, `gemeinsame_pfade` mögliche Überschneidungen. Testnamen sind Suchhinweise. Die tatsächliche Route, benannte Fälle und ausgeführte Erwartungen separat prüfen. `--kurz` zählt die Pfadlisten. Die [Wirkungsprüfung](../skills/architekturanfrage/SKILL.md) am Diff bleibt erforderlich.
- **Welche Standards gelten?** Im versionierten `architektur/wirkung.json` kann `"guidelines":{"*":["AGENTS.md","CLAUDE.md"],"client":["ui/richtlinien.md"]}` gemeinsame und bereichsspezifische Pfade nennen. Von der Wurzel bis zum Eigentümer lesen. Nur vorhandene reguläre Projektdateien verweisen. Fehlen Zuordnungen oder der Architekturpartner, die Stelle mit der Lücke befassen.
- **Welche Arbeit muss nacheinander laufen?** Vereinbarte Ausnahmen, die der Index allein noch nicht zeigt, können in `arbeitswege.json` neben `plan.json` stehen. `folge` nennt pro geteiltem Schreibpfad die Reihenfolge der Tickets, `pruefen` zusätzliche Prüffundstellen je Ticket. Pro gemeinsamem Pfad nur ein Schreiber. Bei geändertem Plan oder neuer Wirkung am Original neu bestimmen. Keine Freigabe und kein zweiter Tracker.

```json
{"plan":"<bestätigter Planhash>","folge":{"ui/ausgabe.ts":["01","02"]},"pruefen":{"01":["ui/ausgabe.test.ts"]}}
```

Exit 1 meldet Lücken, auch offene Auflagen oder fehlende Prüfwege. Ein erfolgreiches Nachschlagen bestätigt weder Zustimmung noch Testerfolg. Die [Ticketführung](../skills/ticketfuehrung/SKILL.md) prüft den Start.

## Was bleibt trotz früherem Ja offen?

Vor dem Ziel unter `## Comments` je konkretem Befund eine eindeutige ID, den beanstandeten Stand und die Originalfundstelle festhalten. `Einwand` und `Auflage` sperren den Abschluss gleichermaßen. `Art: Beleglücke` gilt ausschließlich für eine fehlende Probe ohne fachliche Änderung. `Betroffen: unklar` verlangt alle bisherigen Stellen einschließlich Plansystemen und Kontexten.

```md
### Einwand E1
- Stand: abc1234
- Bisher: Mobile, Web
- Betroffen: Mobile
- Befund: Leserprobe fehlt, siehe pruefung/mobil.md
- Art: Beleglücke

### Auflage A1
- Stand: abc1234
- Bisher: Mobile, Web
- Betroffen: unklar
- Befund: Vorschau nach Widerruf korrigieren, siehe pruefung/web.md
```

Im letzten `### Abschlussbeleg` zusätzlich zu den Kriterien und drei unabhängigen Schlussachsen die Originalprobe je ID und die betroffenen Bereichsvoten am selben Ziel ergänzen. Beispiele für die Zusatzzeilen folgen. Der Implementierer öffnet die Originale. Die Strukturprüfung erteilt kein Urteil. Eine inhaltliche Ergänzung der Akte nach dem Ziel verlangt ein neues Ziel.

```md
- Gegenprobe E1: bestanden | Stand def7890 | Probe Leserroute vor und nach Widerruf bestanden
- Gegenprobe A1: bestanden | Stand def7890 | Probe Vorschau nach Widerruf leer
- Votum Mobile: bestätigt | Aussteller Team Mobile | Quelle pruefung/mobil-neu.md | Stand def7890
- Votum Web: bestätigt | Aussteller Team Web | Quelle pruefung/web-neu.md | Stand def7890
```

Bei einer reinen Beleglücke darf der vor dem Ziel registrierte Einwand `- Stand: Lieferziel` tragen. Im späteren Abschlussbeleg ist der tatsächliche Stand zwingend. Für jede serielle Lieferung und jeden PR gilt [ADR 0031](../../../docs/adr/0031-ticketkontext-und-rueckweg.md). Auch beim Direktauftrag ist die Spec zu prüfen, hier am Ticket selbst.

## Welche externe Zuordnung ist belegt?

Bei einem lokalen Tracker mit bestehenden Issues kann der Betreiber die manuelle Zuordnung gegen einen vollständigen Abruf prüfen. Dazu gehören die übernommene `originale.json`, der bestätigte Plan und der im Projekt verifizierte Abruf. Die Ausgabe ist nur ein Identitätsvergleich. Prüfe jede Abweichung und die jüngeren Kommentare am Original. Der [GitHub-Abgleich](github.md) behält seine eigenen Vorgaben für Bindungen, Übernahme und Abschluss. Keine automatische Quittung, neue Berechtigung oder Änderung des Trackers.

```sh
python -IB .agentenkatalog/setups/entwicklung/tools/bestandsabgleich.py .scratch/umtausch abruf.json --repo team/projekt --plan <Planhash>
```
