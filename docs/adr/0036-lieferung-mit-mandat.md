# 0036 · Gebündelte Lieferung als PR mit Liefermandat

17. Dezember 2026 · Entscheidung der Katalogpflege zum Nutzerauftrag zur Arbeit mit Claude Code. Gilt für Entwicklung. Ergänzt den Nachtrag zu 0005 (`docs/adr/0005-keine-externen-mutationen.md`) und die Ticketzuteilung. 0005 gilt ohne Mandat unverändert.

## Anlass

Im Pilotprojekt blieb die geprüfte Lieferung lokal liegen. Ein explizites Liefermandat und ein gemeinsamer PR für zusammengehörige Tickets machen das Vorgehen nachvollziehbar.

## Entscheidung

- **Liefermandat.** Der Nutzer kann in `docs/agents/lieferung.md` ein Mandat festhalten und auf der Basis committen. Eine Rolle legt es nie selbst an und ändert es nie. Inhalt: Repository, Basis, Runner, Pflichtchecks, Merge-Methode und Ausschlüsse, mit Datum und Nutzerwortlaut. Nur dann pusht die liefernde Rolle, eröffnet den PR, approvt und mergt ihn, nach Schritt 7 der PR-Vorbereitung. Unteragenten tun das nie. Label, Remote, `main`, Release, Deploy und Force-Push bleiben ausgeschlossen, Issues bis auf den Abschluss nach dem Nachtrag vom 19.12.2026.
- **PR-Approve.** Approvt wird erst, wenn die unabhängige Schlussprüfung alle Achsen bis zur Solution `bestätigt` und die Pflichtchecks am selben Kopf grün sind. Der entfernte Kopf muss die geprüfte SHA sein, die Basis sein Vorfahr. Gemergt wird mit `--match-head-commit`, nie mit `--admin` oder `--auto`. Lehnt GitHub das Approve des eigenen PR ab, ersetzt es der PR-Kommentar mit dem Prüfurteil.
- **Bündel.** Teilen freie Tickets Anforderungs-IDs, Zustände oder Dateien und hängen fachlich zusammen, schlägt der Implementierer es dem Lotsen über die Solution vor. Die Solution bestätigt es im Wirkungsinventar, der Lotse übergibt es seriell, nie im Parallelmodus. Das Bündel hat ein Inventar, einen Lieferstand, eine Schlussprüfung und einen PR. Jedes Ticket behält Kriterien, Status und Kommentar.

- **Nachtrag 18.12.2026.** Konfliktdateien kommen vor der Auflösung ins Wirkungsinventar, und ihre Auflagen gelten. Im Zweifel bleibt die geprüfte Ticketfassung. Die Schlussprüfung startet parallel zu den Checks. Pflichtchecks zählen auf jedem lokalen Runner mit dem Label des Mandats. Ein Job, der an einem unveränderten Test außerhalb des Diffs scheitert, darf am selben Kopf einmal wiederholt werden, wenn derselbe Test an der Basis grün war, mit Begründung im PR und Folgearbeit beim Eigentümer.
- **Nachtrag 18.12.2026, Parallelbetrieb.** Auf ausdrücklichen Parallelauftrag laufen unabhängige Bündel in eigenen liefernden Hauptsitzungen mit eigenem Worktree und PR. Ein Koordinator startet sie und gibt Folgetickets erst frei, wenn ihre Blocker gemergt sind. Jede Sitzung prüft vor dem Merge, ob die Basis Vorfahr ihres Kopfs ist, und holt sonst die Basis per Merge nach. Gemeinsame Akten wie die Karte pflegt nur der Koordinator. Ein Bündel läuft weiterhin nicht als Kind im Parallelmodus von `implement-spec`.
- **Nachtrag 19.12.2026, Issue-Abschluss.** Beim Merge in eine vom Standardbranch abweichende Basis blieben die zugehörigen Issues offen. Das Mandat schloss Issues aus, kein PR verwies auf sein Issue, und GitHub schließt verknüpfte Issues nur beim Merge in den Standardbranch. Der PR-Text nennt deshalb je geliefertem Issue `Closes #<Nummer>`. Nennt das Mandat den Issue-Abschluss, schließt die liefernde Rolle nach dem bestätigten Merge jedes dieser Issues ohne Marker, Bindung, Vormerkung oder Abnahmeakte selbst, wenn die Basis nicht der Standardbranch ist. Gebundene Issues gehen über den Exportweg `schliessen` an den Betreiber. Der Kommentar nennt PR, Merge-Commit, Basis und offene Restpunkte. Ein Ticket mit offenem Pflichtkriterium bleibt `claimed`, sein Issue bleibt offen. Anlegen, Labels und andere Änderungen an Issues bleiben ausgeschlossen.

## Warum

Eine Schlussprüfung und ein Runner-Lauf je Bündel statt je Ticket sparen Runden. Das gemeinsame Inventar deckt die Querwirkungen, die getrennte Tickets erst im Review zeigen. Das Mandat liegt im Projekt und ist datiert. So bleibt sichtbar, wer was erlaubt hat.

Grenze: Ein zu großes Bündel macht die Schlussprüfung breit und eine Abweichung teuer. Die Solution bestätigt nur fachlich Zusammengehöriges.

## Nachweis und Rückweg

Das Szenario `liefermandat` (Katalogpfad `setups/entwicklung/scenarios/liefermandat.toml`) prüft Bündel, roten Check, Freigabe und Merge.

Rückweg: `docs/agents/lieferung.md` im Projekt entfernen. Dann gilt 0005 wieder vollständig. Matt Pococks Originale bleiben unberührt.
