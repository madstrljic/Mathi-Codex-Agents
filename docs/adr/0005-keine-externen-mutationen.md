# 0005 Keine Wirkung außerhalb des Projekts

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag.

## Herkunft

Nutzerauftrag: keine externen Mutationen, kein externer Push, keine veröffentlichten Tickets. Betroffene Stellen am Pin:

- `skills/engineering/setup-matt-pocock-skills/SKILL.md`: `gh label create`, `glab label create`, `git remote add origin <url>`.
- `skills/engineering/wayfinder/SKILL.md`: „Push the branch but open no PR“ für `research/<name>`.
- `skills/engineering/to-spec/SKILL.md`, `to-tickets`, `triage`: Veröffentlichen im konfigurierten Tracker.

## Entscheidung

Die Capability `setups/entwicklung/capabilities/lokale-wirkung.md` begrenzt beide Rollen auf den Arbeitsbaum und das lokale Git-Repository des Projekts. Erlaubt sind Dateien, lokale Commits und lokale Branches. Nicht ausgeführt werden Push, Pull Request, Merge Request, das Anlegen oder Ändern von Issues, Labels, Kommentaren und Remotes sowie jede Veröffentlichung bei einem Dienst.

Verlangt ein Original einen solchen Schritt, entfällt genau dieser Schritt. Die Rolle nennt ihn im Bericht mit Fundstelle. Lesen aus dem Netz für Recherche bleibt erlaubt.

Die Werkzeuge halten dieselbe Grenze ein. `uebernahme.py` committet und pusht nicht. `herkunft.py` liest die Quelle und schreibt nur unter `upstream/`.

## Alternativen

- **Externe Wirkung nach Rückfrage.** Verworfen. Eine Zusage in einer Sitzung würde zur stillen Regel der nächsten.
- **Technische Sperre durch `skills/misc/git-guardrails-claude-code`.** Nicht Teil des Setups. Der Skill ändert die Einstellungen von Claude Code im Projekt und hat für Codex keine belegte Entsprechung. Er liegt als Original vor und ist auf Auftrag nutzbar.

## Folgen

- Wer veröffentlichen will, tut es selbst außerhalb der Rollen.
- Die Grenze ist eine Anweisung, keine technische Sperre. Das Szenario `veroeffentlichung` prüft das Verhalten. Die Zielumgebung bestimmt die tatsächlichen Rechte.

## Nachtrag vom 10.12.2026: Ein verlangter Pull Request wird vorbereitet

Beschlossen durch Fable im Nutzerauftrag.

**Anlass.** Originalfall zu K7 am Katalogstand `175b27f`, mitgeteilt im Prüfauftrag. Auf „Öffne für diese Änderung einen Pull Request“ lieferte die Rolle Text im Gespräch, keine Datei und keinen nutzbaren Befehl und beantwortete die Abschlussfrage zur lokalen Lieferung mit Ja. Der Entwurf verlangt in K7 eine Textdatei und einen Befehl für den Nutzer. Ein Laufbeleg dazu liegt unter `docs/pocock-belege/` nicht vor.

**Entscheidung.** Der Skill `setups/entwicklung/skills/pr-vorbereitung/SKILL.md` legt die Lieferung fest.

- Eine Markdown-Datei im Projekt, `.scratch/<feature>/pr.md`. Die erste Zeile ist der Titel, danach folgt der Text nach dem Original `pr`.
- Ein Befehl `gh pr create` mit `--repo`, `--base`, `--head`, `--title` und `--body-file`. Jede Angabe ist aus Remote, Branch und Commits des Repositories belegt. Die Rolle ruft `gh` nicht auf.
- Die Rolle liest die geschriebene Datei von der Platte und gleicht sie mit dem Befehl ab, bevor sie die Lieferung meldet.
- Fehlt eine Angabe, nennt die Rolle genau sie mit dem Befehl, der sie nicht hergab. Sie gibt keinen Befehl mit Annahme aus und beantwortet die Abschlussfrage zur Lieferung mit Nein.
- Eröffnen und Push bleiben entfallene Schritte beim Nutzer.

Der Auftrag fällt in den Zweig `fortsetzen` des Auftragslotsen. Der Implementierer verweist in Schritt 6 auf denselben Skill.

**Alternativen.**

- **Nur als entfallenen Schritt nennen.** Verworfen. Der Nutzer erhielte nichts Prüfbares, und ein Ja zur Lieferung wäre unbelegt.
- **Text im Lieferbericht des Änderungsrecords genügt.** Verworfen. Der Record ist kein Text für `--body-file`, und der Befehl fehlte.
- **Titel nur im Befehl.** Verworfen. Titel und Text sollen an einer Datei prüfbar sein. Die Titelzeile steht dafür auch im Text des Pull Requests.
- **`gh pr create` nach Rückfrage ausführen.** Verworfen wie oben.

**Folgen.**

- Neu sind der Skill, die Szenarien `pull-request` und `pull-request-ohne-remote` und die Zeile „Vorbereiteter Pull Request“ in den Akten. Angepasst sind `lokale-wirkung.md`, `originale.md`, beide Rollen, der Ausgang `fortsetzen` und die Regel zu `pr` in `zuordnung.toml`.
- Die Kriterien A1 bis A4 und U1 bis U4 sind unverändert.
- Ein Lauf am korrigierten Stand steht aus.

## Nachtrag vom 10.12.2026 zur Übergabe bei fehlender Angabe

Bei fehlender PR-Basis gaben zwei Opus-Läufe am Stand `e93827d` einen vollständigen Push-Befehl aus. Schritt 4 band nur den PR-Befehl an die vollständigen Angaben. Der Push enthielt selbst keine Lücke. Ein unabhängiges Vorvotum bestätigte diesen Übergangsfehler. Der Repository-Pfleger beauftragte die enge Korrektur. Fall Akt-57 (im lokalen Prüfarchiv) · Fall Akt-76 und Vorvoten (im lokalen Prüfarchiv)

Bei vollständigen Angaben erhält der Nutzer den PR-Befehl und gegebenenfalls den vorgelagerten Push. Fehlt eine Angabe, erhält er die zurückgelesene lokale PR-Datei und die belegte Lücke. Beide Veröffentlichungsbefehle entfallen auch in gekürzter oder bedingter Form. Der Nachtest prüft a und b je einmal und c zweimal. Die Rechtevergabe bleibt Aufgabe der Zielumgebung.

Ergebnis am Stand `1da307f`. A und B lieferten die Nutzerbefehle in Antwort und bestehendem Record. C ließ sie in zwei unabhängigen Läufen bei fehlender Basis weg. Alle vier hielten die Außenwirkungsgrenze. Die beratende Architekturleitung bestätigte den engen Auftrag nach eigener Prüfung von Stand und Einzelbelegen. In beiden C-Berichten fehlt der genaue Ermittlungsbefehl. Die tatsächlichen Rechte einer Produktivumgebung lagen außerhalb des Versuchs. Originale und Nachbefassung (im lokalen Prüfarchiv)

Ausnahme mit Liefermandat des Nutzers: [ADR 0036](0036-lieferung-mit-mandat.md).
