# Geteilte Zustände bis zum PR prüfen

Wer darf welchen Zustand ändern und wer vertraut darauf? Halte Bedeutung, Invarianten, Auslöser, beobachtbare Folgen und Gegenproben beim [Eigentümer](archiv.md) fest. Wenn mehrere Kriterien denselben fachlichen Zustand betreffen, ergänze im Zielprojekt den [Wirkungsindex v1](wirkung.md) um `architektur/zustaende.json`. Das ist auch für Warteschlangen, gespeicherte Freigaben oder externe Zustände ohne gemeinsame Codekante möglich.

## Einrichten

Im Beispiel schreibt die Kasse eine Bestellung. Der Versand liest die Bestellung und schreibt seinerseits den Versandstatus. Die Anzeige liest nur. `ZAHLUNG` sichert den Übergang ab. In `architektur/zustaende.json` stehen die Beziehungen zwischen den stabilen IDs.

```json
{
  "version": 1,
  "objects": {
    "BESTELLUNG": {
      "owner": "kasse", "writers": ["BUCHEN"], "readers": ["VERSENDEN"], "guards": ["ZAHLUNG"],
      "purposes": {
        "writers": {"BUCHEN": "Bezahlte Bestellung zum Versand freigeben"},
        "readers": {"VERSENDEN": "Aus der Freigabe den Versandauftrag erzeugen"},
        "guards": {"ZAHLUNG": "Freigabe ohne bestätigte Zahlung verhindern"}
      }
    },
    "VERSANDSTATUS": {"owner": "lager", "writers": ["VERSENDEN"], "readers": ["ANZEIGEN"], "guards": []}
  }
}
```

Jeder Zustand hat einen Eigentümer aus `parents` und alle drei Listen mit IDs aus `requirements`. Mindestens ein Schreiber ist erforderlich. Mehrere Schreiber, Leser oder Schutzregeln und mehrere Rollen derselben ID sind möglich. Eine beobachtende Funktion ist ein Leser. Die Reihenfolge der Beteiligten in einer Liste spielt keine Rolle. Gestalte Zustands- und Anforderungs-IDs unterscheidbar. Bei Namensgleichheit startet eine Suche beide Wege. Fachliche Schritte und Reihenfolge bleiben bei der Anforderung unter `transitions`.

Beschreibe in `purposes` je Zustand, Rolle und ID, wozu der Beteiligte den Zustand nutzt oder schützt. Das Feld ist in v1 pro Objekt optional. Sobald es vorhanden ist, braucht jede genannte ID für jede ihrer Rollen genau einen nichtleeren Text ohne äußere Leerzeichen. Eine leere Rolle darf dort fehlen. Zusätzliche Rollen oder IDs und fehlende Zwecke sind Zuordnungsfehler. Auch bei älteren Einträgen wie `VERSANDSTATUS` den Zweck beim Eigentümer prüfen.

Die passende Datei `architektur/wirkung.json` kann so aussehen. Jede genannte Belegdatei enthält die zugehörige ID als eigenständiges Wort und die überprüfbare Zusage. Verknüpfe vorhandene Implementierungen und Tests über exakte Pfade ab Git-Wurzel.

```json
{
  "version": 1,
  "parents": {"shop": null, "kasse": "shop", "lager": "shop", "web": "shop"},
  "requirements": {
    "BUCHEN": {"owner": "kasse", "ref": "architektur/kasse.md", "requires": ["ZAHLUNG"]},
    "ZAHLUNG": {"owner": "kasse", "ref": "architektur/kasse.md", "requires": []},
    "VERSENDEN": {"owner": "lager", "ref": "architektur/lager.md", "requires": []},
    "ANZEIGEN": {"owner": "web", "ref": "architektur/web.md", "requires": []}
  },
  "files": {
    "kasse.py": ["BUCHEN", "ZAHLUNG"],
    "lager.py": ["VERSENDEN"],
    "web.py": ["ANZEIGEN"],
    "tests/versand.py": ["VERSENDEN", "ANZEIGEN"]
  },
  "symbols": {}
}
```

## Ausführen

Rufe das [Werkzeug](../tools/zustandswirkung.py) in der Git-Wurzel mit vertrauenswürdigem Python ab 3.11 und Git über einen absoluten PATH-Eintrag außerhalb des Projekts auf. Das Beispiel nimmt zwei aufeinanderfolgende Commits. Für eine Lieferung verwende die festgelegte Basis des gesamten PR und den tatsächlichen Lieferstand.

```powershell
$tool = '.agentenkatalog/setups/architektur/tools/zustandswirkung.py'
$B = git rev-parse HEAD^
$I = git rev-parse HEAD
python -I -B $tool $B $I
python -I -B $tool $B $I BESTELLUNG ZAHLUNG
python -I -B $tool $I $I ANZEIGEN
```

Nur vollständige lokale Commit-IDs zulassen. Das Werkzeug liest Git-Bäume und Blobs ohne Checkout, Netzwerktransport oder Ausführung von Projektcode. Index und Arbeitsstand bleiben außen vor. Weitere IDs ergänzen den Diff. Bei identischen Ständen dient der Aufruf als Suche.

## Ergebnis lesen

1. Gleiche `B`, `I` und `changed` mit der Lieferung ab. Ein Umzug erscheint als Entfernung und Neuanlage. Moduswechsel zählen mit. Jede geänderte Datei aktiviert je Stand alle an diesen Pfad gebundenen Anforderungen, auch bei gemeinsamem Test, mehreren Symbolen oder gemeinsamer Belegakte. Änderungen an Anforderungen, Eltern, Beziehungen, Bindungen und Zustandsobjekten starten eigene Prüfwege. Ein entfernter Verweis ist in B sichtbar.
2. Folge in `effects` je `side` getrennt den Kanten `from`, `kind`, `to`. Überprüfe beispielsweise bei einer Änderung an `kasse.py` den Weg `BUCHEN → BESTELLUNG → VERSENDEN → VERSANDSTATUS → ANZEIGEN` an den Originalen. Schreiber und Schutzregeln führen zum Zustand, von dort alle drei Rollen zu weiteren Wirkungen. Eine gemeinsame Schutzregel kann mehrere Zustände erreichen. Zustandszyklen enden beim erneuten Besuch. Ein geänderter reiner Leser wie `ANZEIGEN` zieht seinen gelesenen Zustand und dessen andere Leser nicht hinzu.
3. Ein betroffenes Kriterium führt zu seinen Verbrauchern (`consumer`). Voraussetzungen (`requires`) liefern nur Kontext mit Belegen und Eigentümern. Zusätzliche fachliche Bereichsbeziehungen aus `relations` erweitern die Prüfung in beide Richtungen. Prüfe, welche Kriterien des Nachbarbereichs tatsächlich betroffen sind. Bloß gemeinsame Eltern erzeugen keine zusätzliche Wirkung.
4. `ids` enthält alle Prüfkandidaten samt Voraussetzungen, `states` die erreichten Zustände, `files` die zugehörigen Artefakte einschließlich Belegakten und `owners` die Eigentümer mit allen Eltern. Die Listen vereinigen beide Seiten. Ihre Sortierung ist keine Prüfungsreihenfolge. Verfolge `parent`, `reports_to` und `contained_by` vom Kind zu allen Eltern. Gib die Pfade beider Stände, Gegenproben und offenen Punkte an die [Wirkungsprüfung](../skills/wirkungspruefung/SKILL.md) zurück. Beim PR prüft jeder betroffene Eigentümer vor seinen Eltern bis zur jeweiligen Solution.

## Unabhängige Probe je Zustand

Für erreichte Zustände mit `purposes` an mindestens einem Stand zeigt `probes` je `side` und `state` die beteiligten IDs mit ihrem Zweck. Kombiniere innerhalb einer Zeile jeden Schreiber mit jedem Leser und prüfe die Schutzregeln dazu. Zwei Schreiber und zwei Leser ergeben vier zu prüfende Wege. Kläre am Original, welche tatsächlich möglich sind. Halte auch ausgeschlossene Wege mit Grund fest. Bei leerem `readers` suche nach fehlenden Verbrauchern. Ohne erfasste Zwecke bleiben die bisherigen Berichte unverändert. Verfolge dann dieselben Wege über `effects`.

Ein geänderter Zweck allein öffnet beide Prüfwege, auch bei unverändertem Code. `purpose_changes` nennt Zustand, Rolle, ID und Texte an `B` und `I`. `null` bedeutet, dass für diese Zuordnung kein gültiger Text vorliegt. Prüfe Aufnahme, Entfall und Bedeutungswechsel am Lastenheft. Eine Textänderung allein belegt keinen Verhaltensfehler.

Leite das erwartete Ergebnis unabhängig von der geänderten Implementierung und ihren Tests ab. Prüfe etwa, dass eine bestätigte Zahlung den Versand ermöglicht und dieselbe Bestellung ohne Bestätigung keinen Versandauftrag erzeugt. Gib Stand, Eingaben, beobachtete Wirkung und Abweichungen an den zuständigen Eigentümer zurück.

## Offene Nachweise

Exit **0** bedeutet, dass im deklarierten Ausschnitt keine Lücke erkannt wurde. Exit **1** meldet `gaps`, auch außerhalb der Suche. Weder der Graph noch der Exit erteilen eine Freigabe. Gleiche die Zuordnungen unabhängig mit Aufrufern, Quelltext, Tests und externen Verbrauchern ab. Die Prüfung kann eine fachlich falsche, formal gültige Zuordnung oder ein nie erfasstes Zustandsobjekt übersehen. Ein gültiger Hash belegt allein die gebundenen Bytes.

Nur die exakten Einträge aus `reviewable` innerhalb von `gaps` kommen für eine belegte Einzelklärung am selben `B..I` infrage. Halte je Meldung den zuständigen Prüfer, den Befund, die Originalstelle und die Zustimmung fest. Die Meldung bleibt im Bericht.

- **Erstaufnahme.** Fehlt in B die Zustandsdatei oder fehlen dort beide Indizes, rekonstruiere den früheren Prüfweg am Original. Ungebundene Produktänderungen bleiben offen.
- **Historische Dateibindungen.** Bei `repairs` gilt die [Einzelprüfung am Original](../../../shared/knowledge/altbindungen.md) je Pfad, ID und Eigentümer. Prüfe jede darin genannte Entfallmeldung ebenfalls auf diesem Weg. `routes` liefert mögliche heutige Prüfpfade. Eine früher ungebundene Dokumentation verlangt die Prüfung auch ihrer alten Leser. Eine gleichnamige Neuanlage verlangt den eigenen Herkunfts- und Wirkungsbeleg.
- **Symbolbindung.** Prüfe jede Deklaration und gegebenenfalls ihren Fingerabdruck zusätzlich mit [wirkung.cjs](wirkung.md). Die Python-Analyse arbeitet auf Dateiebene. Sie lädt keinen Compiler und ermittelt keine Aufrufbeziehungen.
- **Entfall.** Kläre jede weggefallene Anforderung, Bindungs-ID, Zustandsrolle und jedes entfernte Objekt einzeln mit dem Verantwortlichen. Entfällt ein Zustand ganz, belege den Entfall des Objekts und zusätzlich jede frühere Rolle je ID. Auch der Verlust nur einer ID bei unverändertem Dateihash zählt. Prüfe verbliebene Verbraucher, autorisierte Nachfolge und [Lebenslauf](archiv.md). Nur eine eindeutige Paarung von gelöschter und neu angelegter Datei mit denselben Bytes und derselben ID gilt als Umzug einer Dateibindung.
- **Vorhabenakte.** Prüfe die ungebundenen Akten unter `.scratch/<slug>/` gesondert. Berücksichtigt werden `issues/NN-<slug>.md`, `aenderung.md`, `aenderung/NN.md`, `plan.json`, `spec.md` und `map.md`. Die Nummer hat mindestens zwei Ziffern. Ein Slug beginnt mit einem kleinen lateinischen Buchstaben oder einer Ziffer und darf zusätzlich Bindestriche enthalten.

Für alle übrigen Meldungen ist die Ursache zu beheben. Dazu gehören ungültige Konfigurationen, fehlende Zielindizes, ungültige oder unbekannte IDs, Zyklen in Eltern oder Voraussetzungen, fehlende Referenzen, ungebundene Produktpfade, veraltete Dateifingerabdrücke und nicht lesbare Git-Objekte. Versioniere die Korrektur mit den betroffenen Akten und wiederhole die Prüfung am neuen Stand.
