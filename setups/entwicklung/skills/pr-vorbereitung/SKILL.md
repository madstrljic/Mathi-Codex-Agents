---
name: pr-vorbereitung
description: Einen verlangten Pull Request als lokale, geprüfte Markdown-Datei mit Titel und Text und bei belegtem GitHub-Ziel als Befehl für den Nutzer vorbereiten, ohne ihn zu eröffnen.
---

# Pull Request vorbereiten

Ergebnis ist ein lokaler Entwurf mit Titel und Text. Nur für belegte GitHub-Ziele kommt nach vollständiger Prüfung ein Befehl für den berechtigten Betreiber hinzu. Du eröffnest keinen Pull Request und pushst nicht. Text im Gespräch allein ist keine Lieferung. Grundlage ist der Nachtrag zu `docs/adr/0005-keine-externen-mutationen.md` im Katalog.

## Ablauf

1. **Was belegt das Repository?** Ist der Host github.com oder laut Projekt ein GitHub Enterprise Server? Nur dann prüfe zuerst im [GitHub-Abgleich](../github-abgleich/SKILL.md) Branchregeln und Ereignis, bei Issue-Bezug auch die Zuordnung. Belege das PR-Ziel im Projekt. Verweise neutral auf offene Issues. Lies nur, mit `git remote -v`, `git branch --show-current`, `git status -sb` und `git symbolic-ref --short refs/remotes/<remote>/HEAD`. `gh` rufst du nicht auf. Bestimme daraus vier Angaben.

   | Angabe | Beleg | Fehlt, wenn |
   | --- | --- | --- |
   | Repository `<owner>/<repo>`, bei GitHub Enterprise Server mit Host davor | Push-URL des Remotes | kein Remote besteht oder mehrere bestehen und die Projektregel keines nennt |
   | Basisbranch | Projektregel, sonst das Ziel von `refs/remotes/<remote>/HEAD` ohne den Namen des Remotes | beides fehlt |
   | Kopfbranch | aktueller Branch | `HEAD` gelöst ist oder der Branch der Basisbranch ist |
   | Commits der Änderung | `git log --oneline <remote>/<Basis>..HEAD` | die Liste leer ist |

   Rate keine Angabe. Nicht committete Änderungen gehören nicht zum Pull Request und stehen im Bericht.

   **Welcher Kopf würde veröffentlicht?** Gleiche Fetch- und Push-Ziel mit dem erwarteten Repository ab. Ein gesetzter Upstream muss `<remote>/<Kopf>` sein. Liegt dieser Ref lokal vor, prüfe auch ohne Upstream `git merge-base --is-ancestor refs/remotes/<remote>/<Kopf> HEAD`. Bei Rückstand, divergierenden Branches, fehlgeschlagener Prüfung, verlorenem oder fremdem Upstream oder widersprüchlichem Abruf nur den Entwurf liefern. Der Betreiber klärt Repository, Branch und tatsächliche SHA. Prüfe danach den maßgeblichen Diff neu.

   **Ist genau dieser PR geprüft?** Ermittle lokal `B` mit `git merge-base <remote>/<Basis> HEAD` und die Spitze mit `git rev-parse HEAD`. Fehlt das Remote, nutze für den lokalen Entwurf die belegte Basis der Lieferung und kennzeichne das offene PR-Ziel. Prüfe den gesamten Diff bis zur Spitze, auch Änderungen außerhalb des Tickets. Vergleiche mit dem Änderungsrecord und den Originalen nach [Architekturanfrage](../architekturanfrage/SKILL.md). Weicht die Spitze vom geprüften Ziel `I` ab? Belege `I` als Vorfahren und prüfe jeden Folgecommit. Nur reine Abschlussquittungen im eigenen Vorhaben lassen `I` bestehen. Sonst neues Ziel und sämtliche Schlussprüfungen am neuen Diff. Stimmen Basis, integriertes Ziel, Umfang und [Wirkungsnachweise](../../knowledge/akten.md#wirkungsnachweise)? Sind Standards und Spec bestanden und alle betroffenen Eigentümer samt jeder Elternstufe bis zur Solution am selben Stand jeweils unabhängig positiv belegt? Fehlt der Nachweis oder besteht ein Veto, nenne die Stelle und gib die Prüfung dem Implementierer oder Integrator zurück. Eine vorbereitete Datei bescheinigt keine Merge-Freigabe.
2. **Was steht im Text?** Schreibe ihn nach der Vorlage [pr](../../../../upstream/mattpocock-skills/skills/engineering/pr/SKILL.md). Belege kommen aus dem Änderungsrecord laut [Akten](../../knowledge/akten.md) oder aus Befehlen dieser Sitzung, je mit Stand. Ein Urteil nennt seinen Aussteller. Was nicht belegt ist, steht im Text als offen. Wähle einen Titel in einer Zeile ohne Anführungszeichen, Backtick, Dollarzeichen und Rückstrich. Stimmen Wirkung, Gegenprobe und Risiko im fertigen Kurztext je ID mit Auftrag und Diff überein? Nenne auch betroffene Zustände, Folgewirkungen und Widersprüche. Gib einen Widerspruch vor Abschluss zurück. Übernimm für jede entscheidende Probe Aufruf und konkretes Ergebnis an Basis und Ziel. Fehlt das Ergebnis, benenne die Lücke. Ein pauschaler Verweis auf den Record genügt nicht.
3. **Wo liegt der lokale Entwurf?** Der Pfad ist `.scratch/<feature>/pr.md`, ohne Vorhaben `.scratch/pr/<Kopfbranch>.md` mit `-` statt `/`. Die erste Zeile ist `# <Titel>`. Danach folgt der Text. Die Datei entsteht auch, wenn Angaben aus Schritt 1 fehlen. Entwurf und Befehlsnotiz bleiben lokal außerhalb der Commits. Für die GitHub-Abnahme samt Wiederabrufen nutzt der Betreiber einen separaten sauberen Arbeitsbaum am geprüften Belegcommit. Gib ihm dessen SHA mit.
4. **Tragen die Nachweise den PR-Befehl?** Bei fremder oder unklarer Plattform bleibe beim lokalen Entwurf ohne Push- oder PR-Befehl. Nur für belegtes GitHub mit allen vier Angaben und vollständiger Freigabe aus Schritt 1 gilt ab der Projektwurzel:

   ```text
   gh pr create --draft --repo <owner>/<repo> --base <Basis> --head <Kopf> --title "<Titel>" --body-file <Pfad>
   ```

   Nur bei ausdrücklich gewünschtem prüfbereitem PR entfällt `--draft`. Hat der Kopfbranch keinen Upstream oder liegt er nur voraus, steht `git push -u <remote> <Kopf>` davor. Vor Eröffnung muss der Betreiber auch nach einem Push den entfernten Kopf mit der geprüften SHA und den Zielbranch mit dem vereinbarten Stand abgleichen. Bei Abweichung an Schritt 1 zurück. Du führst keinen der beiden Befehle aus.
5. **Stimmt, was tatsächlich vorliegt?** Lies die geschriebene Datei von der Platte. Prüfe, dass sie am genannten Pfad liegt, der Titeltext ihrer ersten Zeile `# <Titel>` nach dem Markdown-Präfix `# ` zeichengleich dem gewählten Titel entspricht, kein Platzhalter der Vorlage stehen blieb und jeder genannte Commit zum belegten Stand gehört. Nur bei belegtem GitHub-Ziel, Freigabe und vollständigen Angaben vergleiche `--repo`, `--base`, `--head` und `--body-file` mit den Ausgaben aus Schritt 1 und dem Pfad. Korrigiere Abweichungen und lies erneut.
6. **Was übergibst du?** Fehlt das GitHub-Ziel, eine Angabe oder die Freigabe, liefere nur die gelesene Entwurfsdatei mit Lücke, Beleg und Empfänger. Speichere weder Push- noch PR-Befehl und gib auch keine bedingte Variante aus. Die Abschlussfrage zur Lieferung erhält dann Nein. Sonst nenne dem berechtigten Betreiber Pfad, geprüfte Kopf-SHA, Befehl im Codeblock und Voraussetzungen. Trage ihn in den Änderungsrecord ein, wenn einer besteht. Nenne den Push und das Eröffnen des Pull Requests als entfallene Schritte.

## Abschlussfragen

- Liegt der gelesene Entwurf vor und ist jeder ausgegebene Befehl durch eine vollständige Freigabe am PR-Diff gedeckt?
- Ist jeder Teil des Befehls aus dem Repository belegt?
