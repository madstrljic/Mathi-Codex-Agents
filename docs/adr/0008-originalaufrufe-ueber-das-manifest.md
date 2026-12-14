# 0008 Originale werden über das Manifest aufgelöst

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag.

## Herkunft

- Pin: Originale rufen einander mit „call the Skill tool with …“ und nennen den Skillnamen in Anführungszeichen oder Backticks. 16 der 27 dokumentierten Skills tragen `disable-model-invocation: true` und sind nur vom Nutzer auslösbar.
- Pin: `scripts/link-skills.sh` verlinkt die Skills nach `~/.claude/skills` und `~/.agents/skills`.
- Katalog: Skills werden per Markdown-Link im `## Ablauf` übergeben, das Manifest wählt jedes Ziel.

## Entscheidung

Ein Manifest wählt Originale im Feld `upstream` als Pfade der Form `upstream/<quelle>/…/SKILL.md`. Lokale Rollen und Skills verlinken sie im `## Ablauf` wie jeden anderen Skill. Der Katalogcheck verlangt für jedes verlinkte Original den Eintrag im Manifest.

Nennt ein gewähltes Original in einem Satz mit „Skill tool“ den Namen eines anderen Skills der Quelle, muss auch dieser im Manifest stehen oder als `ersetzt` zugeordnet sein. So bringt `grill-with-docs` `grilling` und `domain-modeling` mit.

`setups/entwicklung/knowledge/originale.md` legt die Auflösung zur Laufzeit fest.

- Ein Aufruf des „Skill tool“ oder ein Slash-Befehl mit einem Skillnamen bedeutet: Öffne die `SKILL.md` dieses Namens aus `upstream` im aktiven Manifest.
- Ein ersetztes Original führt zum lokalen Baustein aus der Zuordnung.
- Ein nutzerausgelöstes Original wird nur geöffnet, wenn der Nutzerauftrag seinen Zweig wählt.
- Verweise auf den Tracker führen zu `docs/agents/issue-tracker.md` im Projekt.

Skills werden nicht in `.claude/skills` oder `.agents/skills` kopiert oder verlinkt.

## Alternativen

- **Skills in die Skillordner der Werkzeuge verlinken.** Verworfen. Der Stand wäre je Rechner verschieden. Modellausgelöste Skills würden außerhalb des gewählten Zweigs laden. Ein Skill namens `code-review` kann mit einem eingebauten Befehl gleichen Namens kollidieren, wie `.out-of-scope/harness-name-collisions.md` am Pin festhält.
- **Aufrufe in den Originalen umschreiben.** Verworfen, siehe ADR 0002.

## Folgen

- Beide Einstiege lesen dieselben Dateien am selben Stand.
- Die Übernahme meldet gleichnamige Skillkopien in `.claude/skills` und `.agents/skills`. Weicht eine vom Pin ab, hält sie an.
- Die Erkennung der Aufrufe ist ein Textmuster. Ein Original, das einen Skill ohne „Skill tool“ aufruft, fällt nicht auf. Beim Pin-Wechsel prüft der Pfleger geänderte Originale deshalb auch von Hand.

## Nachtrag vom 10.12.2026: Ein Skillname, ein Weg

Korrektur im Nutzerauftrag. Anlass ist Befund 4 des Erstreviews in `docs/pocock-belege/katalogarchitektur.json`: `originale.md` erlaubte, einen nicht gewählten Skill über seinen `pfad` zu öffnen, der Projekteinstieg verbot es, und die Klassifikation hatte für einen genannten Skill keinen Ausgang. Der Nachtrag ersetzt oben den Satz zum nutzerausgelösten Original und in `originale.md` den Abschnitt „Originale außerhalb des Setups“.

- Jeder Name eines Skills der Quelle wird über `einsatz` in der Zuordnung aufgelöst, gleich ob ihn ein Original, ein Slash-Befehl oder der Nutzer nennt. `setup` (25) führt zur `SKILL.md` im Manifest an dem Ablaufschritt, der sie verlinkt. `ersetzt` (2) führt zum lokalen Baustein. `auf-auftrag` (13) ist kein Arbeitsweg.
- Das Manifest ist die Auswahlgrenze. Ein Extra wird durch eine Katalogänderung der Katalogpflege aktiviert: Eintrag unter `upstream`, Link an einem Ablaufschritt und `einsatz = "setup"`. Der Katalogcheck lässt Manifest und Zuordnung nur gemeinsam gelten. Das Projekt erhält die Aktivierung mit dem Katalogstand. Der Wert `auf-auftrag` bleibt und bedeutet jetzt: auf Auftrag aktivierbar.
- Ein genannter Skill wählt den Zweig, dessen Schritt ihn verlinkt, und ersetzt keine Voraussetzung. Die Rolle nennt die Einordnung, leitet nicht still um und lässt nichts still aus. Ein verlangtes Extra fällt in den Zweig `einrichten`. Die Klassifikation erhält keinen neuen Ausgang.

Verworfen sind zwei Varianten. Das Öffnen auf Zuruf mit dem Hinweis „nicht geprüft“ hebt die Auswahlgrenze auf, und kein Szenario deckt den Lauf. Ein eigener Ausgang für genannte Skills wäre ein elfter Weg neben den Zweigen.

Grenzen: Der Check prüft nicht, dass ein gewähltes Original an einem Ablaufschritt verlinkt ist. Das bleibt Regel in `originale.md`. „Einzeln brauchbar“ in ADR 0001 und „auf Auftrag nutzbar“ in ADR 0005 gelten in diesem Sinn. Beschlossen durch Fable im Nutzerauftrag. Ein Votum einer getrennten Architekturinstanz liegt nicht vor, ein Laufbeleg steht aus.
