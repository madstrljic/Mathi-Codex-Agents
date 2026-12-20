---
name: github-abgleich
description: Lokale Tickets mit GitHub-Issues und Projektworkflows abgleichen. Nur Entwürfe und belegte Rückwege liefern.
---

# GitHub abgleichen

Eingang sind Projektregeln, Auftrag, Ticketakte, Git-Stand und soweit vorhanden ein frischer Abruf. Nutze das [Format und die Werkzeuge](../../knowledge/github.md). Prüfe jede Frage einzeln. Gib je Ticket den nächsten zulässigen Schritt mit Empfänger zurück.

## Ablauf

1. **Wer führt?** Prüfe Projektrolle, Tracker, Vorlagen, Labels, Branch- und Freigaberegeln. Ist nur Zuarbeit erlaubt, liefere sie an die Projektführung. Kläre das Ziel bereits bei einem neuen Issue. Ein lokales `grilling` ist eine Frage. Gib sie an den Lotsen zurück. Ein beauftragter externer Klärungsentwurf kennzeichnet unbestätigte Vorschläge. Lokal arbeiten. Kein zweiter Tracker, Dienstaufruf oder Workflowstart, außer dem PR mit Liefermandat nach Schritt 7 der PR-Vorbereitung.
2. **Welche Zusage gehört zu welchem Issue?** Welche IDs nennt die maßgebliche Projektquelle für dieses Ticket? Liste alle. Bei Übertragung je Kontext Geltung, Ausnahme, indirekte Verbraucher und Prüffall gegen das Soll abgleichen. Halte den vereinbarten Umfang im [Issue-Entwurf](../../knowledge/github.md#welche-kontexte-gehören-zum-issue) vollständig. Ein Sammelauftrag erzeugt keine separaten Issues je Kontext. Gleiche sie in beiden Richtungen mit Ticket, Kriterien, Vorleistungen und Zuordnung im Projekt ab. Entwurf vor Weitergabe auf interne Daten prüfen. Hat der Betreiber Anlage, Änderung oder Schließung vor dem Senden geschützt vorgemerkt? Nach Anlage bekannte ID und Nummer ergänzen. Bis zur bestätigten Quittung jede Vormerkung mitliefern. Bei ungewisser Wirkung nie erneut senden. Auch nach Sitzungswechsel erst nach vorhandenem Issue suchen lassen. Ein gemeldetes Issue ohne bestätigte Bindung erst zuordnen, nie blind neu anlegen. Stimmen Repository, Marker, ID, Nummer und aktueller Abruf? Zeige auch bei einem Stopp die belegbare Kette von der Datenquelle bis zur Nutzung. Welche Leser fehlen im Index? Suche den Vertragsbegriff unabhängig im Code. Kläre Doppelungen, verlorene Bindungen und Änderungen mit dem Aussteller. Bei neuem Soll zurück zum Lotsen.
   **Führt das Projekt lokal ein bestehendes Original ohne Marker weiter?** Prüfe den [manuellen Übernahmeweg](../../knowledge/github.md#wie-bleibt-ein-bestehendes-original-erhalten) vor der Übergabe und nach der Rückmeldung. Keine Neuanlage oder Änderung der Beschreibung. Bei bestehender Bindung oder Vormerkung gilt ausschließlich der bisherige Weg.
3. **Welches Ereignis greift wirklich?** Prüfe Workflow am Commit, Aktion, Branch, Pfade, Eingaben, Rechte, Risiken und Folgejobs. Welcher Lauf belegt welchen Stand? Fehlende Laufbelege an den Betreiber, mit Liefermandat an die liefernde Rolle, rote Pflichtläufe zusätzlich an den Implementierer zur Korrektur und Wiederholung. Ein Treffer belegt nur den Auslöser.
4. **Wer darf jetzt bauen?** Nur bei bestätigter Zuordnung, freien Vorleistungen und belegtem Start durch die Ticketführung ein Ticket an den berechtigten Implementierer geben. `warten` sperrt. Bei `in_arbeit` Zuständigkeit und Fortsetzung belegen. Bei Parallelauftrag den gemeinsamen Rückweg sichern. Bei Änderungen erneut abgleichen.
5. **Was trägt den Abschluss?** Prüfe am echten Diff beide Seiten, betroffene Anforderungen und Verbraucher, Eigentümerpflege, Kriterien, Originalvoten und alle Pflichtläufe. Bei PR vor Schließung Zielbranch, echten Kopf und Mergebaum durch den Betreiber, mit Liefermandat durch die liefernde Rolle belegen lassen. Nennt das Mandat den Issue-Abschluss, schließt die liefernde Rolle die gelieferten Issues nach Schritt 7 der PR-Vorbereitung. Widerspruch zurück zum Aussteller. Nach jeder bestätigten Rückmeldung neu abgleichen, bis alle Abschlüsse quittiert oder die offenen Schritte adressiert sind. Ohne neuen Beleg keine Wiederholungsschleife.

## Abschlussfragen

- Sind Projektführung, Issue-Zuordnung und tatsächliche Ausführungsbelege getrennt nachgewiesen oder als offen benannt?
- Hat jedes Ticket einen belegten Abschluss oder einen konkreten nächsten Schritt mit Empfänger?
