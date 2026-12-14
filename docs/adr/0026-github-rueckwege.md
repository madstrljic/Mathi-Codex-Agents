# 0026 · Geschützte Rückwege von der Übergabe bis zum Abschluss

12. Dezember 2026 · Ergänzt [0025](0025-github-anlage-vormerken.md). Ausgangsstand `63cf315`. Lokaler Vertrag des Setups `entwicklung`. Quelle und Originale von Matt Pocock bleiben unverändert.

## Was ging schief?

Ein veralteter Abruf nach Änderung oder Schließung lieferte denselben Schreibvorschlag erneut. Bereits bekannte Issue-Nummern ließen weitere Entwürfe trotz ungeklärter Vorleistungen zu. Ein eingerückter Teil einer Zusage fehlte im Export. Ein lokaler PR-Entwurf im Prüfbaum sperrte die Quittung. Ein positives Votum am lokalen Kopf konnte zu einem Befehl für einen anderen entfernten Kopf führen.

## Entscheidung

- **Wer darf weiterarbeiten?** Ein gemeinsamer Lesestand für Ticketprüfung und Export. Plan, Zuständigkeit, Blocker und überprüfbare Kriterien müssen zusammenpassen. Die Ticketführung trennt Erstübernahme, belegte Fortsetzung und Wartezustand.
- **Was darf der Betreiber senden?** Anlage, Änderung und Abschluss genau einmal vor dem Versand geschützt vormerken. Ein PATCH hält die bisherige Bindung und den Fingerabdruck des Auftrags fest. Erst die geprüfte Gegenlesung erlaubt den atomaren Wechsel der Quittung. Ungeklärte Bindungen sperren abhängige Entwürfe, unabhängige Arbeit bleibt möglich.
- **Welcher Stand trägt die Lieferung?** Den ursprünglichen Lieferdiff, alle geänderten Pfade bis zum Belegcommit und die unveränderten eigenen Originale auch bei späteren Abgleichen prüfen. Die lokale PR-Datei bleibt außerhalb dieses Prüfbaums. Der Betreiber bestätigt den entfernten Kopf, den vereinbarten Zielbranch, den integrierten Baum und die erforderlichen Läufe. Ein statischer Treffer belegt nur einen möglichen Auslöser.

Eine feste Wartezeit erkennt verlorene Antworten nicht. Eine pauschale Ausnahme für `.scratch` würde Änderungen am Vertrag verdecken. Eine dauerhafte Sperre des gesamten Produktbaums würde legitime Folgearbeit verhindern. Der Prüfer bleibt lokal und zustandslos. Eine ausgelassene Vormerkung oder einen unterdrückten Pflichtlauf kann er nicht selbst feststellen.

## Übernahme, Quellen und Prüfung

Den [Betreiberablauf](../../setups/entwicklung/knowledge/github.md) vor dem nächsten Versand umstellen. Vor einem Rückweg alle offenen Versuche klären und archivieren. Alte Werkzeuge verstehen PATCH-Vormerkungen nicht. Bereits unverändert bestätigte Abschlüsse mit vollständigen Belegen sind erneut prüfbar. Weder die Freigabe noch ein Update von Produktprojekten folgt aus einem Katalogcommit.

Die statische Prüfung orientiert sich an den undatierten GitHub.com-Referenzen zu [Diffs und Filtern](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#git-diff-comparisons), [Ereignissen und Ausführungskontext](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request_target) und [zulässigen Angaben an Workflow-Aufrufen](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations#supported-keywords-for-jobs-that-call-a-reusable-workflow), abgerufen am 12. Dezember 2026. Abweichende Serverstände gesondert klären.

Prüfauftrag (im lokalen Prüfarchiv) · [Abgleich](../../tests/test_github_abgleich.py) · [Git-Folge](../../tests/test_issuefolge.py) · [Lieferstand](../../tests/test_lieferstand.py) · [Auslöser](../../tests/test_workflowcheck.py) · [Szenario zur Schließung](../../setups/entwicklung/scenarios/github-schliessung.toml)
