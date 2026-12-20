# 0037 · Lieferkoordination über mehrere Arbeitskopien

20. Dezember 2026 · Ergänzt ADR 0036 „Gebündelte Lieferung als PR mit Liefermandat“ für Entwicklung und Architektur. Betrifft E5. Der Auftrag umfasst die Rückführung der fünf Erfahrungen aus der Übergabe von Claude Code an Codex.

## Entscheidung

Der Lotse prüft die [Lieferkoordination](../../shared/knowledge/lieferkoordination.md) vor dem Start und nach jedem Merge. Die Ausführung verwendet die freigegebene Zielbasis und die dortige Branchregel. Die Koordination darf bereits autorisierte unabhängige Bündel ohne erneute Rückfrage starten. Das Mandat bleibt beim Zielprojekt. Der zuständige Bereich klärt gemeinsame Wirkungen und den fachlichen Prüfweg. Über Produktzusagen entscheidet der Produktverantwortliche. Nur ausdrücklich delegierte, reversible Detailfragen darf die Koordination vorläufig entscheiden und mit Alternative festhalten. Ein Verzicht auf Rückfragen allein erteilt keine Vollmacht.

Der [Basisvergleich](../../shared/tools/basisvergleich.py) prüft in einem vertrauten Git-Repository die gemeinsame Basis, Pfadüberschneidungen und den binären Beitrag am simulierten Merge. Der Vergleich schreibt Git-Objekte, bewegt keine Branches und erteilt keine Freigabe. Gemeinsame Auswirkungen können auch bei getrennten Pfaden vorliegen. **Wann ist eine Ausnahme zu 0036 zulässig?** Normalerweise muss die aktuelle Basis Vorfahr des Kopfs sein. Einen unveränderten Kopf bei fortgeschrittener Basis erlauben wir ausschließlich bei ausdrücklichem Projektmandat, passender Branchregel und bytegleichem Beitrag ohne gemeinsame Wirkung. Die unabhängige Prüfung und alle Pflichtläufe müssen für denselben Kopf den simulierten Integrationsbaum auf der neuen Basis abdecken. Fehlt ein Beleg, integriere die Basis und prüfe neu. Die Prüfung dieses Baums dient als Vergleich für den späteren Merge. Vor dem Issue-Abschluss muss der tatsächliche Mergebaum damit übereinstimmen. Sonst bleibt der Vorgang bis zur erneuten Abnahme offen.

Eine reine Korrektur der Berichterstattung darf die unabhängige Prüfung auf den Folgediff begrenzen. Die früheren Voten bleiben am alten Stand. Alle Achsen müssen den neuen Kopf ausdrücklich abdecken. Eine Änderung der Zusage, des Codes, der Eigentümerakte oder der Prüfbasis erfordert die vollständige Prüfung.

## Wann reicht ein Auftrag für alle Tickets?

Der Gesamtauftrag zur Umsetzung gilt bis zur Erledigung, Einschränkung oder Aufhebung. „Go“ bezieht sich auf das konkret Vorgelegte. Die Zustimmung zu einer Ansicht, Aufteilung oder einzelnen Aufgabe gilt nur dafür. Die Koordination führt den Beleg in der bestehenden Planakte und prüft nach jedem Abschluss die nächsten Tickets. Die Nutzerentscheidung wird so von der technischen Startprüfung getrennt. Auch serielle Nachfolger und Korrekturen im selben Umfang brauchen keine erneute Beauftragung. Produktänderungen, Rechte, unabhängige Prüfung und Stopps bleiben separat zu klären. Das gilt auch nach einem Sitzungswechsel.

## Welche Sitzung darf liefern?

Getrennte Lieferungen nach ADR 0036 brauchen je einen eigenen Zielstand, Branch, Arbeitsbaum und geplanten PR. Die Koordination darf die lokale Arbeit an Untersitzungen vergeben. Deren Rückgabe an die mandatierte Hauptsitzung umfasst Kopf und Nachweise. Das verleiht ihnen keine externen Rechte. Das Zusammenführungsticket gilt für parallel erarbeitete Teilstände eines gemeinsamen Lieferstands.

## Wie bleibt der Abschluss kontrollierbar?

[GitHub dokumentiert die automatische Schließung](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) bei verknüpften Issues am Standardbranch (undatierte Referenz). Die Regel aus 0036 wird präzisiert. Verwende dort sowie bei gebundenen, unvollständigen oder nicht autorisierten Vorgängen neutrale Verweise. Prüfe auch Commits und vorhandene Verknüpfungen, bevor eine vorzeitige Schließung möglich ist. Ohne ausdrückliches Abschlussmandat bleibt der Schritt beim Betreiber.

## Alternativen und Folgen

Ein fester Branchname und ein fester Integrationsbranch würden die Struktur eines Projekts auf andere übertragen. Eine Vollprüfung nach jeder korrigierten Belegadresse wiederholt unveränderte Arbeit. Ein bloßer Hashvergleich übersieht veränderte Verbraucher. Die gewählte Aufteilung prüft technische Gleichheit und fachliche Wirkung getrennt.

## Wie erreicht das Verfahren weitere Projekte?

Die Paketprüfung belegt die Kopie. Ein vorhandener Wirkungsindex kann dennoch ältere oder neu hinzugekommene Dateien übersehen. Prüfe beim Projektupdate zuerst die bisherigen Zuordnungen mit `shared/skills/projektuebernahme/SKILL.md` aus dem vollständigen Katalog. Belege deren Korrektur vor der Änderung dieser Dateien und prüfe die neuen Pfade am Folgestand. Jedes Projekt behält seine eigenen Anforderungs-IDs. Bei getrennten Quellhistorien braucht der erste Wechsel die Objekte beider Katalogstände.

## Prüfung und Rückweg

Im vollständigen Katalog prüfen `setups/entwicklung/scenarios/lieferkoordination.toml` und `tests/test_basisvergleich.py` die Grenze. Das Laufzeitpaket enthält die Anleitung und das Werkzeug. Bei fehlender Git-Unterstützung bleibt der Vergleich offen. Dann gilt der vollständige Integrationsweg aus 0036. Jedes Projekt bindet einen geprüften Katalogcommit separat. Ein Revert des Einbettungscommits stellt den vorherigen Stand wieder her.
