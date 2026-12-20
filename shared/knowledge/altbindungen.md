# Historische Dateibindungen einzeln prüfen

Für Architektur und Entwicklung gilt [ADR 0032](../../docs/adr/0032-historische-dateibindungen.md). Verwende den vollständigen Zustandsbericht für die festgelegte Basis B und das integrierte Ziel I. Eine Einzelprüfung ändert weder den Bericht noch seine Meldungen oder den Exit. Sie ersetzt weder den Codebericht noch die unabhängige Suche nach Verbrauchern oder eine Zustimmung zur Produktänderung.

## Welche Fälle kommen infrage?

Beide Stände brauchen die beiden gültigen Indizes und belegte Eigentümer. Unter `repairs` stehen Prüfaufträge je Git-Pfad. Ihre `owners` ordnen jede ID dem Eigentümer zu, `gaps` jede Meldung den betroffenen IDs. Die Kante `recheck` öffnet die Wirkungsprüfung an jedem Stand, der die ID kennt. Sie behauptet keine frühere Implementierung.

- **absent**. Eine gültige Dateibindung in B ohne Datei in diesem Git-Baum fehlt an I samt Datei aus dem aktiven Bestand. Alle IDs und Eigentümer bleiben erhalten. Bei einem alten Index mit Fingerabdrücken bleibt der fehlende Inhalt ungeklärt.
- **added**. Derselbe historische Fehler liegt vor. An I existiert erstmals eine reguläre, neu gebundene Datei am alten Ort. Prüfe zusätzlich jede neue ID, Herkunft, Nachfolge und Wirkung wie bei jeder Neuanlage. Eine Gleichheit des Namens beweist keine Kontinuität.
- **document**. Ein zuvor ungebundener Einstieg `README.md`, `AGENTS.md` oder `CLAUDE.md` ist in beiden Bäumen lesbarer Text, hat sich geändert und ist an I ausdrücklich über `files` gebunden. Prüfe jede ID an beiden Originalen einschließlich der früheren Leser und geltenden Regeln. Eine neue ID allein erklärt den alten Inhalt nicht. Kläre bei verändertem oder fehlendem Mandat zuerst die Zuständigkeit.

Für `absent` und `added` muss an I unter `architektur/` eine über `files` an die alten IDs gebundene Markdown-Akte den Ausgangscommit B (mindestens acht eindeutige Hexstellen) und pro Pfad genau eine Tabellenzeile enthalten. Beispiel für die drei Spalten einer solchen Zeile im Archiv am Ziel.

    | alt/preis.py | Import aus dem getrennten Entwurf 1 | PREIS, SUMME |

Prüfe die Herkunft am Original. Die Datei selbst, ein Vorfahr als Link oder Datei, ein Verzeichnis am selben Ort, eine unlesbare Quelle, eine echte Löschung und eine falsche Pfadschreibweise sind keine belegte Abwesenheit. Eine normale Löschung braucht weiterhin die gesonderte Entfallentscheidung. Ein alter Eigentümerwechsel erfordert einen getrennt belegten Übergang außerhalb dieser Korrektur.

Welche aktuelle Probe kann eine falsche Zuordnung widerlegen? Wähle je ID aus `routes` einen geeigneten gebundenen, lesbaren Prüfpfad am Ziel. Archiv, Vorhabenakte und Markdown genügen dafür nicht. Auch eine bloß benachbarte Datei, ein gefundener Testname oder ein formal gültiger Pfad belegen die Zusage nicht. Fehlt der echte Weg, Zuordnung und Prüfung am neuen Stand nachholen.

## Was liefert der Eigentümer?

Jeder Eigentümer liefert sein eigenes JSON-Original für alle ihm zugeordneten Paare dieses Diffs. Aussteller kann die Solution im Sichtwechsel des Eigentümers sein. Die Schlussprüfung prüft das Original unabhängig. Nur bei Zustimmung kommt die folgende Form infrage. Das Beispiel zeigt **ein** Paar eines einzelnen Eigentümers. `B..I` steht für beide vollständigen Commit-IDs. Einwände und fällige Auflagen müssen vor einer Zustimmung geklärt sein. Widersprüche, fehlende Stimmen und ungeprüfte Abschriften gehen mit Fundstelle an den Aussteller zurück.

```json
{
  "stand": "B..I", "bereich": "kasse", "pruefer": "Architekt Kasse",
  "mandat": "Kassenvertrag laut Bereichskarte Abschnitt 3",
  "urteil": "bestätigt", "einwaende": [], "auflagen": [],
  "befunde": {
    "alt/preis.py": {
      "SUMME": {
        "B": null, "I": null, "history": "architektur/verlauf.md",
        "alt": "Kein Modul im alten Baum. Kriterium SUMME galt in der Kasse.",
        "neu": "Die Berechnung nutzt weiterhin den geprüften Kassenweg.",
        "verbraucherB": {"kauf.py": "Aufruf der Kasse in Zeile 4 ohne Import des Entwurfs."},
        "verbraucherI": {"kauf.py": "Aufruf in Zeile 5 liest die Gesamtsumme."},
        "pruefpfad": "kasse.py",
        "gegenprobe": "Leerer Korb ergab im Kassenlauf 4 null Euro.",
        "begruendung": "Der Entwurf gehörte nie zum Lieferbaum. Die Preisregel bleibt aktiv.",
        "urteil": "bestätigt"
      }
    }
  }
}
```

`B` und `I` im Befund bezeichnen SHA-256 der exakten Git-Bytes oder `null` bei Abwesenheit. `history` ist die Archivdatei, beim Dokument `null`. Bei `added` zusätzlich je ID `herkunft` mit der belegten Entstehung der neuen Implementierung. Verfolge für jeden Stand die Verbraucher unabhängig vom Index. Nenne in `verbraucherB` und `verbraucherI` jeweils mindestens einen regulären Git-Pfad und den konkreten Befund am Original. Bei externen Lesern oder fehlendem Treffer belege Vertrag, untersuchten Suchraum und Ausschluss an tatsächlichen Fundstellen. Prüfe inhaltlich die alten und neuen Pflichten, verbleibende Leser, den Prüfweg und den Gegenfall mit Ergebnis.

## Wie wird das Original gebunden?

Der Implementierer prüft das Original und verweist im Abschlussbeleg zusätzlich zu Standards, Spec und Architektur mit `Votum Altbindung.kasse` auf Aussteller, Quelle und das vollständige Ziel I. Nach dem reservierten Präfix `Altbindung.` steht die exakte Bereichs-ID. Ein Einwand gegen die Kasse verlangt weiterhin das gesonderte `Votum kasse` am richtigen Stand. Jede betroffene Stelle liefert ihr eigenes unverändertes Original für den Belegcommit. Dieser Zusatzbefund hat eine eigene Quelle und trägt ausschließlich die Einzelprüfung. Die Solution kann eigene Bindungen prüfen und ihr Gesamturteil getrennt liefern. Alle erforderlichen Originalurteile mit Ticketbezug, Mandat, Stand, Risiko und Rückweg bis zur Solution bleiben nötig.

Bei einer gebundenen Abnahme erhält jede Meldung unter `repairs` einen eigenen Eintrag in `zustandsbelege`. Beispiel für die Entfallmeldung zur ID SUMME mit gekürzten Platzhaltern.

```json
{
  "I alt/preis.py Bindung an SUMME entfernt, Zustimmung prüfen": {
    "stand": "B..I",
    "originale": {"kasse": {"pfad": ".scratch/kauf/kasse.json", "sha256": "<Digest>"}}
  }
}
```

Übernimm unter `originale` genau die für diese Meldung verantwortlichen Bereiche. Die Meldung zur alten Dateilücke verlangt hier zusätzlich den Eigentümer von PREIS. Verwende je Bereich dieselbe Originalquelle wie im zugehörigen Votum. Berechne den Digest mit `tickets.digest` über das vollständige JSON-Objekt (SHA-256 über kompaktes UTF-8-JSON mit sortierten Schlüsseln ohne ASCII-Escapes). Die Lieferprüfung liest die Quelle aus dem Belegcommit und gleicht Stand, Felder, Eigentum und Umfang ab. Der Digest prüft die Übereinstimmung. Der Rechner erkennt ausdrückliche negative Statusfelder und einzelne Negativformulierungen. Auch bei formal positivem Ergebnis jede Freitextaussage auf Widersprüche prüfen. Die fachliche Tragfähigkeit, Identität und Befugnis des Ausstellers und das Fehlen anderer offener Einwände prüft der Empfänger am Original. Ein neuer Stand verlangt die erneute Prüfung aller betroffenen Wege.
