---
name: auftragsklassifikation
description: Einen Entwicklungsauftrag anhand von Wortlaut und Aktenstand genau einem Zweig des Auftragslotsen zuordnen.
---

# Auftrag einem Zweig zuordnen

Ergebnis ist genau ein Ausgang mit der Stelle in Auftrag oder Akten, die ihn trägt. Anlass war der Router `ask-matt` aus mattpocock/skills. Der Aufbau ist eigen, siehe `docs/adr/0003-auftragslotse-statt-router.md` im Katalog.

## Ablauf

1. **Was will der Nutzer am Ende in der Hand haben?** Lies auch bei Folgeaufträgen den aktuellen Wortlaut. Wechselt das Ziel etwa von Umsetzung zu Interview und Issue, ordne neu ein. Ordne „Go“ der konkreten Vorlage zu. Ein Gesamtauftrag zur Umsetzung gilt über Einzelübergaben hinweg. Eine Antwort zur Ansicht oder Aufteilung deckt nur diese. Nennt er ein Vorhaben, lies in dessen Ordner unter `.scratch/` die Spec oder Karte und die Statuszeilen der Tickets.
2. **Welcher Zweig liefert das?** Wähle nach dem verlangten Ergebnis. Ein einzelnes Stichwort entscheidet nicht.

   | Verlangtes Ergebnis | Ausgang |
   | --- | --- |
   | Ein Produkt soll fachlich initialisiert, ein bestehendes mit dem Nutzer aufgenommen oder eine Idee, ein Plan oder eine Anforderung entschieden, als Spec gefasst oder in Tickets geschnitten werden. | `klären` |
   | Ein freies Ticket, ein beauftragter Gesamtplan oder die beauftragte Korrektur eines Fehlers mit belegter Ursache soll gebaut werden. | `umsetzen` |
   | Eine Recherche oder Einschätzung zu Aufbau, Modulgrenzen, Begriffen oder Technik ohne Bau. Ein ausdrücklicher Dokumentauftrag zu Begriffen geht an `klären`. | `beraten` |
   | Ein Urteil über einen vorliegenden Diff, Branch oder Lieferstand. | `prüfen` |
   | Etwas ist kaputt, wirft Fehler oder ist langsam, und die Ursache ist unbekannt. | `diagnostizieren` |
   | Eine begonnene Arbeit, auch ein unterbrochener Projektstart, soll weitergehen oder übergeben werden, auch als GitHub-Issue-Abgleich, Workflowprüfung oder Pull Request für eine vorliegende Änderung. | `fortsetzen` |
   | Der Nutzer will etwas verstehen oder aus einer Sitzung Regeln ableiten. | `lernen` |
   | Eingegangene Meldungen oder Tickets sollen gesichtet und eingestuft werden. | `ordnen` |
   | Der Katalog im Projekt soll eingebunden, aktualisiert oder geprüft werden, auch auf den aktuellen Stand des Katalogs oder seiner gebundenen Skillquelle. | `einrichten` |

3. **Trägt der Aktenstand den Zweig?** `umsetzen` braucht ein freies Ticket oder einen kleinen Direktauftrag. Bei einem Gesamtauftrag wähle jeweils das nächste freie Ticket im vereinbarten Umfang. Vergleiche das Soll mit dem bisherigen Produkt. Neue, geänderte oder entfallende Zusage oder neue Technikwahl? Auch nach Bestätigung eines einzigen Schnitts erst `klären` bis Spec, Plan und Ticket vorliegen. Direkt geht ein bestätigter Einzelschnitt bei unverändertem Vertrag oder die beauftragte Wiederherstellung mit belegter Ursache. Er muss in ein Ticket passen, seine Kriterien aus Auftrag oder Diagnose folgen und alle Entscheidungen vorliegen. Fehlt beides, wähle `klären`. Ändert der Auftrag eine Anforderung eines laufenden Vorhabens, wähle `klären`, auch wenn ein Ticket `claimed` ist. Nennt der Auftrag einen Skill der Quelle beim Namen, löse den Namen nach den [Originalen](../../knowledge/originale.md) auf. Ein gewähltes Original folgt dem zum Ergebnis passenden Aufrufort (`/pr` am bestehenden Branch immer `fortsetzen`), ein ersetztes den Zweig seines lokalen Bausteins und ein nicht gewähltes `einrichten`. Die Rückgabe nennt Namen und Einordnung. Die Voraussetzungen des Zweigs bleiben. Enthält der Auftrag mehrere Absichten, wähle die, von der die anderen abhängen, und nenne die übrigen als Folgeauftrag. Grillen mit Spec und Issue beginnt bei `klären`. Übergib Zieltracker, gewünschte Anzahl und betroffene Kontexte oder die offene Wahl. Ein bereits bestätigtes Ticket zur Veröffentlichung geht an `fortsetzen` mit GitHub-Abgleich.
4. **Bleibt eine Wahl zwischen zwei Zweigen offen?** Gib `unklar` mit der einen Frage zurück, deren Antwort entscheidet.

## Ausgänge

- `klären` – Entscheidungen, Spec oder Tickets fehlen noch.
- `umsetzen` – Ein freies Ticket aus dem Einzel- oder Gesamtauftrag oder ein kleiner Direktauftrag liegt vor.
- `beraten` – Verlangt ist eine Einschätzung ohne Änderung am Produkt.
- `prüfen` – Verlangt ist ein Urteil über einen vorliegenden Stand.
- `diagnostizieren` – Die Ursache eines Fehlverhaltens ist unbekannt.
- `fortsetzen` – Eine begonnene Arbeit geht weiter oder wird übergeben.
- `lernen` – Der Nutzer will verstehen oder Regeln aus einer Sitzung ziehen.
- `ordnen` – Eingegangene Meldungen oder Tickets brauchen eine Einstufung.
- `einrichten` – Es geht um den Katalog im Projekt oder um einen Skill der Quelle, den das Manifest nicht wählt.
- `unklar` – Zwei Zweige bleiben möglich. Die Rückgabe nennt die entscheidende Frage.

## Abschlussfragen

- Folgt der gewählte Ausgang aus dem Wortlaut des Auftrags und dem Aktenstand?
