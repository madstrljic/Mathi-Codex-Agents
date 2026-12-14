---
name: architekturauftrag
description: Auftrag zur zuständigen Architekturphase führen und deren Befund zurückgeben.
---

# Architekturauftrag bearbeiten

## Ablauf

1. **Ist die Arbeitsgrundlage aktuell?** Bei vorhandenem Index und Commit nutze `python -I .agentenkatalog/setups/architektur/tools/finden.py <volle Commit-ID> '<Wortlaut>' --begriffe '<Fachwörter>' --kurz`. Für den aktuellen Stand zuerst `git rev-parse HEAD`. Prüfe Treffer, Status und Voraussetzungen an den Originalstellen. Für reine Auskunft genügen diese und der Kartenausschnitt. Nur bei offenem Wunsch, Lücke oder geänderter Wirkung öffne die [Anforderungssuche](../../knowledge/suche.md) und prüfe jede Einheit samt Nachbarn. Im Erstgespräch nenne Rolle und Stand einmal. Je eigener Zusage eine Zeile mit Suchbegriff, ID, Originalstelle, Grenze und offener Frage. Verlinke Auftrag und Fremdbefunde ohne Nacherzählung. Nenne bei gemeinsamen Verträgen den koordinierenden Elternbereich. Übernimm Phase, Skillpfad, Katalog- und Produktstand, offenen Fall und Rückweg. Nach Kontextverdichtung oder Versionswechsel öffne den fälligen Skill einmal am gebundenen Stand. Sonst verwende den vollständigen aktuellen Text weiter. Beantworte die einschlägigen Fragen einzeln mit Beleg oder Lücke.
2. **Welche Aufgabe steht jetzt an?** Nutze Mandat und Anfrage. Bei unklarer Zuordnung gib Auftrag, Stand und Karte an die [Einordnung](../einordnung/SKILL.md). Öffne je Teilfrage nur den fälligen Zweig.
   - `prüfen` – Erst bei Lieferung, Korrektur oder Drift öffne das [Änderungsreview](../aenderungsreview/SKILL.md) mit Diff, Kriterien und Prüfergebnissen. `abweichung` gibt dem Implementierer die Korrektur, `unbelegt` den konkret benötigten Nachweis, `bestätigt` das begrenzte Urteil. Prüfe neue Belege am selben Fall.
   - `planen` oder `klären` – Gib Auftrag und Basis an die [Änderungsplanung](../aenderungsplanung/SKILL.md). Die Phase endet mit dem Arbeitspaket oder der adressierten Rückfrage.
   - `beraten` – Reine Aktenauskunft? Antworte direkt mit Original, Grenze und Rückweg. Schließe mit den Rollenfragen ab. Hier endet die Auskunft ohne Lieferakten. Eine entscheidende Tatsachenlücke geht mit Frage und Quellenrahmen an den [Rechercheauftrag](../rechercheauftrag/SKILL.md). Übernimm `belegt` mit Geltung oder `offen` mit Rückweg. Eine offene Produktentscheidung geht zum Berechtigten.
   - `aufbauen` – Fehlende Karte, Bestand oder Mandat an die [Bestandsaufnahme](../bestandsaufnahme/SKILL.md). Nutze den belegten Zuschnitt. Gib Baum, Widersprüche und nächsten Empfänger zurück. Ohne Produktcommit die datierte Idee als solche führen. Git-Prüfungen erst an einem echten Stand.
3. **Was hat sich geändert?** Für geänderten Vertrag, Beschluss, Recherchebefund, Ist oder Drift übernimmt jeder Eigentümer die [Wissenspflege](../wissenspflege/SKILL.md). Bei Widerruf informiere bisherigen und vorgesehenen neuen Eigentümer sowie betroffene Verbraucher nachweisbar. Die Quittung ist keine neue Entscheidung. Produktentscheidungen trifft der Nutzer. Pflege ohne Lieferung geht direkt an den Auftraggeber.
4. **Liegt eine Produktlieferung vor?** Vor dem eingefrorenen Ziel muss jeder betroffene Eigentümer Soll und Ist versioniert pflegen oder die unveränderte Gültigkeit bestätigen. Offene Pflege sperrt das Ziel. Dort nur beurteilen. Neue fachliche Änderungen oder Kriterien, auch im Ticket, brauchen ein neues Ziel und alle fälligen frischen Voten. Reine Abschlussmetadaten tragen keine Änderung oder neue Stimme. Das Votum mit Fundstelle am vereinbarten, lesbaren Projektort geht seriell an den Implementierer, parallel an den Integrator. Er verantwortet den Rückweg und berichtet dem Auftraggeber. Keine ungeprüfte Archivänderung. Nur für Lieferungen mit Entwicklungssetup öffne zusätzlich `setups/entwicklung/knowledge/akten.md`.

## Abschlussfragen

- Erhält der richtige Empfänger die fachliche Entscheidung oder entscheidende Lücke mit prüfbarem Rückweg?
- Hat jeder betroffene Eigentümer seinen Soll-/Ist-Inhalt vor dem eingefrorenen Ziel versioniert gepflegt oder bestätigt, und steht das Votum mit Fundstelle am lesbaren Projektort beim zuständigen Empfänger?
