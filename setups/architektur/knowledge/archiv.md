# Das Archiv im Zielprojekt

Der Projekteinstieg verweist auf `architektur/README.md`. Bei einer bestehenden Architekturablage kann er ihren vorhandenen Pfad nennen. Vorhandene normative Spezifikationen und ADRs behalten ihren Eigentümer und werden verlinkt. Die Vorlagen unten sind Kopiervorlagen für das **Zielprojekt**.

Beginne bei Karte und Eigentümerakte. Nutze im Interview die [gezielte Suche](suche.md). Finde weitere Verbraucher mit der Projektsuche und den Links der Originalakten. Suchindizes dürfen Fundstellen vorschlagen. Prüfe tragende Aussagen am zugänglichen Original für den erfragten Git- oder Arbeitsstand. Prüfe nach Umzug, Löschung oder Rechtewechsel erneut, welche Treffer diesen Stand belegen. Für die Verknüpfung von Kriterien, Zustand, Code und Prüfern nutze den [Wirkungsindex](wirkung.md).

## Karte

Die oberste Seite nennt die Produkte mit ihrem Zweck und der zuständigen Solution. Darunter führt eine kurze Tabelle zu den Systemen und ihren wichtigsten Komponenten. Die Detailnavigation liegt jeweils beim Elternbereich. In einem Portfolio führt die Enterprise-Sicht zu den Solutions. Bei getrennten Repositories enthält die Referenz Repository, Pfad und abgestimmte Revision. Ein Produkt darf mehrere Systeme nutzen.

Halte eine externe Zusage am lokalen Kriterium fest. Muster `APP → planer-api | <voller Commit> | architektur/bereiche/api/lastenheft.md | API-2`. Das Kürzel bezeichnet das vereinbarte Repository. Lokale Ordner und Zugangsdaten gehören nicht in die Akte. Öffne nur bei betroffener Zusage den benannten Beleg im freigegebenen Partner-Checkout, etwa mit `git -C <Partner> show <Commit>:<Pfad>`. Prüfe ID, Geltung und Änderungen seit diesem Stand. Ohne Original bleibt die Fremdaussage offen. Bei Vertragswechsel prüft jede Seite ihre Pflichten am eigenen Stand, dokumentiert Nachfolge und vereinbart mit dem gemeinsamen Verantwortlichen die neue Revision.

| Bereichs-ID | Art und Mandat | Eltern-ID | Zuständige Instanz und Lastenheft |
| --- | --- | --- | --- |
| beispiel | Solution · fachliches Ergebnis für das Produkt | Wurzel | Solution Architect · Link auf `bereiche/beispiel/lastenheft.md` |

## Anforderungsbaum

Führe vom Produktziel über die Nutzerfunktion zur stabilen Kriterien-ID und ihrem Eigentümer. Zeige auf der Karte nur den Einstieg. Verlinke weitere Ebenen beim jeweiligen Eigentümer. Zu einer gemeinsamen Zusage gehören ein führendes Original und Verweise aller Beteiligten. Erhalte bestehende IDs und maßgebliche Projektakten. Das Lastenheft verknüpft Entscheidung, Stand, Nachweis und Rückweg. Der Anforderungsbaum erklärt das fachliche Ziel. `parents` im Index beschreibt Mandate und `requires` fachliche Abhängigkeiten. Keine dieser Beziehungen ersetzt die anderen.

## Bereichsordner

Jeder eigenständig delegierte Bereich hat eine zeitstabile Kennung und einen eigenen Ordner, gewöhnlich `architektur/bereiche/<id>/`. Die Instanz ist durch Rollenvertrag, Kennung und Mandat identifizierbar. Neue Sitzungen nehmen dasselbe Mandat auf. Der Ordner bleibt bei einem Wechsel der Ebene adressierbar. Die Wurzelsolution hat ebenfalls ein Lastenheft. Bei einer einzigen Solution genügt ein Link von der Karte dorthin.

Halte am Anfang jeder Akte eine Kurzsicht mit Zweck, Zuständigkeit, geltenden Regeln, wichtigsten Beziehungen und Detailverweisen. Bei gemeinsamer Komponente führt ein Eigentümer dieselbe ID und verlinkt alle weiteren Systeme. Jede betroffene Instanz prüft ihren Teil. Führe fachliche Zustände einmal beim Eigentümer. Halte je Zustand Bedeutung, erlaubte Übergänge, Auslöser, Invarianten, Leser, Schreiber, Beobachter und Gültigkeit fest. Verlinke technische Repräsentationen einschließlich Flags, Migration und Fehlerproben. Prüfe auch geplante Nutzungen ohne Codekante.

Bewerte einen Baustein an der kleinen stabilen Schnittstelle, der dahinter gekapselten Verantwortung und der beobachtbaren Probe. Erhält ein anderer Zuschnitt die Zusagen mit weniger Kopplung? Prüfe dies unabhängig von Sprache und Framework.

| Ebene | Detailtiefe des Lastenhefts |
| --- | --- |
| Enterprise | Gemeinsame Verträge, beteiligte Solutions und ihre Ausnahmen |
| Solution | Produkte, Nutzerziele, Systemgrenzen und übergreifende Qualitätsziele |
| System oder Subsystem | Aufgaben, Datenhoheit, externe Verträge, Betrieb und innere Bausteine |
| Komponente oder Unterkomponente | Delegierte Funktion, konsumierte Verträge, konkrete Kriterien, Code und Tests |

Eine View, ein Backendservice, ein Framework oder eine Datenbank kann Teil einer bestehenden Einheit, eigene Komponente oder eigenständiges System sein. Prüfe Isolation, Änderungsverantwortung, Komplexität, explizite Verträge und Lebenszyklus. Eigenes Deployment ist ein Indiz. Halte für einen Grenzfall den ausschlaggebenden Befund fest.

## Zuschnitt im laufenden Projekt

- **Belassen.** Ein bestehender Bereich trägt das Feature, solange Mandat und Verträge passen. Auch eine einzelne Funktion kann eine eigene Zuständigkeit mit externem Vertrag, Datenhoheit oder eigenem Lebenszyklus tragen.
- **Teilen.** Prüfe getrennt veränderliche Aufgaben, Verträge und Verantwortliche. Gib neu delegierten Bereichen eigene IDs. Plane trennbare Lieferabschnitte, Verbraucherübergang, Nachweise und Rückfall. Eine bestehende Instanz kann ihren verbleibenden Auftrag unter derselben ID fortführen.
- **Zusammenführen.** Prüfe nach Löschung die verbleibende Aufgabe, ihren tatsächlichen Aufrufer und das Zielmandat. Ist sie intern und passt fachlich zum Ziel, kann sie dorthin wechseln. Halte die fortgeltende Zusage samt Verbraucherprüfung fest.
- **Verschieben.** Bei gleichem Mandat folgt die Bereichs-ID dem Bereich. Der neue Pfad und der bisherige Einstieg verweisen aufeinander.

Der zuständige Elternarchitekt entscheidet nach den Befunden der betroffenen Eigentümer. Umfang und Zeilenzahl liefern Anlass zur Prüfung. Ausschlaggebend sind Verträge, tatsächliche Aufrufer und die sinnvolle Zuständigkeit.

## Vorlagen und Lebenslauf

Übernimm für neue Bereiche [das Lastenheft](lastenheft.md) und für eine wesentliche Entscheidung [die Entscheidungsvorlage](entscheidung.md). IDs sind auch bei neuen Namen eindeutig. Erfasse Ergebnisse je Kriterium. Ein Link auf die Entscheidung genügt in den mitbetroffenen Bereichen. Bei einem bereits geregelten lokalen Fix genügt die aktualisierte Ist-Zeile mit Prüfbeleg.

- **Ersatz oder Teilablösung.** Alter Eintrag bleibt lesbar. Ergänze neue ID, ersetzte Klauseln, Gültigkeit ab/bis Produktstand und Gegenlink. Unberührte Klauseln behalten ihren Geltungsbereich.
- **Umzug oder Hochstufung.** Der gemeinsame Elternarchitekt klärt altes und neues Mandat mit Betroffenen. Die Bereichs-ID bleibt erhalten. Das erweiterte Mandat gilt ab dem dokumentierten Entscheid des zuständigen Elternbereichs. Prüfe, welche bisherigen Stellungnahmen diesen neuen Geltungsbereich tatsächlich abdecken. Bewahre alte ADRs und möglichst den Ordner. Halte alte und neue Eltern-ID, Art, Grund und Versionsbezug im Lebenslauf fest. Muss der Ordner umziehen, nutze einen nachvollziehbaren Git-Move und hinterlasse am bisherigen Einstieg einen Verweis. Aktualisiere Eltern, Kinder, Nachbarn, Verbraucher und Karte im selben Änderungssatz.
- **Teilung oder Zusammenführung.** Mappe je betroffenem Kriterium ursprünglichen und aktiven Eigentümer, Nachfolgerpfad, Originalquelle, Beschluss und Gültigkeit ab Produktstand. Ein fortgeltendes Kriterium behält seine ID und hat je Stand genau einen aktiven Pflegeeigentümer. Die alte Akte kennzeichnet stillgelegte Mandate und verlinkt alle Nachfolger. Historische Belege bleiben an ihren Stand gebunden. Eine fachliche Zusage endet mit ihrer dafür autorisierten Ablösung oder Entfernung.
- **Entfernung.** Halte letzten gültigen Stand, Grund, überprüfte verbleibende Aufrufer und Nachfolge fest. Bei ersatzlosem Ende schreibe ausdrücklich „eingestellt ohne Nachfolger“. Ein verlinkter Archiveintrag mit Entscheidungen und früheren Kriterien bleibt über die Karte auffindbar.
- **Parallele Arbeit.** Vor dem Schreiben den aktuellen Aktenstand erneut lesen und mit der geprüften Revision abgleichen. Ergänze neue Befunde mit Stand. Kläre widersprechende parallele Entscheidungen beim zuständigen Eigentümer. Gleiche Rückmeldung zum gleichen Diff aktualisiert den vorhandenen Eintrag.

## Rechercheakten

Führe wiederverwendbare Recherche und relevante Zwischenbefunde versioniert beim Eigentümer, etwa unter `recherchen/<id>.md` im Bereichsordner. Nutze die [Rechercheakte](rechercheakte.md) und verlinke sie im zugehörigen ADR. Bis zum Entscheid führt das Lastenheft zur offenen Akte. Halte externe Belege, fachlichen Beschluss und geprüftes Ist getrennt.

Gleiche vor Wiederverwendung die Frage, Zielrevision, Verträge, verwendete Versionen und Quellenfassung ab. Eine weiterhin unklare Akte oder neue relevante Fassung öffnet die betroffene Frage erneut. Bewahre frühere Befunde mit Geltungsgrenze und Nachfolge.
