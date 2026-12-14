# Einen Baustein einordnen

Ein **Setup** ist eine auswählbare Arbeitsumgebung. Sein Manifest benennt Zweck, Einstiegsrolle, weitere Bausteine und bei Bedarf konkrete Übergaben. Ein **Agent** verantwortet ein Ergebnis. Ein **Skill** beschreibt einen wiederholbaren Arbeitsablauf. Eine **Capability** bezeichnet den dafür benötigten Zugriff oder eine Fähigkeit der Laufzeit. Ein **Tool** führt eine Operation aus. **Wissen** liefert Fachmaterial oder Quellen. Ein **Szenario** macht eine Verhaltenserwartung überprüfbar.

| Pfad unter `shared/` oder `setups/<name>/` | Inhalt |
| --- | --- |
| `agents/<rolle>/AGENT.md` | Auftrag mit Eingabe und Ergebnis, nummerierter Ablauf, Kriterientabelle und kurze Abschlusscheckliste |
| `skills/<fähigkeit>/SKILL.md` | Ordner im Agent-Skills-Format mit Name, Beschreibung und Anleitung, bei Bedarf mit Skripten oder Referenzen |
| `capabilities/` | Benötigte Laufzeitfähigkeit, Umfang und beobachtbares Verhalten bei fehlendem Zugriff |
| `knowledge/` | Fachwissen, Quellen und Konventionen, die ein Agent gezielt lesen kann |
| `tools/` | Ausführbare Werkzeuge oder eine Anleitung zur Anbindung eines benötigten Dienstes |
| `scenarios/<fall>.toml` | Eine reproduzierbare Ausgangslage mit Nutzerauftrag und beobachtbarem Soll je Kriterium |

Lege use-case-spezifische Bausteine im Setup ab. Verschiebe eine gemeinsam benötigte Implementierung nach `shared/` und stelle ihre Verbraucher gemeinsam um. Ein Setup darf eigene und geteilte Bausteine verwenden. Zwei fachlich verschiedene Varianten können so nebeneinander laufen. Abweichungen erhalten einen eigenen Pfad.

## Manifest und Übergabe

Wähle Bausteine anhand einer konkreten Verwendung im Ablauf oder in einem Szenario. Deklariere auch gemeinsam genutzte Laufzeitabhängigkeiten, damit die Auswahl der Prüfläufe bei einer Änderung alle Verbraucher erreicht.

Das Manifest ist `setups/<name>/setup.toml`. Alle Bausteinpfade verwenden `/` und starten an der **Katalogwurzel**, auch in einem eingebundenen Projekt. `purpose`, `entry` und `scenarios` sind Pflicht. `skills`, `capabilities`, `knowledge` und `tools` sind bei Bedarf Listen konkreter Dateien. Abhängige Dateien eines Skills liegen im selben Skill-Ordner. Beschreibe die benötigte Laufzeit, Zugangsvoraussetzungen und den Aufruf eines Tools dort, wo es benutzt wird. Die tatsächlichen Zugriffsrechte bestimmt die Zielumgebung.

Jeder Eintrag in `[[delegates]]` benennt mit `agent` die Rolle, mit `when` den Auslöser, mit `input` die Übergabe und mit `output` die erwartete Rückgabe. Der Hauptagent übergibt dem verfügbaren Unteragenten den Rollenpfad und genau diesen Auftrag. Er prüft die Rückgabe und verantwortet das Gesamtergebnis. Fehlt ein erforderlicher unabhängiger Lauf, benennt er ihn im Abschluss als fehlenden Nachweis.

Jeder Eintrag in `[[partners]]` benennt mit `setup` das Manifest eines **anderen** Setups, dazu `when`, `input` und `output` wie bei einem Delegaten. Die Rolle beauftragt die Einstiegsrolle des Partners in eigener Instanz. Dessen Rollen und Skills bleiben in seinem Setup und werden hier weder verlinkt noch ausgewählt. Eine Änderung am Partner zählt bei `--affected` auch für das abhängige Setup. [Beschluss](../../docs/adr/0006-architektur-als-partnersetup.md)

## Originale einer fremden Quelle

Bytegleiche Skills einer fremden Quelle liegen unter `upstream/<quelle>/`. Daneben stehen drei Katalogdateien: `herkunft.toml` mit URL, Lizenz und ausgewählten Pfaden, `bestand.json` mit Commit, Entscheidung, Verlauf und der Git-Blob-ID jeder Datei, `zuordnung.toml` mit einem Eintrag je Skillordner. Ein Original wird nie bearbeitet. Eine abweichende Regel steht im lokalen Baustein, der es aufruft, oder ersetzt es als Anpassung oder Inspiration. Es gilt Projektregel vor Katalogregel vor Original. [Beschlüsse](../../docs/adr/0002-herkunftsklassen-und-vorrang.md)

Ein Manifest wählt Originale im Feld `upstream` als Pfade der Form `upstream/<quelle>/<ordner>/SKILL.md`. Rollen und Skills verlinken sie im `## Ablauf` wie jeden Skill. Der Katalogcheck prüft für jede Quelle Bestand und Zuordnung, für jedes Manifest die verlinkten Originale und die Originale, die ein gewähltes Original in einem Satz mit „Skill tool“ beim Namen aufruft. Ein Original behält seine Gliederung. Benannte Ausgänge prüft der Check dort nicht.

`python shared/tools/herkunft.py vergleichen <quelle> --commit <Commit>` nennt die Unterschiede zu einem anderen Stand. `uebernehmen` schreibt ihn nur mit einem Record unter `docs/adr/`, der Commit und Quelle nennt.

## Skills im Workflow verknüpfen

Die Rolle trägt die Verantwortung für ihr Endergebnis. Eine Skill-Übergabe im Abschnitt `## Ablauf` führt dieselbe Rolle aus. Verlinke am jeweiligen Schritt mit einem normalen Markdown-Inline-Link auf die `SKILL.md` des Ziels. Der Pfad beginnt am Ordner der verlinkenden Datei. Benenne Auslöser, Eingabe und erwartete Rückgabe am Link. Lade den Folgeschritt, sobald sein Zweig gewählt ist.

So kann der aufrufende Schritt in der Laufbewertung aussehen.

```markdown
1. Bei Rohdaten nutze den [Belegabgleich](../belegabgleich/SKILL.md) mit Soll und Laufartefakten. Verwende seine Einzelbefunde für die Entscheidung.
```

Ein Entscheidungs-Skill führt seine benannten Rückgabewerte unter `## Ausgänge` auf, je Stichpunkt ein Name in Backticks und seine Bedeutung. Der nummerierte Aufrufschritt führt jeden Wert ebenfalls in Backticks und ordnet ihm den Weiterweg zu. So kann derselbe gemeinsame Skill in zwei Setups unterschiedliche Folgen haben. Die Laufbewertung liefert etwa `freigeben` oder `zurückhalten`. Fehlende Belege führen zu `zurückhalten` mit der konkreten Lücke. Der Katalogcheck prüft die Nennung der Werte im Aufrufschritt. Die Szenarien prüfen die fachliche Wahl und ihre Folgen.

Jeder eigene Skill beschreibt ein nachprüfbares Ergebnis, einen nummerierten `## Ablauf` und wenige Fragen unter `## Abschlussfragen`. Der Katalogcheck erkennt dieses Format an einem der Abschnitte `Ablauf`, `Ausgänge` oder `Abschlussfragen`. Bereits übernommene Skills mit eigener Gliederung können diese behalten. Ihre Rückgabe prüft der Aufrufer im Szenario.

Bei der Rückgabe erhält der Aufrufer je Abschlussfrage einen Stichpunkt mit Ja oder Nein und Beleg. Die aktive Rolle fasst die für den Nutzer entscheidenden Befunde in ihrer eigenen Checkliste zusammen. Fehlt eine benötigte Eingabe oder ein aktives Ziel, gib die konkrete Lücke zurück und bearbeite die davon unabhängigen Schritte weiter.

Das Setup wählt in `skills` alle erreichbaren Zielskills einschließlich bedingter Folgeschritte. Geteilte Rollen und Skills verwenden geteilte Ziele. Ein lokaler Baustein kann geteilte Skills und Skills aus seinem eigenen Setup aufrufen. Die Rückgabe geht an den Aufrufer. Wiederholungen steuert der zuständige Workflow mit einer beobachtbaren Abbruchbedingung. Ein Aufrufzyklus ist ein Katalogfehler.

## Rolle und Szenario hinzufügen

Wenn eine Regel von aktuellem Anbieterverhalten abhängt, prüfe sie an einer datierten Primärquelle und möglichst am verwendeten Einstieg. Notiere Quelle, Datum und die daraus abgeleitete lokale Entscheidung. Vorgefundene Skills können den Entwurf anregen.

1. Halte unter `## Kriterien` je ID die beobachtbare Wirkung fest. Behalte eine ID bei, solange diese Wirkung gleich bleibt. Bündle unter `## Abschlussfragen` alle entscheidenden Kriterien in wenigen Ja/Nein-Fragen. Ja beschreibt den angestrebten Zustand. Die Rolle wählt einen geeigneten Prüfweg.
2. Lege pro Fall eine TOML-Datei an. `agent` bezeichnet den Rollenpfad, `kind` ist `normal`, `gegenprobe` oder `grenze`, `given` beschreibt die Ausgangslage und `request` enthält den Nutzerauftrag. Unter `[expect]` steht für jede Kriterien-ID eine beobachtbare Sollwirkung. Bei größeren Fällen können die Arbeitsdaten neben der Falldatei liegen.
3. Trage Rolle, benötigte Bausteine und Fälle ins Manifest ein. Jede Rolle eines Setups braucht mindestens einen Normalfall und eine Gegenprobe. Ergänze eigenständige Grenzfälle, wenn deren Entscheidung vom Normalfall abweicht. Vergleiche bei mehreren Varianten dieselben Eingaben und Sollwirkungen.
4. Rufe den Katalogcheck auf und erprobe den tatsächlichen Einstieg. Dokumentiere Fall, Modell bzw. Werkzeug, beobachtete Wirkung und Abschlussurteil mit nachprüfbarer Fundstelle. Hält ein Versuch dem Soll nicht stand, bewahre den Befund beim Wiederholungslauf.

Am Ende jedes Laufs erhält jede Abschlussfrage einen eigenen Stichpunkt mit **Ja** oder **Nein** und einem knappen Beleg. Fehlt der Nachweis für Ja, benenne bei Nein die Lücke. Die Kriterien bleiben über ihre IDs in jedem Szenario einzeln überprüfbar. Bestehende Rollen im dreispaltigen Tabellenformat können ihre hinterlegten Ja/Nein-Fragen weiter verwenden.

Eine Softwareabnahme kann so enden.

- **Sind alle vereinbarten Anforderungen erfüllt? Nein.** T2 zeigt vertauschte Zeilen im Export.
- **Wurden alle vorgesehenen Tests durchlaufen? Ja.** Das Protokoll enthält Ergebnisse für T1, T2 und T3.

Sind alle Ergebnisanforderungen durch T1 und T2 belegt und wurde der zusätzliche Wiederholungstest T3 übersprungen, lautet die erste Antwort **Ja** und die zweite **Nein**.
