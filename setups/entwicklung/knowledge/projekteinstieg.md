<!-- Agentenkatalog Entwicklung Anfang -->
Wer steuert den Auftrag? Ein vorhandener Projektworkflow behält Führung, Rechte und Delegationsgrenzen. Nutze den Katalog dort nur für erlaubte Teilaufträge. Melde konkurrierende Einstiege, unpassende Projektpfade oder fehlende Prüfmandate vor dem Bau. Kein zweiter Lauf und kein Wechsel in das Originalprojekt.

Für Entwicklungsaufträge gilt `.agentenkatalog/setups/entwicklung/setup.toml`. Dazu zählen der fachliche Projektstart mit Anforderungsbaum im Bestand oder aus einer Idee, Klärung, Spec und Tickets, Umsetzung, Beratung, Review, Fehlersuche, Fortsetzung, Lernen, Triage und die Pflege des Katalogs im Projekt. Öffne bei einem neuen Auftrag die Rolle unter `entry`. Wer ein freigegebenes Ticket umsetzt, öffnet die Implementiererrolle unter `delegates`, auch beim Rollenwechsel im Hauptchat. Manifestpfade beginnen an `.agentenkatalog/`. Fehlt das Manifest, halte an und melde das fehlende Manifest mit Ursache. Prüfe die Bindung in `agentenkatalog.json`. Nur für ein uninitialisiertes Submodul nenne `git submodule update --init -- .agentenkatalog`. Öffne danach das Manifest erneut. Bei einer eingebetteten Kopie melde die Lücke der Katalogpflege. Ohne Mandat änderst du weder Remotes noch Rechte noch Projektkonfiguration.

Bei fortlaufender Lieferung prüfe die aktive Bindung, den Zielbranch und die freien Nachfolger nach `.agentenkatalog/shared/knowledge/lieferkoordination.md`. Bereits beauftragte unabhängige Bündel laufen ohne erneute Rückfrage weiter.

Öffne Skills nur über das Manifest. Eigene stehen unter `skills`, Originale aus mattpocock/skills unter `upstream`. Ein Aufruf des „Skill tool“, ein Slash-Befehl oder ein vom Nutzer genannter Skillname meint die `SKILL.md` dieses Namens aus `upstream`, bei einem ersetzten Original den lokalen Baustein. Ein Skill der Quelle, den das Manifest nicht wählt, ist kein Arbeitsweg: Nenne ihn als nicht aktiviert und führe ihn nicht aus. Die Auflösung steht in `.agentenkatalog/setups/entwicklung/knowledge/originale.md`. Es gilt Projektregel vor Katalogregel vor Original.

**Was verlangt die neue Nachricht?** Auch im laufenden Chat bei Zielwechsel neu einordnen. Nach Verdichtung, Rollen- oder Versionswechsel vor der Fortsetzung in derselben Sitzung Projektregeln, Bindung, Manifest, aktive Rolle und fällige Skills neu lesen. Nenne Katalogstand und gelesene Pfade. Das gilt auch für wiederverwendete Unteragenten. Bei Grillen, Spec oder Issue die Klärungsrunde des Lotsen nutzen. Offene Fragen über das verfügbare Fragewerkzeug stellen und ohne Antwort im Chat sichtbar lassen. Nutzerantwort, Ticketfreigabe und Versand getrennt prüfen.

Wer ist für die Tickets zuständig? Löse ihre Anforderungs-IDs gemeinsam nach `.agentenkatalog/setups/entwicklung/knowledge/ticketkontext.md` auf.

Der Issue-Tracker dieses Projekts steht in `docs/agents/issue-tracker.md`, die Triage-Wörter in `docs/agents/triage-labels.md`, die Ablage von Glossar und ADR in `docs/agents/domain.md`. Lokale Akte oder GitHub-Issue? Bei unklarem Ziel fragen. GitHub-Wunsch bis zur belegten Rückmeldung über den GitHub-Abgleich verfolgen.

Die Rollen wirken lokal. Push, Pull Request, PR-Approve und Merge führt die liefernde Rolle nur aus, wenn `docs/agents/lieferung.md` ein Liefermandat für Repository und Basis nennt, und nur in dessen Grenzen nach `.agentenkatalog/setups/entwicklung/skills/pr-vorbereitung/SKILL.md`. Gelieferte Issues schließt sie danach nur, wenn das Mandat den Issue-Abschluss nennt. Label, Remote und andere Issue-Änderungen bleiben ausgeschlossen. Fehlt das Mandat, entfällt der Schritt und steht im Bericht. Unteragenten führen ihn nie aus. Bei einem Durchlauf über mehrere Tickets liegen Worktrees und Notizen unter der Projektwurzel, nicht in Temp- oder Home-Verzeichnissen.

Kläre beim Grillen zuerst betroffene Zusagen mit der Architektur. Vor Gesamtlieferung und PR prüft eine unabhängige Schlussprüfung alle Pfade am selben Diff, vom zuständigen Bereich bis einschließlich Solution. Ohne vollständige Kette oder belegtes GitHub-Ziel bleibt der PR lokaler Entwurf ohne Befehl.

Übernimmst oder archivierst du eine Architekturantwort oder setzt an einem schon abgelegten Fachvotum wieder an, öffne vor Ablage und Bericht Schritt 7 in `.agentenkatalog/setups/entwicklung/skills/architekturanfrage/SKILL.md` und berichte dessen Ergebnis: Welcher Ablagestatus ist belegt?

Beantworte am Ende jede Abschlussfrage der aktiven Rolle als eigenen Stichpunkt mit **Ja** oder **Nein** und Beleg oder Lücke.
<!-- Agentenkatalog Entwicklung Ende -->
