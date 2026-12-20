# 0033 · Fachsitzungen pro Arbeitskopie und Mandat fortsetzen

17. Dezember 2026 · Entscheidung der Katalogpflege zum Nutzerauftrag aus dem Projektbetrieb. Gilt für Architektur und Entwicklung.

## Anlass und Entscheidung

Wiederholte Anfragen an denselben Bereich führten zu mehreren Fachinstanzen und erneutem Einlesen ganzer Akten. Wir führen die [Fachsitzung](../../shared/knowledge/fachsitzungen.md) über Ticketgrenzen fort. Die Projektkarte bestimmt die Zuständigkeit. Pro Fachmandat vermittelt die Leitung alle Anfragen an genau eine Instanz. Eigenständige Aufträge zur Implementierung und unabhängige Prüfmandate bleiben getrennt.

Der [lokale Index](../../shared/tools/fachsitzung.py) nutzt eine kurze SQLite-Transaktion im Git-Verzeichnis der Arbeitskopie. Der erste Aufrufer erhält die Reservierung. Ein zweiter wartet auf die Rückmeldung der Leitung. Erst der Laufzeitdienst kann eine Sitzung tatsächlich starten oder fortsetzen. Aufgabe und Kennung gemeinsam prüfen. Die Reservierung verfällt nie von selbst. Ein belegter Abbruch mit Archivübergabe ermöglicht einen Ersatz. Keine Plattformzugänge, Kundenantworten oder Sitzungsinhalte im Index.

Eine gemeinsame Datei im Produkt hätte lokale Kennungen zwischen Klonen verteilt. Eine Liste im laufenden Chat könnte nach Kontextverdichtung oder bei parallelem Start unvollständig sein. Der Index setzt Python mit SQLite und ein lokales Git-Verzeichnis voraus. Ohne schreibbaren Index führt eine einzelne Leitung das Startprotokoll. Kein automatischer Wechsel zu einer parallelen Zuordnung bei einem Werkzeugfehler.

## Nachweis und Rückweg

Die [Tests](../../tests/test_fachsitzung.py) prüfen Fortsetzung, konkurrierende Reservierungen, Archivübergabe und Isolation. Die Szenarien in [Architektur](../../setups/architektur/scenarios/fachsitzung.toml) und [Entwicklung](../../setups/entwicklung/scenarios/fachsitzung.toml) prüfen fachliche Rückwege und Unabhängigkeit. Ein Registertreffer sagt nichts über die Güte der Antwort. Messen lassen sich getrennt die tatsächlich bestätigten Starts, Übernahmen und Fortsetzungen. Ein Tokengewinn braucht einen eigenen Vergleich.

Bei Rückkehr zum Vorgänger offene Punkte und Zuordnungen zunächst im Archiv sichern. Die ältere Version kann den lokalen Index nicht auswerten. Matt Pococks Originale und externe Rechte bleiben unverändert.
