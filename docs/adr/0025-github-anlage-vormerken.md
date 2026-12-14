# 0025 · Ausstehende GitHub-Anlage festhalten

12. Dezember 2026 · ergänzt [0020](0020-github-abgleich.md) und erhält die [Grenze für externe Aktionen](0005-keine-externen-mutationen.md). Basis `db94d9fa0d66bf07d4b363c6b169221edaeef573`. Die Zuordnung zwischen lokalen Tickets und angelegten Issues muss nachprüfbar sein.

## Welcher Fehler trat auf?

Im autorisierten privaten Testrepository bestätigte GitHub Issue 1. Der unmittelbar anschließende Abruf enthielt es noch nicht. `github_abgleich.py` schlug deshalb erneut `anlegen` vor. Der Betreiber wartete und las erneut. Der zweite Abruf enthielt das Original. Es entstand kein Duplikat. Die Beobachtung belegt keine allgemeine Mindestwartezeit.

## Welche Regel gilt?

Die Projektführung hält außerhalb des Git-Baums pro Repository, Vorhaben und Ticket die [Vormerkung](../../setups/entwicklung/knowledge/github.md) fest. Vor der ersten Anlage muss der Betreiber den Entwurf atomar für genau einen Sender reservieren. Die bekannte Antwort ergänzt Nummer und ID. Bei ungewissem Ausgang, fehlendem Treffer oder Widerspruch bleibt die Anlage gesperrt. Erst ein kontrollierter Wiederabruf mit korrektem Marker, Inhalt und gegebenenfalls übereinstimmenden IDs erlaubt die Zuordnung. Ohne bestätigten Abschluss bleiben Nachfolger fachlich gesperrt.

Eine feste Pause verhindert keinen zweiten Versuch nach einer Unterbrechung. Ein gleicher Titel identifiziert kein Ticket. Das zustandslose Prüfwerkzeug hat keine verdeckte Datenbank und keine GitHub-Rechte. Es kann eine verlorene oder bewusst weggelassene Vormerkung nicht erkennen. Bei Verlust hält der Betreiber an und klärt den Vorgang anhand der Originale. Vor dem Einsatz müssen ältere Betreiberabläufe diesen Zustand unterstützen. Bereits bestätigte Bindungen bleiben lesbar.

## Lieferung und Rückweg

Die zuständige Entwicklung prüft weiterhin Zielbranch, Diff, alle Verbraucher, Voten und Laufbelege. Der Betreiber vergleicht den freigegebenen Baum mit dem Merge und liest den Abschluss neu ein. Im Labor erfolgte die Zuordnung über `Refs` und ein expliziter Abschluss nach Merge. Laut [GitHub-Dokumentation zur PR-Verknüpfung](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) werden Schließschlüssel im PR-Text nur beim Ziel Standardbranch ausgewertet. Das ist bei mehrstufigen Freigaben wesentlich. [Native Abhängigkeiten](https://docs.github.com/en/rest/issues/issue-dependencies) wurden zusätzlich zu Textreferenzen geprüft.

Der [Regressionstest](../../tests/test_github_abgleich.py) und der [Rollenfall](../../setups/entwicklung/scenarios/github-vormerkung.toml) sichern den Fehlerfall. Wiederholung mit bekanntem und unbekanntem Ausgang am ursprünglichen Listenstand. Bei Rücknahme zuerst neue Anlagen anhalten, alle offenen Versuche klären und erst dann eine frühere Katalogversion wählen. Kein automatischer Wechsel in Produktprojekten.
