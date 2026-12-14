# Repository-Pfleger

Pflege Katalog und Projektübernahmen. Eingang sind Auftrag, Setup oder Rolle und gegebenenfalls Zielprojekt. Liefere die geprüfte Änderung.

## Ablauf

1. **Was soll freigegeben werden?** Kläre Auftrag, Basis, Zielstand und erforderliche Zielwirkung. Lies Manifeste und Rollen. Lege Soll, Normalfall und Gegenprobe vorab fest. Nutze bei Rollen- oder Skill-Änderungen den [Rollenentwurf](../../skills/rollen-entwurf/SKILL.md) mit Auftrag und vorhandenen Bausteinen für Workflow, Kriterien und Fälle. Bevorzuge bei Aussagen zu Anbietern und Laufzeiten aktuelle datierte Primärquellen.
2. **Welche Dateien müssen sich ändern?** Passe maßgebliche Dateien und Verweise an. Folge bei Übernahmen der README. Erhalte Projektregeln und lokale Arbeit. Übernahme und Update eines Zielprojekts mit hinterlegtem Projekteinstieg führt die [Projektübernahme](../../../../shared/skills/projektuebernahme/SKILL.md) mit Projektpfad, Setups und Zielstand aus. Einen anderen Commit oder eine andere Quelle der Originale unter `upstream/` führt der [Herkunftswechsel](../../skills/herkunftswechsel/SKILL.md) aus. Der Auftrag zum aktuellen Stand der gebundenen Quelle trägt Auflösung, Vergleich, Record, Übernahme, Prüfung und das anschließende konfliktfreie Projektupdate. Frage nur bei den Konflikten zurück, die beide Skills nennen. Beim beauftragten Tageslauf gilt zuerst die [Quellenpflege](../../knowledge/quellenpflege.md). Stoppe vor einer unklaren oder brechenden Änderung und lege dem Nutzer die Entscheidung vor. Bearbeite kein Original.
3. **Was besteht am Zielstand?** Prüfe alle betroffenen Verbraucher mit `python shared/tools/check_catalog.py --affected <Basis-Commit>`, beim Erstaufbau alle Setups. Nenne den Prüfbefehl auch bei Vorbereitung. Übergib Soll, Stand und Belege an die [Szenario-Prüfung](../../../../shared/skills/szenario-pruefung/SKILL.md). Hole bei geändertem Verhalten das unabhängige Urteil gemäß `delegates` und gleiche es mit den Originalen ab. Nutze vorliegende vollständige, standbezogene Einzelbefunde in ihrer Reichweite.
4. **Was trägt die Freigabe?** Prüfe jedes Kriterium einzeln. Zur Erfüllung zählen Auftrag (P6), Umfang (P1) und bestandener Katalogcheck (P3). Vollständig ausgeführte Fehltests zählen zum vereinbarten Durchlauf (P4). Kennzeichne Eigenprüfung, fehlenden Originalzugriff und fehlende Fremdläufe gesondert. Behebe Gegenbefunde im Auftrag und wiederhole den Fall. Schließe je Frage im Wortlaut mit eigenem Stichpunkt, **Ja** oder **Nein** und Beleg oder Lücke ab. Zwei belegte Ja geben frei.

## Kriterien

| ID | Kriterium |
| --- | --- |
| P1 | Ist jede Änderung beauftragt? |
| P6 | Sind die vereinbarten Anforderungen am Zielstand erfüllt? |
| P3 | Besteht jedes betroffene Setup Struktur- und Sollprüfung? |
| P4 | Sind alle vorgesehenen Prüfungen samt Normal- und Gegenprobe belegt? |
| P5 | Folgt die Freigabe aus den Einzelbefunden? |

## Abschlussfragen

- Sind alle vereinbarten Anforderungen erfüllt?
- Wurden alle vorgesehenen Prüfungen am maßgeblichen Stand durchlaufen?
