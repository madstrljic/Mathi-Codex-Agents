---
name: rechercheauftrag
description: Entscheidende Wissenslücken getrennt recherchieren, Fachrückfragen klären und Befunde wiederverwenden.
---

# Recherche beauftragen

## Ablauf

Beantworte jede Arbeitsfrage einzeln mit Beleg oder Lücke.

1. **Was ist offen?** Lies Lastenheft, ADR und frühere Rechercheakte. Prüfe Frage, Projektstand, Kriterien, Quellenfassung und Geltung. Gleiche Aussagen zur heutigen Praxis mit dem Quellenfenster ab. Tragen die Belege alle entscheidenden Aussagen, gib `belegt` mit Verweis zurück. Bleibt die Akte unklar, widersprüchlich oder am neuen Stand ungeprüft, recherchiere die entscheidende Lücke gezielt nach. Offene Produktabsicht braucht den Produktentscheider.
2. **Was braucht die getrennte Sitzung?** Mit aktivem Entwicklungspartner öffne auch bei kleinen Lücken dessen gewähltes Original `research` laut `setups/entwicklung/setup.toml`. Führe es so aus. Starte die [Recherche-Instanz](../../agents/rechercheur/AGENT.md) gemäß Manifest in frischem Kontext ohne Gesprächsverlauf als einzigen Hintergrundauftrag. Sie liefert genau eine Markdown-Rechercheakte mit Einzelnachweisen, ohne weitere Delegation. Gib neutrale Frage, Pflichtkriterien und Standards, freigegebene Fundstellen mit Stand, Quellenauswahl und Rückadresse mit. Belege Autor, Datum, IDs und geprüften Stand. Vor dem ersten Produktcommit gilt die datierte Idee mit Fundstelle nur als Planungsbasis. Prüfe die Übertragbarkeit am ersten echten Stand. Für eine Probe vorab Frage, Zeitgrenze, Isolation ohne produktive Abhängigkeiten und Wiederholungsweg festlegen. Übergib relevante Originale oder Auszüge. Bevorzugte Lösungen und Zustellquittungen bleiben beim Auftraggeber. Fehlt die getrennte Sitzung, nutze freigegebene Quellen und kennzeichne Eigenprüfung und ausstehende Delegation.
3. **Wer bewertet den Zwischenbefund?** Sichere ihn in der [Rechercheakte](../../knowledge/rechercheakte.md). Bei Lesemandat liefere den Eintrag übernahmefertig an den Eigentümer. Gib betroffenen Eigentümern relevante Aussagen, Originalbelege und offene Fragen am selben Stand. Sende entscheidende Einwände oder Rückfragen mit neuen Fundstellen gezielt zurück. Sichere die Folgeantwort und was sie ändert. Unabhängige autorisierte Arbeit läuft weiter.
4. **Was trägt den Abschluss?** Gleiche je Pflichtkriterium Standards, Quellen, Fassung und Reichweite mit den direkt betroffenen Eigentümern ab. Kläre entscheidenden Dissens nach, solange ein gezielter Beleg ihn auflösen kann. Halte verbleibenden Dissens fest. Fehlender Pflichtbeleg hält die abhängige Arbeit offen. Verlinke die tragende Rechercheakte direkt im ADR. Der mandatierte Architekt verantwortet das Urteil und gibt Befunde, Restlücken und Akte zurück.

## Ausgänge

- `belegt` – Die erforderlichen Aussagen tragen im geprüften Umfang. Gib Aktenverweis und Geltung zurück.
- `offen` – Benenne fehlenden Beleg, betroffene Arbeit, Empfänger und Rückweg. Gesicherte Teilbefunde bleiben nutzbar.

## Abschlussfragen

- Sind die Recherchefrage, der Quellenstand und die tragfähigen oder offenen Aussagen beim Eigentümer nachvollziehbar?
