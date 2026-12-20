# Von der Frage zur Freigabe

Der Lotse führt **einen** Entwurf. Die Architektur prüft ihn. Jede Antwort nennt Entscheidung, Eigentümer, Originalstelle und Geltung, sonst Lücke mit nächster Frage. Verweise genügen. Beim reinen Gespräch bleibt der Entwurf im Gespräch. Beim Schreiben lebt er in `.scratch/<feature>/plan.json` neben der Spec. Die Kundenansicht enthält keine Hashes.

## Was ändert sich?

Zeige schon beim Grillen, bei einer Revision und in **beiden** Ansichten je Ticket den erwarteten Unterschied bei erfolgreicher Umsetzung. Nutze stabile IDs auch für neue Funktionen. Welche IDs sind bereits belegt? Kennzeichne neu vergebene Gesprächs-IDs bis zum Abgleich mit der Eigentümerakte als vorläufig. Vermeide Platzhalter wie `OFFEN` als ID. Bei einer Kollision mit einer bestehenden ID zuerst eine eindeutige Zuordnung mit dem Eigentümer belegen. `NEW` ohne Vorzustand, `CHANGED` alt → neu, `REMOVED` ohne Nachzustand, `REFERENCED` unverändert mit Geltungsgrund. Ersetzte IDs verknüpfen. Geplantes Soll erst nach Probe als Ist pflegen.

Prüfe je Ebene Systeme, Datenhaltung, Bibliotheken, Risiken und Entwurf. Vergleichst du Entwurfsmuster auf derselben Ebene? Trenne einen Technologiewechsel vom Wechsel eines Musters. Markiere **alle** zutreffenden Signale mit Gegenstand und Konsequenz, auch autonom. Ein neuer persistenter Speicher zählt als `NEW DATABASE`. Weitere Arten sind `NEW SYSTEM`, `NEW CRITICAL LIBRARY`, `CRITICAL CHANGE` und `PATTERN CHANGE`. Verbindliches Ausgabeformat je betroffener Ebene auch im Gespräch ist `PATTERN CHANGE (from <alt> to <neu>)`, etwa `PATTERN CHANGE (from MVC to MVVM)` an der Oberfläche. Nur bei belegtem Fehlen `None` als Startmuster verwenden und `beleg` am Signal angeben. Unbekannte Ausgangslage zuerst klären. „Keine“ braucht einen Beleg. Für die spätere Nutzung einer getroffenen Wahl nur deren ADR referenzieren.

**Was übernimmt ein späteres Ticket unverändert?** Bleibt der Zielzustand einer in 01 eingeführten oder geänderten Anforderung L1 in 02 bestehen, ergänze im Ticketobjekt 02 `"gilt_weiter": {"L1": "01"}`. 01 behält seine Änderung, 02 zeigt `REFERENCED`. Bei mehreren Zuordnungen ohne eindeutige Abgrenzung bezeichnet die Ansicht die Änderung als Wirkung des Gesamtplans. Prüfe den Ursprung und den weiter geltenden Vertrag am Original. Offene Vorleistungen gehören zusätzlich in `blocker`. Bei einer Reparatur im bestehenden Plan den Schnitt als Nachtrag mitführen. Keine zweite Spec für die unveränderte Zusage.

## Ist der Schnitt tragfähig?

Am Ende des Grillens **vor** der Aufteilung je betroffener Funktion und erneut je Ticket unmittelbar vor Start beantworten.

| Frage | Beleg |
| --- | --- |
| R1 Was ist gewollt und ausgeschlossen? | Bestätigtes Soll, Grenzen, Ausnahmen, Produktmandat |
| R2 Wer ist betroffen? | Rekursive Prüfung einschließlich neuer Verbraucher und Originalantworten |
| R3 Was ist entschieden? | Versioniertes ADR mit Grund, Alternativen, Folgen und Zustimmung jedes betroffenen Systems |
| R4 Was beweist Erfolg und Fehlerverhalten? | Messbare Kriterien, Alt- und Neuprobe |
| R5 Wer kann wann starten? | Verantwortliche, Abfolge, tatsächlich gelieferte Vorleistungen |
| R6 Wie soll der Baustein entstehen? | Design, Regeln, Werkzeuge, Versionen und Prüfaufrufe der Komponente |

Wer vertritt den Bereich laut Karte? Führt die Solution einen kleinen Bereich selbst, nenne sie unter `systeme` mit ihrem belegten Mandat und prüfe ihr Originalvotum. Erfinde keine Unterrolle oder zweite unabhängige Zustimmung.

Kann eine offene Antwort Umfang, Schnittstelle, Entscheidung, Akzeptanz oder Nachweis ändern? Dann stoppe diesen Teil und seine Nachfolger. Nenne fehlenden Beleg und Empfänger. Unabhängigkeit anderer Teile begründen. Geplante Vorleistungen als Blocker ausweisen. Keine offene Wahl an Implementierer abgeben.

Offene Annahmen im Ticketobjekt mit `"annahmen": [{"frage": "Darf das Ergebnis offline erscheinen?", "empfaenger": "Produkt", "blockiert": true}]` festhalten. Nur nach belegter Unabhängigkeit `false` wählen. Die Detailansicht nennt Frage und Empfänger, die Kurzansicht meldet die Sperre.

## Wer bestätigt welchen Plan?

Der Lotse entwirft nach `to-tickets` alle vertikalen, einzeln prüfbaren Ergebnisse. Bei breitem Umbau zuerst neue Form parallel einführen, Aufrufer gruppenweise umstellen und die alte Form erst nach letzter Migration entfernen. Der federführende Architekt prüft Abdeckung jeder ID, Doppelarbeit, Teilen oder Bündeln, Reihenfolge, Risiken und sichere Parallelität. Der Lotse arbeitet Einwände ein. Erst den so geprüften Gesamtentwurf vorlegen. Ohne Moduswahl gilt **kurz**. Ein Wunsch nach Details ändert den Modus nicht.

- **Kurz** zeigt Anzahl, Ziel und Bereich je Ticket in einem Satz, IDs, Änderungen, Signale und Abfolge. Frage „Passt diese Aufteilung, möchtest du Details oder sollen wir anders schneiden?“
- **Detailliert** zeigt zusätzlich alle Felder des folgenden Beispiels, Begründung der Abhängigkeiten, offene Annahmen und Verweise. Gleiche Freigabefrage.
- **Autonom** setzt ausdrückliche Delegation der Aufteilung voraus. Der Architekt bestätigt sie dokumentiert. Produktfreigabe, Systemstimmen und Solution bleiben Pflicht.

Detailwunsch für alle oder eine Nummer, Schweigen und Änderungswunsch sind keine Bestätigung. Bei geändertem Soll oder Zuschnitt nur betroffene Fragen klären und die Aufteilung erneut prüfen. Bestätigt die Antwort bereits die konkrete Änderung im Auftrag, entfällt eine weitere Nutzerbestätigung. Erst danach legt der Lotse die genehmigten Umsetzungstickets nach Originalvorlage an. Nur für parallele Teile einer gemeinsamen Lieferung den Integrationsauftrag vorher einplanen.

## Lokale Form

```json
{
  "basis": "8a6c230 · Spec 2",
  "modus": "kurz",
  "zuschnitt": "Ein prüfbarer Lesepfad, keine Abhängigkeit von der Anzeige.",
  "anforderungen": {
    "L1": {
      "art": "NEW",
      "nachher": "Leere Liste anzeigen"
    },
    "L2": {
      "art": "REFERENCED",
      "vorher": "Zugriff prüfen",
      "nachher": "Zugriff prüfen"
    }
  },
  "tickets": [
    {
      "id": "01",
      "titel": "Leere Liste",
      "ziel": "Berechtigte sehen bei null Treffern eine leere Liste.",
      "bereich": "Suche / Abfrage · Team Suche",
      "grenze": "Nur Lesen, keine Eingabeänderung",
      "systeme": [
        "Suche"
      ],
      "anforderungen": [
        "L1",
        "L2"
      ],
      "adr": "A2 v1",
      "vorgaben": "Abfrage G3 v2, Tests G4 v1",
      "erfolg": "Ohne Treffer []",
      "fehler": "Ohne Rechte verweigert",
      "nachweis": "Abfragevertrag beide Fälle an Basis und Ziel",
      "blocker": [],
      "abfolge": "Unabhängiger Einstieg",
      "risiken": "Leere und verweigerte Antwort verwechselbar",
      "rueckweg": "Team Suche an Solution",
      "signale": [],
      "kein_signal": "Gleicher lesender Adapter, Vertrag und Stack laut A2"
    }
  ]
}
```

`python .agentenkatalog/setups/entwicklung/tools/tickets.py kurz .scratch/<feature>` oder `details` mit optionalem `--ticket 01` liest den Entwurf. `signale` enthält Objekte mit `art`, `objekt` und beim Musterwechsel zusätzlich `ebene`, `von`, `nach`. Abhängigkeiten sind Ticketnummern als Zeichenketten. Im Modus `autonom` gehört `delegation` mit der Originalstelle in den Entwurf.

**Ist die Umsetzung schon beauftragt?** Ein Gesamtauftrag gilt auch für später frei werdende Tickets. Der Lotse hält nach Planprüfung einmal in `freigabe.umsetzung` den Planhash aus `kurz` als `stand`, die vereinbarten Ticketnummern als `tickets` (Liste), den Wortlaut als `auftrag`, die Originalstelle als `quelle` und den `status` fest (`aktiv`, `pausiert`, `widerrufen` oder `erledigt`). Bei „Go“ auch die Vorlage belegen. Bei Teilpause oder Einschränkung nur weiterhin beauftragte Nummern aktiv führen und die Ausnahme samt Quelle festhalten. Ohne Plan im Bestand nutze die bestehende Auftragsakte mit demselben Bezug. Ohne Schreibrecht gib den Beleg im Gespräch zurück.

**Gilt der Auftrag noch?** Bei Fortsetzung, Übergabe oder Verdichtung den Verweis mitgeben und `kurz` mit Original, aktueller Weisung und Ticketstand vergleichen. Eine Zusammenfassung allein genügt nicht. Fehlende Einträge aus einem belegten Auftrag nachtragen, keine erneute Nutzerbestätigung verlangen. Bei geändertem Plan nach Originalvergleich den Auftragsbezug für nachweislich unveränderte Tickets auf den neuen `stand` nachführen. Bisherige Nummern beibehalten, keine neue Nummer automatisch ergänzen. Die Planprüfung bleibt Pflicht. Neue oder geänderte Zusagen gesondert klären. Beantwortet der Nutzer die offene Frage im vereinbarten Umfang, belege die Antwort als Quelle für genau diesen Teil. Nach fachlicher Prüfung beide Planbezüge und die Ticketverweise nachführen und ohne zweites Go fortsetzen. Neue Tickets oder ein erweiterter Umfang brauchen einen sie deckenden Auftrag.

**Hat sich nur der technische Nachweis geändert?** Beispiel ist ein korrigierter Prüfweg. Vergleiche beide Planstände und belege unveränderte Zusagen, Kriterien, Ticketumfang und Zuschnitt. Der Lotse dokumentiert `vorher` und das auslösende Votum im Auftragsbeleg, erneuert betroffene Prüfungen und Planverweise und führt `freigabe.stand` und den vorhandenen `freigabe.umsetzung.stand` ohne Nutzerfrage nach. Keine neuen Nutzerstimmen erfinden. Pausen und Einschränkungen bleiben bestehen. Der Vermerk ersetzt weder Produktfreigabe noch Voten, Rechte oder Ticketprüfung. `frontier` zeigt nur formale Startfähigkeit.

Das Werkzeug gibt die Kennungen auf stderr aus. Ergänze auf oberster Ebene die folgenden Verweise nach Abgleich der Originale. Beispiel als Ausschnitt, Platzhalter durch tatsächliche Kennungen und Fundstellen ersetzen.

```json
{
  "freigabe": {"stand":"<Plan>", "architekt":"<Schnittprüfung>", "solution":"<Architekturentscheid>", "produkt":"<Produktmandat>", "nutzer":"<Zuschnitt bestätigt, entfällt autonom>"},
  "pruefung": {
    "01": {
      "stand":"<Ticketstand>", "R1":"<Soll>", "R2":"<Pfade>", "R3":"<ADR>",
      "R4":"<Proben>", "R5":"<Vorleistung>", "R6":"<Regel und Aufruf>",
      "zustimmung":{"Suche":{"ja":true,"quelle":"<Original zum ADR und Umfang>"}}
    }
  }
}
```

Jedes geplante Ticket muss vorhanden sein. **Sind Status, Blocker und Kriterien eindeutig?** Je ein Kopfwert für `Status`, `Blocked by` und `Plan: <Plan>`, mindestens ein prüfbares Kriterium. Eine angegebene ID-Liste muss die Plananforderungen genau decken. Platzhalter und ausdrückliche Ablehnungen tragen keine Freigabe.

Originalüberschrift `# 01: <Titel>` mit gleicher Nummer, gleichem Titel und gleichen Blockern. `pruefen` und `frontier` prüfen Form und Zuordnung. Der Planhash bindet den Entwurf ohne die zwei Nachweisfelder. Der Ticketstand bindet Basis, Schnitt und seine Anforderungen. Ein Nachtrag aktualisiert die Planverweise aller erfassten Tickets, alte Stände bleiben in Git. Betroffene Voten erneut einholen. Unveränderte Originale am neuen Umfang prüfen. Bei geänderten Vorleistungen auch abhängige Nachweise neu prüfen. Kein Hash beglaubigt Inhalt oder Urheber. Tickettext, Kriterien, Stimmen und Beteiligte immer mit den Originalen abgleichen. Fehlt bei neu geplanten Schnitten die Bindung, vor Start nachholen. Reine Klärungstickets und bestehende Akten lassen sich weiterhin ohne Plan lesen.
