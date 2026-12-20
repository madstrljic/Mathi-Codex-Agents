# Wirkungsinventar vor dem Bau

Gilt für Architektur und Entwicklung. Beschluss: `docs/adr/0035-wirkungsinventar.md`.

Ein Kriterium oder ein Befund nennt eine Stelle. Zu prüfen ist aber jede Stelle, die denselben Wert schreibt, liest, prüft (Schutzregel) oder daraus ableitet. Ob sie in den Umfang gehört, entscheidet die Wirkungsprüfung. Das Inventar hält diese Stellen fest, bevor gebaut wird. Eine Zeile je Stelle reicht.

## Wer klärt welche Frage?

| Klasse | Leitfrage | Klärt | Wann |
| --- | --- | --- | --- |
| W · Wirkung | Welche Regel oder welcher Wert ändert sich, in einem Satz? Wer schreibt, liest, prüft oder leitet ihn ab? | Solution im Sichtwechsel | vor dem Bauauftrag |
| D · Abgeleitete Daten | Welche gespeicherten oder berechneten Felder hängen daran, etwa Pfad, Schlüssel, Hash, Zähler, Snapshot, Cache oder Suchfilter? Was geschieht mit einer Eingabe, der ein Feld fehlt? | Solution benennt sie, der Implementierer belegt jedes Feld mit einer Probe | vor dem Bauauftrag und vor dem Commit |
| L · Laufzeit | Wer ruft jede neue oder geänderte Funktion zur Laufzeit auf? Hat jede geänderte Aufrufstelle eine eigene Probe, die bei Verlust rot wird? | Implementierer | vor jedem Commit |
| A · Aussagen | Ist jede Zahl und jede Aussage in Kommentar, Akte und Bericht nachgerechnet oder per Suche belegt? Steht jede offene Stelle mit Empfänger im Record, und zeigt der Record den aktuellen Stand? | Implementierer | vor jedem Commit und vor jeder Prüfung |
| K · Korrektur | Welche Regel steht hinter dem Befund, und wo gilt sie noch? Prüfe W und D für diese Regel erneut und wende die Lehre auf alle gleichartigen Stellen an. | Implementierer, bei neuer Wirkung mit der Solution | in jeder Korrekturrunde |

## Wie entsteht das Inventar?

1. **Welche Suche belegt es?** Suche im ganzen Arbeitsbaum ohne `.git` und `.agentenkatalog` nach Feld, Symbol, Prüfbedingung und Fachbegriff, nicht nur in der Datei, die das Kriterium nennt. Halte den Suchbefehl fest. Markiere einen Treffer ohne Wirkung als Kontext.
2. **Was wissen Akten und Voten schon?** Durchsuche alle Bereichsakten, Kundenentscheide und vorhandenen Voten zum Ticket nach denselben Begriffen und nach den Kriterien-IDs, nicht nur die Akte des eigenen Bereichs. Übernimm jede passende Auflage mit Fundstelle.
3. **Was gehört in den Auftrag?** Halte je Zeile fest: Stelle, Rolle (schreibt, liest, prüft, leitet ab), im Umfang ja oder nein, dazu Probe oder Empfänger.
4. **Was bleibt offen?** Kann die Solution eine Tatsache nicht klären, gibt sie sie als offene Frage mit dem Bauauftrag mit. Eine Wahl, die Umfang, Schnittstelle, Entscheidung, Akzeptanz oder Nachweis ändern kann, bleibt nach dem Ticketplan gesperrt. Der Implementierer klärt offene Tatsachen vor dem ersten neuen Test mit der Solution. Eine Produktfrage geht über den Lotsen an den Nutzer.

Der Implementierer legt die Rückgabe der Solution nach Schritt 7 der Architekturanfrage mit Stand ab. Mit Plan verweist R2 auf das Inventar, ohne Plan steht es im Ticket unter `## Comments`.

## Was gilt am Review?

Die Schlussprüfung erhält das Inventar mit der Übergabe. Ihren Umfang ermittelt sie zuerst selbst aus Diff und Wirkungsgraph und gleicht erst danach mit dem Inventar ab. Sie kennzeichnet jeden Befund mit seiner Klasse und mit `im Inventar` oder `Inventarlücke`, dazu mit `aus Korrektur`, wenn eine Korrektur ihn erzeugt hat. Der Implementierer trägt jede Inventarlücke nach, bevor er korrigiert. Häufen sich Lücken einer Klasse, ist das ein Befund für die Katalogpflege.
