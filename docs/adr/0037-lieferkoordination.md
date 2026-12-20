# 0037 · Lieferkoordination über mehrere Arbeitskopien

20. Dezember 2026 · Ergänzt [0036](0036-lieferung-mit-mandat.md) für Entwicklung und Architektur. Betrifft E5. Der Auftrag umfasst die Rückführung der fünf Erfahrungen aus der Übergabe von Claude Code an Codex.

## Entscheidung

Der Lotse prüft die [Lieferkoordination](../../shared/knowledge/lieferkoordination.md) vor dem Start und nach jedem Merge. Die Ausführung verwendet die freigegebene Zielbasis und die dortige Branchregel. Die Koordination darf bereits autorisierte unabhängige Bündel ohne erneute Rückfrage starten. Das Mandat bleibt beim Zielprojekt. Bei gemeinsamem Vertrag oder fehlender Produktentscheidung entscheidet der zuständige Bereich über den weiteren Weg.

Der [Basisvergleich](../../shared/tools/basisvergleich.py) prüft in einem vertrauten Git-Repository die gemeinsame Basis, Pfadüberschneidungen und den binären Beitrag am simulierten Merge. Der Vergleich schreibt Git-Objekte, bewegt keine Branches und erteilt keine Freigabe. Gemeinsame Auswirkungen können auch bei getrennten Pfaden vorliegen. **Wann ist eine Ausnahme zu 0036 zulässig?** Normalerweise muss die aktuelle Basis Vorfahr des Kopfs sein. Einen unveränderten Kopf bei fortgeschrittener Basis erlauben wir ausschließlich bei ausdrücklichem Projektmandat, passender Branchregel und bytegleichem Beitrag ohne gemeinsame Wirkung. Die unabhängige Prüfung und alle Pflichtläufe müssen für denselben Kopf den simulierten Integrationsbaum auf der neuen Basis abdecken. Fehlt ein Beleg, integriere die Basis und prüfe neu. Die Prüfung dieses Baums dient als Vergleich für den späteren Merge. Vor dem Issue-Abschluss muss der tatsächliche Mergebaum damit übereinstimmen. Sonst bleibt der Vorgang bis zur erneuten Abnahme offen.

Eine reine Korrektur der Berichterstattung darf die unabhängige Prüfung auf den Folgediff begrenzen. Die früheren Voten bleiben am alten Stand. Alle Achsen müssen den neuen Kopf ausdrücklich abdecken. Eine Änderung der Zusage, des Codes, der Eigentümerakte oder der Prüfbasis erfordert die vollständige Prüfung.

## Wie bleibt der Abschluss kontrollierbar?

[GitHub dokumentiert die automatische Schließung](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) bei verknüpften Issues am Standardbranch (undatierte Referenz). Die Regel aus 0036 wird präzisiert. Verwende dort sowie bei gebundenen, unvollständigen oder nicht autorisierten Vorgängen neutrale Verweise. Prüfe auch Commits und vorhandene Verknüpfungen, bevor eine vorzeitige Schließung möglich ist. Ohne ausdrückliches Abschlussmandat bleibt der Schritt beim Betreiber.

## Alternativen und Folgen

Ein fester Branchname und ein fester Integrationsbranch würden die Struktur eines Projekts auf andere übertragen. Eine Vollprüfung nach jeder korrigierten Belegadresse wiederholt unveränderte Arbeit. Ein bloßer Hashvergleich übersieht veränderte Verbraucher. Die gewählte Aufteilung prüft technische Gleichheit und fachliche Wirkung getrennt.

## Prüfung und Rückweg

[Szenario](../../setups/entwicklung/scenarios/lieferkoordination.toml) und [Git-Gegenproben](../../tests/test_basisvergleich.py) prüfen die Grenze. Bei fehlender Git-Unterstützung bleibt der Vergleich offen. Dann gilt der vollständige Integrationsweg aus 0036. Jedes Projekt bindet einen geprüften Katalogcommit separat. Ein Revert des Einbettungscommits stellt den vorherigen Stand wieder her.
