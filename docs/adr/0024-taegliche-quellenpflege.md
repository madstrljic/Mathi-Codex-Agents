# 0024 · Täglicher Quellenvergleich und lokale Freigabe

Entschieden am 12. Dezember 2026. Ergänzt [0009](0009-pinwechsel-und-projektuebernahme-als-werkzeuge.md) und [0017](0017-entscheidungswege-und-quellenstand.md). Bei inkompatiblen Änderungen entscheidet das Projektteam über die Übernahme.

## Ausgangspunkt

Katalogbasis `0302698`. Die Quelle https://github.com/mattpocock/skills und ihr gebundener Stand `8497ce434abe59d36dc159ef47d46b4f84912c4f` bleiben bestehen. Diese Entscheidung führt eine Wartungsregel ein. Sie importiert keinen neuen Quellstand. Die Gliederung nach Einstieg, Geltungsbereich, Glossar, Beitragsweg, Änderungsverlauf und Skillanleitungen orientiert sich am [Originalrepository](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f). Unsere Texte und Prüfungen sind lokal entwickelt. Die Auswahl der bytegleichen Originale bleibt in `herkunft.toml` definiert.

## Wahl und Alternativen

Ein ungeprüftes Pluginupdate würde der Projektbindung vorgreifen. Ein bloßer Versionshinweis könnte unbemerkte Änderungen in Begleitdateien oder im Interviewvertrag übersehen. Eine manuelle Einzelprüfung ohne Zeitplan ließe Änderungen lange liegen. Wir wählen einen täglichen lesenden Vergleich mit anschließender Prüfung im getrennten Katalogklon. Maßgeblich sind Git-IDs und tatsächliche Folgen. Eine semantische Versionsnummer allein ersetzt diese Prüfung nicht.

## Zuständigkeiten und Grenzen

- Der [Repository-Pfleger](../../setups/repo-pflege/agents/repo-pfleger/AGENT.md) bindet den Lauf an den autorisierten Branch und den aktuellen Katalogcommit. Die [Architekturleitung](../architektur/katalog/README.md) beurteilt über die betroffenen Bereiche Q1–Q6. Der Szenario-Prüfer gibt eine unabhängige Bewertung.
- Der [Tageslauf](../../setups/repo-pflege/knowledge/quellenpflege.md) darf einen zweifelsfrei kompatiblen, vollständig geprüften Stand lokal committen und genau diesen Commit per Fast-Forward übernehmen. Das gilt nur für den beauftragten Dauerlauf. Der Einzelauftrag ohne Commitmandat oder Zielprojekt behält die Grenze aus [Quellenstand](../../setups/repo-pflege/scenarios/quellenstand.toml).
- Abweichende Lizenz, neue Rechte, unsichere Quelle, Wegfall oder neuer Vertrag stoppen vor dem Wechsel. Auch reiner Text kann eine neue Pflicht enthalten. Der Nutzer erhält Auswirkungen, Optionen und eine konkrete Frage. Die bisherige Bindung gilt bis zur ausdrücklichen Entscheidung weiter.
- Angebundene Softwareprojekte bleiben auf ihrer eigenen Version. Ein späterer Projektauftrag verwendet die freigegebene Katalog-ID und den lesenden Plan. Kein Push oder Zugriff auf fremde Projektdaten durch den Zeitplan.

## Nachfolge und Rückweg

Jeder tatsächliche Wechsel braucht einen eigenen ADR mit dem genauen Quellvergleich, Begründung und Folgeverweisen. Änderungen an der lokalen Auslegung brauchen dieselbe Nachvollziehbarkeit. [Verlauf](../../CHANGELOG.md) und Prüfung der Einführung (im lokalen Prüfarchiv) ergänzen den Bestand. Die Einträge der Laufhistorie der Automation sind Betriebsprotokolle. Im Git-Verlauf stehen Entscheidungen und neue Stände. Bei einem Fehler den Tageslauf anhalten, den betroffenen Commit und eventuelle Folgeänderungen prüfen und eine Rücknahme als eigenen geprüften Commit mit neuer Entscheidung durchführen. Keine Umschreibung der Historie.
