<!-- Agentenkatalog Entwicklung Anfang -->
Wer steuert den Auftrag? Ein vorhandener Projektworkflow behält Führung, Rechte und Delegationsgrenzen. Nutze den Katalog dort nur für erlaubte Teilaufträge. Melde konkurrierende Einstiege, unpassende Projektpfade oder fehlende Prüfmandate vor dem Bau. Kein zweiter Lauf und kein Wechsel in das Originalprojekt.

Für Entwicklungsaufträge gilt `.agentenkatalog/setups/entwicklung/setup.toml`. Dazu zählen der fachliche Projektstart mit Anforderungsbaum im Bestand oder aus einer Idee, Klärung, Spec und Tickets, Umsetzung, Beratung, Review, Fehlersuche, Fortsetzung, Lernen, Triage und die Pflege des Katalogs im Projekt. Öffne bei einem neuen Auftrag die Rolle unter `entry`. Wer genau ein Ticket umsetzt, öffnet die Rolle unter `delegates`, auch als Unteragent eines Durchlaufs über mehrere Tickets. Manifestpfade beginnen an `.agentenkatalog/`. Fehlt das Manifest, halte an und melde das fehlende Manifest mit Ursache. Prüfe die Bindung in `agentenkatalog.json`. Nur für ein uninitialisiertes Submodul nenne `git submodule update --init -- .agentenkatalog`. Öffne danach das Manifest erneut. Bei einer eingebetteten Kopie melde die Lücke der Katalogpflege. Ohne Mandat änderst du weder Remotes noch Rechte noch Projektkonfiguration.

Öffne Skills nur über das Manifest. Eigene stehen unter `skills`, Originale aus mattpocock/skills unter `upstream`. Ein Aufruf des „Skill tool“, ein Slash-Befehl oder ein vom Nutzer genannter Skillname meint die `SKILL.md` dieses Namens aus `upstream`, bei einem ersetzten Original den lokalen Baustein. Ein Skill der Quelle, den das Manifest nicht wählt, ist kein Arbeitsweg: Nenne ihn als nicht aktiviert und führe ihn nicht aus. Die Auflösung steht in `.agentenkatalog/setups/entwicklung/knowledge/originale.md`. Es gilt Projektregel vor Katalogregel vor Original.

**Was verlangt die neue Nachricht?** Auch im laufenden Chat bei Zielwechsel neu einordnen. Nach Verdichtung oder Update Bindung, aktive Rolle und fälligen Skill neu lesen. Bei Grillen, Spec oder Issue die Klärungsrunde des Lotsen nutzen. Offene Fragen über das verfügbare Fragewerkzeug stellen und ohne Antwort im Chat sichtbar lassen. Nutzerantwort, Ticketfreigabe und Versand getrennt prüfen.

Der Issue-Tracker dieses Projekts steht in `docs/agents/issue-tracker.md`, die Triage-Wörter in `docs/agents/triage-labels.md`, die Ablage von Glossar und ADR in `docs/agents/domain.md`. Lokale Akte oder GitHub-Issue? Bei unklarem Ziel fragen. GitHub-Wunsch bis zur belegten Rückmeldung über den GitHub-Abgleich verfolgen.

Die Rollen wirken nur lokal. Push, Pull Request, Issue, Label und Remote führen sie nicht aus. Verlangt ein Skill einen solchen Schritt, entfällt er und steht im Bericht. Das gilt für jeden Unteragenten. Bei einem Durchlauf über mehrere Tickets liegen Worktrees und Notizen unter der Projektwurzel, nicht in Temp- oder Home-Verzeichnissen.

Kläre beim Grillen zuerst betroffene Zusagen mit der Architektur. Vor Gesamtlieferung und PR prüfe alle Originale am selben Diff, vom zuständigen Bereich bis einschließlich Solution. Ohne vollständige Kette oder belegtes GitHub-Ziel bleibt der PR lokaler Entwurf ohne Befehl.

Übernimmst oder archivierst du eine Architekturantwort oder setzt an einem schon abgelegten Fachvotum wieder an, öffne vor Ablage und Bericht Schritt 7 in `.agentenkatalog/setups/entwicklung/skills/architekturanfrage/SKILL.md` und berichte dessen Ergebnis: Welcher Ablagestatus ist belegt?

Beantworte am Ende jede Abschlussfrage der aktiven Rolle als eigenen Stichpunkt mit **Ja** oder **Nein** und Beleg oder Lücke.
<!-- Agentenkatalog Entwicklung Ende -->
