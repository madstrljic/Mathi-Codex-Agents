# Vom Interview zum geprüften Diff

**Wähle nach dem gewünschten Ergebnis.** Beide Interviewwege verwenden `grilling`. Der Dokumentationsweg ergänzt die Arbeit an Begriffen und Entscheidungen. Erst der Auftrag bestimmt, ob weitere Skills hinzukommen.

[Matt Pococks veröffentlichte Skills](https://www.aihero.dev/skills) → [Originale an einer festen Revision](../../upstream/mattpocock-skills/bestand.json) → [lokale Zuordnung](../../upstream/mattpocock-skills/zuordnung.toml) → [Manifest Entwicklung](../../setups/entwicklung/setup.toml) → [Auftragslotse](../../setups/entwicklung/agents/auftragslotse/AGENT.md). Die Originale bleiben unverändert. Im Zielprojekt haben die Projektregeln Vorrang vor den lokalen Katalogregeln und diese vor den Originalen.

## Was geschieht mit meiner Anfrage?

```mermaid
flowchart TD
    E["AGENTS.md oder CLAUDE.md"] --> L{"Was soll herauskommen?"}
    L -->|Nur Gespräch| M["grill-me + grilling"]
    L -->|Dokumentauftrag oder konkretes Bestandsvorhaben| D["grill-with-docs + grilling + domain-modeling"]
    L -->|Freies Ticket| I
    L -->|Vorhandener Diff| V
    M --> A["Solution und zuständige Bereiche prüfen Zusagen, Leser und Grenzen"]
    D --> A
    A -->|Tatsachen fehlen| R["Getrennte Recherche mit Quellen"]
    R --> A
    A -->|Produktfrage| Q["Fragewerkzeug oder Chat"]
    Q -->|Antwort ausstehend| W["Offene Fragen sichtbar halten"]
    W -->|Fortsetzung| L
    Q -->|Antwort zur konkreten Frage| U{"Nutzer entscheidet"}
    A -->|Entschieden und dokumentieren beauftragt| S
    A -->|Geklärt und nur lesend| Z
    U -->|Neue Auswirkung| A
    U -->|Nur Gespräch| Z["Antwort ohne Dateiänderung"]
    U -->|Schreibmandat| S["Begriff, Anforderung oder ADR beim Eigentümer"]
    S -->|Nur Dokumentation| F["Beleg und Rückweg"]
    S -->|Plan beauftragt und Frühvotum belegt| T["to-spec → to-tickets → Plan und Freigabe"]
    T -->|GitHub gewünscht| G["Kontexte und Entwurf abgleichen"]
    G -->|Betreiber bestätigt Zuordnung| H["Issue und Ticket rückprüfen"]
    H -->|Bau beauftragt und freigegeben| I
    T -->|Lokale Umsetzung beauftragt| I["Implementierer mit einem freien Ticket"]
    I --> P["Änderung und Wissenspflege vor Zielstand"]
    P --> V{"Prüfung am tatsächlichen Diff"}
    V -->|Abweichung oder fehlender Beleg| I2["Befund an Verantwortlichen"]
    I2 -->|Produktfrage| U
    I2 -->|Korrektur beauftragt| I
    V -->|Belegt| B["Rückmeldung und auf Wunsch lokaler PR-Entwurf"]
```

**Wie geht es in einer laufenden Sitzung weiter?** „Übertrage die Erkenntnisse nur dort, wo sie passen. Kläre mit mir die Ausnahmen und bereite ein gemeinsames GitHub-Issue vor.“ Der Lotse liest die geltenden Regeln und prüft je Ziel Belege und Gegenfälle. Die [Klärungsrunde](../../setups/entwicklung/skills/klaerungsrunde/SKILL.md) lässt unbeantwortete Fragen sichtbar. Ein lokales Klärungsticket bleibt eine Frage. Erst ein [Abgleich](../../setups/entwicklung/knowledge/github.md#welche-kontexte-gehören-zum-issue) mit der Rückmeldung des Betreibers belegt das externe Ergebnis.

Wenn die Sitzung schon vor der Installation geöffnet war, einmal ausdrücklich schreiben „Lies jetzt die aktuelle AGENTS.md und die aktive Rolle neu. Nimm die offenen Fragen und die vereinbarten Folgeaufträge wieder auf.“ Bei Claude Code entsprechend `CLAUDE.md`. Ein Commit ersetzt keinen laufenden Sitzungskontext.

Der Graph zeigt den Weg einer Produktänderung im gemeinsamen Setup. Der Lotse öffnet nur den passenden Zweig. Für eine reine Beratung, einen begrenzten Direktauftrag oder ein Review ohne Bau gelten die [Zweigregeln](../../setups/entwicklung/skills/auftragsklassifikation/SKILL.md). Mit `architektur` allein beginnt die [Architekturleitung](../../setups/architektur/agents/architekturleitung/AGENT.md) am vereinbarten Projektort. Sie braucht keine Entwicklungsakte.

## Vier Wege zum Aufklappen

<details>
<summary>„Lass uns erst darüber sprechen.“ · 2 Originale</summary>

[grill-me](../../upstream/mattpocock-skills/skills/productivity/grill-me/SKILL.md) nutzt [grilling](../../upstream/mattpocock-skills/skills/productivity/grilling/SKILL.md). Auch im Bestand liest der Lotse die relevanten Begriffe und fragt vor der ersten Produktfrage bei der Architektur nach. Wer verlässt sich auf das heutige Verhalten? Was ist bereits belegt? Welche einzelne Entscheidung fehlt? Ergebnis ist eine Empfehlung mit Rückfrage. Alle Beteiligten bleiben im Lesemandat.

</details>

<details>
<summary>„Kläre den Wunsch und halte Entscheidungen fest.“ · 3 Originale</summary>

[grill-with-docs](../../upstream/mattpocock-skills/skills/engineering/grill-with-docs/SKILL.md) ruft `grilling` und [domain-modeling](../../upstream/mattpocock-skills/skills/engineering/domain-modeling/SKILL.md) auf. Beide Interviewwege zusammen betreffen **4 verschiedene Originale**. Ein konkretes Bestandsvorhaben kann den Dokumentationsweg wählen, bevor eine Schreibfreigabe vorliegt. Dann bleibt das Ergebnis im Gespräch. Bei einer offenen technischen Behauptung kommt bedarfsweise `research` hinzu. Eine frische Instanz liefert die Quellen an den zuständigen Eigentümer. Er prüft Reichweite, Widersprüche und Folgewirkung. Über geänderte Produktziele entscheidet der Nutzer.

Ein genehmigter Fachbegriff gehört ins Kontextglossar, der Einstieg für mehrere Kontexte in `GLOSSARY-MAP.md`. `docs/agents/domain.md` bestimmt die Ablage. Das Lastenheft beim Eigentümer verbindet Anforderungs-ID, Kriterium und belegtes Ist. Ein Entscheid wird einmal im zuständigen ADR festgehalten und andernorts verlinkt. Eine Spec beschreibt den Änderungsschnitt. Die [Aktenübersicht](../../setups/entwicklung/knowledge/akten.md) trennt diese Quellen.

</details>

<details>
<summary>„Setze die bestätigte Änderung um.“ · Freigabe bis Review</summary>

Schon in einer offenen Klärungsrunde nennt der Lotse den Produktentscheid, die ausstehende Frühberatung und den späteren Zielpfad `.scratch/<feature>/spec.md`. Vor der Spec benennt die Architektur direkte und indirekte Folgen. Wer schreibt, schützt und liest denselben Zustand? Stimmen die IDs mit Originalkriterium und Gegenprobe überein? `to-spec` und `to-tickets` liefern Entwurf und Gesamtplan. Erst nach den nötigen Zustimmungen gibt der Lotse ein freies Ticket weiter. Die Implementierung nutzt `implement`, `tdd` und `code-review` im beauftragten Umfang. Bei einer gemeinsamen Lieferung prüft die Architektur vom Eigentümer bis zur Solution am selben Diff. Ein Frühvotum deckt nur den Entwurf. Die Rückmeldung an den Auftraggeber bleibt beim Implementierer bzw. Integrator.

Bei Widerspruch geht es an den Eigentümer, bei Produktänderung zum Nutzer. Eine Korrektur erfordert einen neuen Stand und erneute Prüfung. Der [PR-Weg](../../setups/entwicklung/skills/pr-vorbereitung/SKILL.md) erzeugt auf Auftrag eine lokale Datei. Nur beim belegten GitHub-Ziel mit vollständigen Nachweisen kommt ein Befehlsvorschlag hinzu. Die Rolle veröffentlicht nichts.

</details>

<details>
<summary>„Aktualisiere die Quelle.“ · Wer prüft Änderungen?</summary>

Die [Katalogpflege](../../setups/repo-pflege/skills/herkunftswechsel/SKILL.md) vergleicht den neuen Commit, ordnet neue und entfallene Skills samt Folgeaufrufen ein und hält Änderungen im Entscheidungsprotokoll fest. Gleiche die öffentliche Dokumentation erneut ab, erneuere die Tabelle zwischen den Auswahlmarken mit der Ausgabe von `python -X utf8 docs/entwicklung/skillwege.py --quelle <lokaler Quellklon>` und führe `python -m unittest discover -s tests -p test_skillwege.py` sowie den Katalogcheck aus. Erst danach die [Projektübernahme](../../shared/skills/projektuebernahme/SKILL.md) am gewählten Stand prüfen. Änderungen am Quellprojekt aktualisieren keine Projektinstanz von selbst.

</details>

## Welche Skills sind dabei?

Im eingebetteten Doppelsetup stehen **5 Rollen und 44 Skilltexte** bereit. Davon liefert die Architektur 3 Rollen und 11 lokale Skills, die Entwicklung 2 Rollen und 8 lokale Skills sowie die 25 ausgewählten Originale. Die lokalen Bausteine übernehmen die Aufgaben von `ask-matt` ([Einordnung](../../setups/entwicklung/skills/auftragsklassifikation/SKILL.md)) und `setup-matt-pocock-skills` ([Projektübernahme](../../shared/skills/projektuebernahme/SKILL.md)). Die 13 Extras brauchen vor Einsatz eine eigene Katalogentscheidung.

Der Skillname öffnet den Originaltext im Katalog. „Anleitung“ führt zur ausführlichen Erklärung bei Matt Pocock am selben Commit. Die Tabelle zeigt die Auswahl, die Quellenkategorie und fest benannte Folgeaufrufe der Originale. **Nutzer** bedeutet, dass Name oder gewählter Zweig beauftragt sein muss. **Modell** bedeutet, dass eine Rolle den Schritt bei Bedarf wählen kann. Die [lokale Aufrufregel](../../setups/entwicklung/knowledge/originale.md) gilt auch ohne natives Skill-Werkzeug. Die Rolle liest dann den Originaltext. Ein erreichbarer Aufrufort allein ist kein Ausführungsbeleg. Der Laufbericht (im lokalen Prüfarchiv) trennt diese Nachweise.

<!-- Auswahl -->
[mattpocock-skills · dc4eb4d7e5](https://github.com/mattpocock/skills/tree/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf) · 40 Ordner · 27 dokumentiert · 25 Originale aktiv · 2 lokal ersetzt · 13 inaktiv

14 durch Nutzerauftrag · 11 für bedarfsweise Modellaufrufe · 18 feste Folgeaufrufe über das Skill-Werkzeug

| Original | Gruppe | Nutzung hier | Feste Folgeaufrufe |
| --- | --- | --- | --- |
| [grill-with-docs](../../upstream/mattpocock-skills/skills/engineering/grill-with-docs/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/grill-with-docs.md) | Main Flow | Nutzer | domain-modeling, grilling |
| [to-spec](../../upstream/mattpocock-skills/skills/engineering/to-spec/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/to-spec.md) | Main Flow | Nutzer | – |
| [to-tickets](../../upstream/mattpocock-skills/skills/engineering/to-tickets/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/to-tickets.md) | Main Flow | Nutzer | – |
| [implement](../../upstream/mattpocock-skills/skills/engineering/implement/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/implement.md) | Main Flow | Nutzer | code-review, tdd |
| [code-review](../../upstream/mattpocock-skills/skills/engineering/code-review/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/code-review.md) | Main Flow | Modell | – |
| [retro](../../upstream/mattpocock-skills/skills/engineering/retro/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/retro.md) | Main Flow | Nutzer | writing-for-agents |
| [wayfinder](../../upstream/mattpocock-skills/skills/engineering/wayfinder/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/wayfinder.md) | Shaping | Nutzer | domain-modeling, grilling, prototype, research |
| [prototype](../../upstream/mattpocock-skills/skills/engineering/prototype/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/prototype.md) | Shaping | Modell | – |
| [research](../../upstream/mattpocock-skills/skills/engineering/research/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/research.md) | Shaping | Modell | – |
| [improve-codebase-architecture](../../upstream/mattpocock-skills/skills/engineering/improve-codebase-architecture/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/improve-codebase-architecture.md) | Engineering | Nutzer | codebase-design, domain-modeling, grilling |
| [diagnosing-bugs](../../upstream/mattpocock-skills/skills/engineering/diagnosing-bugs/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/diagnosing-bugs.md) | Engineering | Modell | – |
| [triage](../../upstream/mattpocock-skills/skills/engineering/triage/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/triage.md) | Engineering | Nutzer | domain-modeling, grilling |
| [wizard](../../upstream/mattpocock-skills/skills/engineering/wizard/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/wizard.md) | Engineering | Modell | – |
| [implement-spec](../../upstream/mattpocock-skills/skills/engineering/implement-spec/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/implement-spec.md) | Engineering | Nutzer | code-review, tdd |
| [pr](../../upstream/mattpocock-skills/skills/engineering/pr/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/pr.md) | Reference | Modell | – |
| [codebase-design](../../upstream/mattpocock-skills/skills/engineering/codebase-design/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/codebase-design.md) | Reference | Modell | – |
| [domain-modeling](../../upstream/mattpocock-skills/skills/engineering/domain-modeling/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/domain-modeling.md) | Reference | Modell | – |
| [tdd](../../upstream/mattpocock-skills/skills/engineering/tdd/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/tdd.md) | Reference | Modell | codebase-design |
| [grilling](../../upstream/mattpocock-skills/skills/productivity/grilling/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/productivity/grilling.md) | Reference | Modell | – |
| [grill-me](../../upstream/mattpocock-skills/skills/productivity/grill-me/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/productivity/grill-me.md) | Productivity | Nutzer | grilling |
| [handoff](../../upstream/mattpocock-skills/skills/productivity/handoff/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/productivity/handoff.md) | Productivity | Nutzer | – |
| [to-questionnaire](../../upstream/mattpocock-skills/skills/productivity/to-questionnaire/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/productivity/to-questionnaire.md) | Productivity | Nutzer | – |
| [teach](../../upstream/mattpocock-skills/skills/productivity/teach/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/productivity/teach.md) | Productivity | Nutzer | – |
| [wait-what](../../upstream/mattpocock-skills/skills/productivity/wait-what/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/productivity/wait-what.md) | Productivity | Nutzer | – |
| [writing-for-agents](../../upstream/mattpocock-skills/skills/productivity/writing-for-agents/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/productivity/writing-for-agents.md) | Productivity | Modell | – |
| [setup-matt-pocock-skills](../../upstream/mattpocock-skills/skills/engineering/setup-matt-pocock-skills/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/setup-matt-pocock-skills.md) | Getting Started | Ersatz durch [projektuebernahme](../../shared/skills/projektuebernahme/SKILL.md) | – |
| [ask-matt](../../upstream/mattpocock-skills/skills/engineering/ask-matt/SKILL.md) · [Anleitung](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/docs/engineering/ask-matt.md) | Getting Started | Ersatz durch [auftragsklassifikation](../../setups/entwicklung/skills/auftragsklassifikation/SKILL.md) | – |
| [chief-of-staff](../../upstream/mattpocock-skills/skills/in-progress/chief-of-staff/SKILL.md) | in-progress | Inaktiv | – |
| [claude-handoff](../../upstream/mattpocock-skills/skills/in-progress/claude-handoff/SKILL.md) | in-progress | Inaktiv | – |
| [loop-me](../../upstream/mattpocock-skills/skills/in-progress/loop-me/SKILL.md) | in-progress | Inaktiv | – |
| [perfect-docs](../../upstream/mattpocock-skills/skills/in-progress/perfect-docs/SKILL.md) | in-progress | Inaktiv | – |
| [setup-ts-deep-modules](../../upstream/mattpocock-skills/skills/in-progress/setup-ts-deep-modules/SKILL.md) | in-progress | Inaktiv | – |
| [software-factory](../../upstream/mattpocock-skills/skills/in-progress/software-factory/SKILL.md) | in-progress | Inaktiv | – |
| [writing-beats](../../upstream/mattpocock-skills/skills/in-progress/writing-beats/SKILL.md) | in-progress | Inaktiv | – |
| [writing-fragments](../../upstream/mattpocock-skills/skills/in-progress/writing-fragments/SKILL.md) | in-progress | Inaktiv | – |
| [writing-shape](../../upstream/mattpocock-skills/skills/in-progress/writing-shape/SKILL.md) | in-progress | Inaktiv | – |
| [git-guardrails-claude-code](../../upstream/mattpocock-skills/skills/misc/git-guardrails-claude-code/SKILL.md) | misc | Inaktiv | – |
| [migrate-to-shoehorn](../../upstream/mattpocock-skills/skills/misc/migrate-to-shoehorn/SKILL.md) | misc | Inaktiv | – |
| [scaffold-exercises](../../upstream/mattpocock-skills/skills/misc/scaffold-exercises/SKILL.md) | misc | Inaktiv | – |
| [setup-pre-commit](../../upstream/mattpocock-skills/skills/misc/setup-pre-commit/SKILL.md) | misc | Inaktiv | – |
<!-- Ende Auswahl -->

Nachweise und Grenzen der Prüfung (im lokalen Prüfarchiv) · Einstieg im Zielprojekt (im lokalen Prüfarchiv) · [Entscheidung zur Übertragbarkeit](../adr/0023-projektgrenzen.md)
