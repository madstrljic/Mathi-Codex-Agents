---
name: klaerungsrunde
description: Eine Grillrunde sichtbar stellen, Antworten zuordnen und nach Unterbrechung beim offenen Entscheid fortsetzen.
---

# Eine Runde führen

Der Lotse führt das Gespräch. Eingang sind Auftrag, Projektregeln, belegter Stand und offene Entscheidungen der Betroffenen. Je Frage Befund oder Lücke. Kein zusätzlicher Tracker.

## Ablauf

1. **Was bleibt zu liefern?** Lies bei Fortsetzung den letzten Nutzerauftrag und die Antwortbelege, bei Schreibauftrag auch [Karte, Ticket und Record](../../knowledge/akten.md#fortsetzen). Trenne Soll, Schnitt, Zieltracker und Versand. Wer erwartet wie viele Ergebnisse wo? Ist bei „Issue“ unklar, ob lokal oder auf GitHub, kläre das jetzt. Ein lokaler Standard bestimmt die Ablage, ein Remote allein keinen Versand.
2. **Was lässt sich jetzt entscheiden?** Prüfe zuerst Bestand und Rücklauf der Architektur. Welche Regel gilt im Ursprung, bei welchen anderen Verbrauchern und wo gerade nicht? Je Ziel Beleg, Ausnahme, geerbte IDs, Prüfweg oder Lücke. Verallgemeinere keine Einzelmessung. Stelle nur unabhängige offene Produktfragen zusammen. Eine abhängige Wahl wartet. Bei ausdrücklich gewünschtem Interview ohne Lücke lege das ermittelte Verständnis zur Bestätigung vor, sofern noch unbestätigt.
3. **Wie erreicht die Runde den Nutzer?** Sind Rückfragen untersagt, halte Lücke und Empfänger fest, gib den betroffenen Teil ohne Versand als `offen` zurück und beende die Runde. Das erteilt keine Entscheidungsvollmacht. Sonst je Frage stabile Nummer, Empfehlung mit Grund und Gegenoption. Formuliere den Vorschlag als Ja-Frage. Nutze das verfügbare, erlaubte Fragewerkzeug der Umgebung. Bei Codex mit `request_user_input_async` sende nur `questions` mit `title` und optional `options` je Frage. Erste Wahl ist die Empfehlung. Bei eindeutigem Formatfehler korrigieren. Ohne Werkzeug oder bei weiterem Fehler direkt im Chat fragen. Interne Agentenantworten erreichen den Nutzer über den Lotsen.
4. **Welche Antwort liegt wirklich vor?** `accepted` bestätigt nur den Aufruf. Warte auf die zugehörige Nutzerantwort. Bis dahin nur unabhängige Arbeit im Mandat. Bleibt die Antwort aus, beende den Zug mit den offenen Ja-Fragen samt Empfehlung im sichtbaren Text. Kein zweiter Versand einer laufenden Anfrage. Keine Freigabe aus Vorauswahl, Schweigen, Verdichtung oder Fachvotum.
5. **Was hat die Antwort entschieden?** Ordne Wortlaut, Aussteller, Frage und Stand einander zu. Ein „Ja, leg das Issue an“ bestätigt nur die benannte Anlage. Bei Teilantwort nur den Rest vorlegen. Bei Widerspruch, unklarem Ja oder neuem Zuschnitt betroffene Entscheidungen erneut klären. Bei Abbruch stoppen. Nach jeder Antwort Betroffene und Folgefragen neu prüfen. Ist die offene Entscheidung im beauftragten Umfang geklärt, nach dem [Ticketplan](../../knowledge/ticketplan.md) weiterarbeiten. Keine zusätzliche Startfrage. Im Gespräch bleibt alles dort. Mit Schreibmandat den offenen Punkt und den Rückweg in der bestehenden Akte nachführen.

## Ausgänge

- `offen` – Zulässige Fragen an den Nutzer, technische Lücken an die Architektur. Kein abhängiger Bau, keine Freigabe. Ein beauftragter Klärungsentwurf kennzeichnet offene Annahmen.
- `bestätigt` – Nur die bestätigte Wirkung an den Lotsen zurück. Bei Spec und Tickets weiter mit Schritt 3, für ein bereits fertiges Ticket mit [GitHub-Abgleich](../github-abgleich/SKILL.md), bei Gesprächsende keine Datei.
- `beendet` – Abbruch oder geänderter Auftrag. Offene Folgearbeit nicht automatisch wieder starten.

## Abschlussfragen

- Ist jede offene Entscheidung für ihren Empfänger konkret beantwortbar?
- Ist jede verwendete Bestätigung am gültigen Gegenstand belegt?
