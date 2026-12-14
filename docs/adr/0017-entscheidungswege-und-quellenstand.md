# 0017 · Recherche, gemeinsame Entscheidungen und Ticketfreigabe

Entschieden am 12. Dezember 2026. Ergänzt 0003, 0004, 0006, 0008 und 0014. Bei Überschneidung gilt dieser Stand.

## Quellenentscheidung Q17

[https://github.com/mattpocock/skills](https://github.com/mattpocock/skills) von `1fffdf0c54d934d4cde43044cdf7477ec5284dfd` auf `8497ce434abe59d36dc159ef47d46b4f84912c4f`. Ein Verbleib am alten Stand würde die Präzisierung der Kartenpflege und die Kontrolle unrealistischer Testdoubles den lokalen Rollen aufbürden. Eine zweite Plugininstallation könnte eine andere Fassung aktivieren. Wir wählen die kontrollierte Kopie wie in 0009. Lizenz, Aufrufrechte, aktivierte Skills und lokale Trackergrenze bleiben. Keine fremden Skripte oder Dienste starten. Die Auswahl der Manifeste bleibt erhalten, die lokalen Aufrufregeln werden präzisiert. Kopien älterer Projektvorlagen nur per Drei-Wege-Abgleich fortschreiben.

In der gebundenen Auswahl änderten sich sechs Dateien unter `skills/` ohne Zu- oder Abgang. Von zwölf betroffenen Pfaden im gesamten Quellrepository bleiben drei Changesets, eine Notiz und die beiden fremden Projekteinstiege außerhalb der Auswahl. [#1585](https://github.com/mattpocock/skills/pull/1585) präzisiert die Rubrik der Entscheidungsverweise in Wayfinder und drei Trackeranleitungen. [#1580](https://github.com/mattpocock/skills/pull/1580) fordert eine eigenständige Grundlage für Testdoubles. [#1480](https://github.com/mattpocock/skills/pull/1480) korrigiert die Anzahl der Zugänge im lokal ersetzten Router. [#1577](https://github.com/mattpocock/skills/pull/1577) und die Rücknahme [#1578](https://github.com/mattpocock/skills/pull/1578) liefern zusammen keine neue aktive ADR-Vorgabe. Zuordnung aus Commit-Texten und Dateivergleich. Die Bewertung ist unsere Ableitung. Motive der Maintainer sind damit nicht belegt.

## Wann welche Entscheidung gilt

Alle Originalpfade beginnen am obigen Commit unter `skills/`. Die Gruppe `engineering/` gilt, wo keine Gruppe genannt ist. Jedes Kürzel bezeichnet eine eigenständig neu zu prüfende Entscheidung.

| ID | Quelle | Voraussetzung, Anpassung und Grund | Abhängigkeit und Nachtest bei Änderung |
| --- | --- | --- | --- |
| G17 | productivity/grill-me, grill-with-docs, productivity/grilling, domain-modeling, jeweils SKILL.md | Ein Einstieg ordnet den Auftrag ein. Die Wrapper enthalten nur Aufrufe. Manifestpfade überbrücken fehlende native Verschachtelung. Der gemeinsame Wortschatz und die Architekturantwort stehen vor der abhängigen Frage. | Q17, R17. Bei geänderten Triggern Interview mit und ohne Bestand und geerbte Regel erneut prüfen. |
| R17 | research/SKILL.md, wayfinder/SKILL.md, setup-matt-pocock-skills/issue-tracker-local.md | Auch kleine technische Lücken benötigen die gleiche Primärquellenarbeit. Der bestehende Rechercheur übernimmt den einen Hintergrundauftrag. Der Eigentümer beurteilt Reichweite und Konsequenz. | Q17. Bei Änderung an Ausgabe, Karte, Quellen oder Delegation die widersprüchlichen Schemafassungen und den Rückweg zur Richtlinie wiederholen. |
| A17 | codebase-design/SKILL.md, improve-codebase-architecture/SKILL.md | Kleine stabile Schnittstellen und gekapseltes Verhalten unabhängig von Sprache prüfen. Eine Softwarekomponente kann mehreren Systemen dienen. Jedes betroffene System stimmt zu. | G17, R17. Bei anderem Modulbegriff gemeinsame Zustände und Verbraucher ohne Aufrufkante prüfen. |
| T17 | to-spec/SKILL.md, to-tickets/SKILL.md Schritte 3–5 | Ein früherer positiver Entwurf deckt keine neuen Folgen ab. Ein einziger geprüfter Entwurf mit Kurz- und Detailansicht vermeidet abweichende Zuschnitte. Nur ausdrückliche Delegation ersetzt in Schritt 4 die Nutzerbestätigung der Aufteilung. | G17, A17. Bei Änderung an Freigabe, Status oder Schablone Detailnachfrage, Ablehnung, geänderten Stand und die drei Modi testen. |
| L17 | implement/SKILL.md, implement-spec/SKILL.md, tdd/SKILL.md, code-review/SKILL.md | Ein Ticket je Implementierer. Die beiden unabhängigen Prüfungen decken die Systemzustimmung und die Gesamtentscheidung der Solution nicht ab. Deshalb getrennte Originale vor und nach dem Bau. | T17. Bei anderer Parallelisierung oder Prüfachse alte Zusagen, Fehlerfälle, Abgleich und Veto am Lieferdiff wiederholen. |

## Warum der lokale Zusatz nötig ist

Bei der Preisabfrage war eine knappe Rückfrage möglich. Es gab aber weder drei verbindliche Sichten auf denselben Plan noch eine maschinelle Bindung an die Entscheidung. Am Stand 926c0e9 lieferte `tickets.py frontier` für einen gemeinsamen Snapshot mit einer fehlenden Zustimmung `01 frei`. Eine Kurzansicht gab es nicht. Der bisherige Wirkungsgraph folgte je Eigentümer nur einem Elternpfad. Konfiguration allein schließt diese Lücken nicht. Deshalb erweitern wir die vorhandenen Werkzeuge, Rollen und Vorlagen. Es gibt keinen zweiten Interview- oder Recherchemechanismus.

Bei Quellenwechsel erst den Einzelbaustein, das Zusammenspiel und lokale Konfiguration prüfen. Dann nach einer bestehenden Lösung in neuen Ständen suchen. Für jede betroffene ID und deren Verbraucher die alte Pflicht gegen neue Fundstellen, Voraussetzungen und Prüfungen halten. Bei Umzug, Teilung oder Zusammenlegung auch Nachfolger unter anderem Namen untersuchen. Ohne Beleg bleibt die Zuordnung offen. Kompatible Verbesserungen nach Regression übernehmen und überflüssige lokale Abweichungen entfernen. Konflikte und Migrationen mit Beleg und Rückweg entscheiden.

## Nachprüfung T17 und G17

Im ersten Durchlauf hielt die Rolle den Umbau korrekt zurück, nannte bei fehlendem Zugang aber keinen ausdrücklichen Rechercheauftrag. Außerdem lehnte der Planabgleich die nummerierte Überschrift der Originalvorlage ab. Daher fordert die Rolle bei fehlendem Zugang den Auftrag mit Frage und Rückweg. Der Parser akzeptiert die Originalüberschrift nur mit passender Nummer und erkennt doppelte Steuerfelder. Die alte unnummerierte Form bleibt lesbar. Die Quellenprüfung erprobt zusätzlich die Aufteilung eines Skills in zwei Nachfolger.

Beim Nachlauf beschrieb der Lotse den Musterwechsel in freier Sprache. Das erschwert den Abgleich von Kurz- und Detailansicht. Die Ausgabefrage nennt deshalb die genaue Schreibweise je Ebene. Außerdem erhält die Solution den Verweis auf die sechs Prüffragen direkt mit dem Auftrag. Im ersten Preisfall musste sie ihn nachfordern.

## Nachprüfung A17

Der unabhängige Abgleich fand einen verlorenen Wechsel der Beziehung. Über einen gemeinsam gelesenen Zustand fand das Werkzeug den Leser, aber nicht mehr die auf dessen Kriterium aufbauende Exportpflicht. Die Suche arbeitet jetzt die neu erreichten Abhängigkeiten über Code, Kriterium und Bereich erneut ab. Reine Zuordnungen bleiben Kandidaten. Pauschal alle Symbole eines Bereichs als geändert zu behandeln zog unbeteiligte Aufrufer hinzu. Der Nachtest prüft daher Export, nachgelagerten Code und Beobachter gemeinsam mit der Abgrenzung von Geschwistern. T17 zeigt zusätzlich auch in der knappen Werkzeugansicht den ADR-Verweis.

Die Ausgabe im Preisfall wiederholte unveränderte Zusagen als identisches Vorher und Nachher. Die Kurzansicht nennt für diese nur die ID. In den Details stehen der volle Text einmal, die Basis, die Abfolge und die Begründung für ausbleibende Signale. Der Plan und seine Freigabekennung bleiben gleich.
