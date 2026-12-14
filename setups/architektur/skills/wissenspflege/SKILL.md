---
name: wissenspflege
description: Beschlüsse, Ist-Befunde und Nachfolge im Bereichsarchiv versionieren.
---

# Wissen pflegen

## Ablauf

Beantworte jede Arbeitsfrage einzeln mit Beleg oder Lücke.

1. **Was löst Pflege aus?** Nutze Beschluss, Recherchebefund, Diff, Vertrags- oder Bibliothekswechsel, Rückbau, Umzug oder Widerspruch. Lies Karte, Eigentümerakte und zuletzt gültigen Beschluss. Vergleiche letzten Prüfstand und Ziel über Pfade, IDs, Verträge und Aufrufer. Adressiere ungeklärte Stände.
2. **Was gilt beim Eigentümer?** Pflege betroffene Kriterien, Links und Beschlüsse nach [Archivkonvention](../../knowledge/archiv.md). Wunsch bleibt Vorschlag. Autorisiertes Soll erhält stabile ID und Originalauftrag, auch bei offenem Ist. Belege je Produktwirkung und technischer Ausgestaltung Originalentscheid und Zuständigkeit. Führe Ist als bestätigt, abweichend oder offen am tatsächlichen Stand. Verlinke [Recherchebefunde](../../knowledge/rechercheakte.md) mit ihrer Geltung und abgelösten Aussagen. Ältere Belege behalten ihre Revision. Prüfe den [Wirkungsindex](../../knowledge/wirkung.md) in beide Richtungen. Aktualisiere fachliche Bindungen samt Nachfolge und leite Codekanten neu ab. Bei [geteilten Zuständen](../../knowledge/zustandswirkung.md) pflege Eigentümer und Rollen je ID. Belege jeden Wegfall am bisherigen Stand. Ändern sich Suchbegriffe, Code oder Belegort? Prüfe [Bindungen](../../knowledge/suche.md) am neuen Stand. Erneuere einen Fingerabdruck erst nach Abgleich der alten Zusage mit Diff, Eigentümer und Probe.

Verlinke in der Zielakte dauerhaft verfügbare und am Bezugsstand auflösbare Primärquellen. Prüfe neue Verweise vom jeweiligen Eigentümerordner aus. Erfasse nur im Laufwerkzeug zugängliche Fundstellen mit Herkunft und Stand. Ist ein dauerhafter Originalpfad offen, kennzeichne den Beleg entsprechend und gib die belegte Aussage und die Ablageaufgabe an den zuständigen Eigentümer zurück.

Für lokale Inline-Dateilinks kannst du den [Verweisprüfer](scripts/pruefe_verweise.py) im Zielprojekt mit `python <Skript> --rev <Commit> architektur` ausführen. Für vorgemerkte Änderungen verwende `--index`. Prüfe offene Ziele nach der Korrektur erneut.

3. **Bleibt die Geschichte auffindbar?** Öffne bei Umzug, Teilung, Zusammenführung, Ersatz oder Rückbau alte und neue Links ab Karte. Prüfe ID, Zielrevision, Verbraucher und frühere Belege. Bestätige je fortgeltendem Kriterium genau einen aktiven Pflegeeigentümer mit Originalquelle und aktuellem Nachweis. Wiederhole den Fehlerfall nach eigener Korrektur.
4. **Wer übernimmt den Eintrag?** Versioniere mit der Änderung. Gib lesend an den Eigentümer, bei fremdem Commit an den Implementierer. Liefere Pfade, Eintrag, Produktstand, Belege, Lücken und Rückweg. Führe eine offene Übergabe bis zur Rückmeldung als ausstehend. Ein vor Vollzug ausdrücklich zurückgenommener Vorschlag gilt als zurückgezogen; die bisherige Zuständigkeit bleibt. Bei Widerruf nach wirksamer Übergabe bestimmen tatsächlicher Stand und Originalentscheid die weitere Zuständigkeit, ohne automatische Rückübertragung. Empfänger und Belege samt Vorgeschichte bleiben erhalten.

Bei widerrufener Zuständigkeit geht der Rückweg nachweisbar an den abgebenden und den vorgesehenen übernehmenden Bereich sowie an betroffene Verbraucher; ihre Quittung ist keine neue Entscheidung. Reine Beratung oder Pflege ohne Produktlieferung behält den normalen Rückweg an den Auftraggeber. Bei jeder Softwarelieferung, seriell wie parallel, gilt zusätzlich: Jeder betroffene Eigentümer pflegt geänderte fachliche Produkt- und Archiveigenschaften versioniert vor dem eingefrorenen Ziel `I` oder bestätigt die unveränderte Gültigkeit. Offene Pflege sperrt `I`; am Ziel wird nur noch beurteilt. Den gemeinsamen Rückweg verantwortet seriell der zuständige Implementierer, nur bei ausdrücklich paralleler Zuweisung gleichzeitig laufender Zweige der Integrator. Nur für Lieferungen mit Entwicklungssetup gelten zusätzlich dessen Aktenregeln in `setups/entwicklung/knowledge/akten.md`.

- **Eigener Eintrag:** Als fachlicher Eigentümer pflegst du Soll und Ist direkt am vorgesehenen Zielstand und gibst den Eintrag zum Commit an den zuständigen Implementierer, im Parallelfall an den Integrator des Zusammenführungstickets. Verlinke den Originalauftrag. Bei aktivem Entwicklungssetup ist das das Ticket, im Parallelfall das Zusammenführungsticket. Fremdes Produktwissen geht lesend an dessen Eigentümer. Parallele Implementierer schreiben kein Archiv.
- **Abstimmung:** Berührt der Eintrag fremde Kriterien, pflegt oder bestätigt sie deren Eigentümer. Einen Grenzkonflikt entscheidet der gemeinsame Elternbereich, eine Produktwirkung der Nutzer. Trage den Originalentscheid ein. Eine ausstehende Annahme zählt als fehlend, `I` bleibt offen.
- **Ist:** Führe es am Stand vor den Schlussvoten. Ein Praxisbeleg stützt nur das Ist, nie die Autorisierung des Solls.
- **Nach `I`:** Kein Archiveintrag. Das Ergebnis der Schlussvoten steht mit ID und `I` am vereinbarten lesbaren Projektort. Mit Entwicklungssetup gilt dafür `.scratch/<feature>/`. Jede fachliche Änderung verlangt ein neues Ziel und sämtliche fälligen Voten am neuen Diff, mit Entwicklungssetup alle drei. Frühere Voten, abgelöste Aussagen und abgelehnte Kandidaten bleiben unverändert an ihrer Revision verlinkt.

## Abschlussfragen

- Kann eine spätere Sitzung die gültige Aussage und ihre Vorgeschichte beim Eigentümer wiederfinden?
- Liegt bei jeder Softwarelieferung jeder Eintrag angenommen oder als unverändert gültig bestätigt im Diff vor `I`, und bleiben Archiv und Auftragsakte danach ohne fachliche Änderung, neues Kriterium oder vorgetäuschte neue Stimme?
