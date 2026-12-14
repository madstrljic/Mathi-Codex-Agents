# Projektstart und Wiederaufnahme

**Ein Einstieg pro Projekt.** Die bestehende Karte hat Vorrang. Sonst dient `architektur/README.md` als kurzer Einstieg. Der Lotse führt das Gespräch. Die Solution liefert Bestandsaufnahme, Zuständigkeiten und begründete technische Entscheidungen. Beim Lesemandat gib die Ergebnisse im Gespräch zurück. Für einen dokumentierten Start halte nur den neuen Stand am zuständigen Ort fest.

## Was zuerst lesen?

- Prüfe Projektregeln, gewählten Katalogstand, `docs/agents/`, lokale Arbeit, Tracker, Triage-Wörter, Glossar bzw. Glossarkarte, ADRs und vorhandene Spezifikationen. Widerspricht eine installierte Vorlage der gelebten Projektregel? Kläre nur die offene Wahl. Keine neuen Tracker oder externen Labels anlegen.
- Im Bestand notiere Revision und separat geänderte oder unversionierte Belege. Nutze das Inventar der Architektur zur Orientierung. Beginne beim wichtigsten Nutzerweg, erfasse weitere Produkte und kennzeichne unerforschte Teile. Prüfe Vertragsfassung, Eingabe, tatsächlichen Aufruf, Zustand, Leser, Rückgabe und Test. Eine Testdatei belegt eine Erwartung. Ein beobachtetes Ergebnis trägt nur für seine Ausführung. Ein alter Codepfad entscheidet kein heutiges Soll.
- Bei einer Idee oder ohne Produktcommit notiere Ideenstand, Auftrag und Datum. Keine Git-Abfrage mit erfundener Basis. Ein technischer Katalogcommit ist noch kein Produktnachweis. Ein vorhandener Prototyp belegt nur seinen Versuch. Stelle je Teilbereich fest, welche der beiden Situationen gilt.

## Wie wächst der Baum?

Der Fragenbaum bestimmt die Reihenfolge im Gespräch. Der Anforderungsbaum hält die fachlichen Ergebnisse fest. Halte die Hierarchie der Architekten getrennt davon. Eine Anforderung kann mehrere Systeme betreffen.

| Ebene | Eintrag und Verweis |
| --- | --- |
| Produktziel | Wer braucht welches Ergebnis? Was ist ausgeschlossen? Wo steht die Quelle? |
| Funktion | Welche beobachtbare Handlung erfüllt das Ziel? Welche Voraussetzung, Regel und Ausnahme gilt? |
| Kriterium | Stabile ID, Eingabe, erwarteter Erfolg und Gegenfall, Herkunft, Produktentscheid samt Stand oder offen. |
| Zuständigkeit | Verweis auf genau eine führende Eigentümerakte je ID. Weitere Anbieter, Leser, Schreiber und übergeordnete Zusagen verlinken. |
| Nachweis | Entwurf mit geplanter Probe oder tatsächliche Fundstelle mit Ergebnis, Version und Reichweite. Dazu technische Entscheidung, Recherche und später Spec, Ticket und Lieferdiff. |

Beispiel eines Navigationspfads im Gespräch

```text
Redaktion · nur geprüfte Inhalte veröffentlichen
└─ Beitrag freigeben
   ├─ RED-1 · eine bestätigte Fassung erscheint öffentlich
   └─ RED-2 · eine spätere Entwurfsfassung bleibt intern
```

Die Karte verweist auf die IDs, Details stehen im Lastenheft oder der bereits maßgeblichen Spezifikation. Nutze deren IDs weiter. Bei unbestätigten Vorschlägen zeige den Entwurfsstatus. Die Eigentümerakte trennt Wunsch, Beschluss und Ist. Kein Platzhalter für nicht existierenden Code. Prüfe beide Richtungen. Welche Ziele haben keine Probe? Welche vorhandenen Funktionen oder Tests haben keine bekannte Zusage? Eine gefundene Lücke ist kein Löschauftrag.

**Wo endet eine Komponente?** Vergleiche einen einfachen gemeinsamen Bereich mit einer Teilung. Prüfe eigene Regeln, unabhängigen Änderungsgrund, Datenhoheit, Übergabevertrag und notwendige Prüfung. Ein Ordner, Framework oder Deployment allein entscheidet das nicht. Die Solution bestätigt die Einteilung und delegiert an die betroffenen Instanzen. Kleine Einheiten bleiben mit Begründung beim Elternbereich. Halte wichtige Verträge und Folgen für Nachbarn fest.

## Was passiert je Runde?

1. Prüfe bekannte Begriffe gegen die relevanten Glossare und den Anforderungsbestand. Sichere Tatsachen vor der Rückfrage über die zuständige Architektur. Für ungeklärte Technik trägt deren Rechercheur einen neutralen Auftrag in eine frische Sitzung. Ein fehlender Zugang bleibt mit Empfänger sichtbar.
2. Bei Mehrdeutigkeit erst die Bedeutung klären. Zeige das unterscheidende Beispiel. Stelle alle unabhängigen Produktfragen nummeriert, je mit einer durch Ja annehmbaren Empfehlung. Ändert eine andere Antwort Sinn oder Voraussetzungen einer Frage? Stelle sie erst nach dieser Antwort oder streiche sie. Prüfe auch die Empfehlung auf solche Vorannahmen. Ein redaktionell geprüftes Dokument belegt noch keinen Prüfprozess im Produkt. Erst wenn die Anwendung dafür zuständig ist, frage nach Prüfern und Reihenfolge. Schweigen erteilt keine Zustimmung. Eine vorhandene bestätigte Zusage bleibt bei einer Abweichung gültig, bis sie autorisiert abgelöst wird.
3. Prüfe nach Antworten betroffene IDs, Nachbarn und Vorentscheidungen erneut. Im Schreibmandat hält `domain-modeling` entschiedene Begriffe sofort fachlich im zuständigen Glossar fest. Eine begründungsbedürftige Entscheidung erhält genau einen zuständigen Record, weitere Akten verlinken ihn. Spekulationen und Protokollkopien bleiben aus dem Glossar. Lege Dateien erst mit echtem Inhalt an.
4. Zeige das gemeinsame Verständnis mit offenen und ausgeschlossenen Teilen. Eine Bestätigung des Verständnisses ist keine Zustimmung zu ungeklärten Technologiefragen und kein Bauauftrag.

## Wie kommt die erste Umsetzung zustande?

Vergleiche beim Bestandsprodukt zuerst die vorhandene Technik samt realer Version, Laufzeit, Prüfvorgaben und Betrieb. Belege die tatsächlich eingesetzten Werkzeuge und Abhängigkeiten über Paketstand oder gleichwertige Quellen wie einen reproduzierbaren Bau aus festgelegten Revisionen. Im Neuprojekt leite aus Kriterien und Grenzen den kleinsten tragfähigen Aufbau ab. Vergleiche auch eine einfachere Lösung. Halte Datenhaltung, Schnittstellen, Risiken, Rückfall, Stilregeln, Test- und Startweg fest. Was nicht nötig ist, bleibt mit Grund außerhalb des ersten Schnitts.

Nutze den Technikvergleich der Architektur. Prüfe die vorhandene Recherche an Version und Randbedingungen. Gib fehlende Belege mit neutraler Frage, Bereich, IDs, Quellenfenster und Rückadresse an die getrennte Recherche. Zahlen, Versionsverhalten und heutige Empfehlung getrennt prüfen. Quellen mit Herausgeber, Abschnitt, Fassung, Datum oder Kennzeichnung als undatiert und Abruf festhalten. Bei Einwand gezielt nachfassen. Die zuständige Instanz entscheidet und verlinkt den Quellenbefund direkt im ADR. Fehlende Entscheidung oder notwendige Zustimmung sperrt den abhängigen Schritt.

Der erste Schnitt zeigt ein Nutzerergebnis von Eingabe bis Wirkung mit Fehlerprobe. Nenne benötigtes Gerüst, Laufzeit und Abhängigkeiten, ausführbare Start- und Testbefehle mit Verzeichnis, Verantwortliche und Rückweg. Im Bestand zuerst die bisherige Zusage nachweisen. Beim Neubau die fehlende Wirkung an der ersten reproduzierbaren Basis festhalten. Vor dem ersten Commit bleibt eine Git-gebundene Planung vorläufig. Der Lotse prüft Frühvotum, Spec, Plan und Ticket. Deckt die Originalstimme genau den behaupteten Beschluss? Eine Architekturannahme ist keine Nutzerantwort. Bleiben die Voraussetzungen des Prüffalls auch in der Kurzfassung erhalten? Variiere eine Voraussetzung und prüfe, ob sich die erwartete Wirkung ändert. Erst ein freier, ausdrücklich beauftragter Schnitt geht an den Implementierer. Dieser meldet tatsächlich geänderte Dateien, Prüfungen und Schlussvoten zurück. Erst dann das Ist nachtragen.

## Bereinigung

Vor der ersten Änderung den Ist-Pfad, alle bekannten Verweise, den maßgeblichen Eigentümer, die geplante Änderung und den Rückweg zeigen. Die Aufnahme erlaubt die Pflege beauftragter Dokumentation. Über bestehende Dateien zu verfügen braucht ein entsprechendes Mandat.

| Fund | Vorgehen |
| --- | --- |
| `CONTEXT.md` oder `CONTEXT-MAP.md` | Inhalt und Verweise prüfen. Migration nach `GLOSSARY.md` bzw. `GLOSSARY-MAP.md` anbieten. Nur entschiedene Fachbegriffe übernehmen. Bei bestehendem Ziel Kollision klären. Bei genehmigter Migration Historie erhalten und alle Leser samt `docs/agents/domain.md` prüfen. |
| Mehrere Bedeutungen | Mit Beispielen klären. Getrennte Glossare mit Karte nur bei belegten verschiedenen Fachkontexten und bestätigter Wahl. |
| Doppelte Zusage, alter ADR, unklare Geltung | Entscheider, Vorgänger, Nachfolger und Gültigkeit sichern. Nur bestätigte Doppelung durch Verweis ersetzen. Widerspruch als offen beim Eigentümer lassen. |
| Veraltete Anweisung, Probe oder Datei | An aktuellem Original prüfen. Aktive Nutzerarbeit, fremde Regeln, Katalogmarker und Altbelege schützen. Codebereinigung oder Umbau als eigener Produktauftrag mit Betroffenen und Regressionstest. |

Danach die alte Referenz suchen, neue Links öffnen, betroffene IDs und Einstieg prüfen, Diff gegen den genehmigten Umfang lesen. Bei Konflikt anhalten. Nur eigene Änderungen gezielt zurücknehmen. Kein pauschales Löschen, Verschieben oder Zurücksetzen.

## Nächster Einstieg

Bei Unterbrechung nennt die Karte Stand, erledigten Ast, offene Frage mit Abhängigkeiten, Empfänger und nächsten Prüfschritt. Ist ein Vorhaben beauftragt, verlinke im Schreibmandat seinen [Record](akten.md#änderungsrecord) mit den Originalstimmen, auch vor der ersten Implementierung. Im Lesemandat gib diese Zeile im Gespräch zurück. Lade beim nächsten Start die benannten Originale neu, prüfe Änderungen seitdem und bearbeite nur betroffene Äste. Unveränderte Einträge, Entscheidungen und IDs weiterverwenden. Bei vorhandener Bindung mit `finden.py` die ID am versionierten Stand suchen und beim Eigentümer öffnen. Prüfe bei Codeänderung die Wirkung an beiden Git-Ständen. Ohne Index mit Fundstellen in beide Richtungen nachweisen.
