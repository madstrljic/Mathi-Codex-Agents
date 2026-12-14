---
name: aenderungsreview
description: Am vollständigen Lieferdiff belegte Verbraucherwirkungen prüfen und ein Fachvotum zurückgeben.
---

# Lieferung prüfen

## Ablauf

1. **Welchen Stand prüfst du?** Lies Originalauftrag und Nachträge. Erfasse alle Änderungen mit `git diff --name-status <basis> <ziel>`. Am Arbeitsstand nutze `git status --short --untracked-files=all`, `git diff HEAD` und neue Dateien. Prüfe den vollständigen Diff in der folgenden Reihenfolge. Binde den Befund an Commit oder Diffhash und zugängliche Prüfsicht. Ermittle über die [Wirkungsprüfung](../wirkungspruefung/SKILL.md) tatsächliche Reichweite, Abweichung vom Plan und fällige Instanzen.
2. **Was ändert sich an jedem betroffenen Eingang?** Bei mehreren aufrufbaren Grenzen, geänderten Testerwartungen oder widersprüchlichen Voten trenne zwei Schritte. Zuerst erhält die mandatierte Fachinstanz Originalauftrag, bisherigen Vertrag, Basis und vollständigen Produktdiff. Sie hält je Eingang ihren eigenen Befund fest. Erst dann legt der Implementierer geänderte Tests, Planvoten und Lieferbericht zum Abgleich vor. Bei Umzug oder Löschung prüfe die verbliebenen Verbraucher.
3. **Welche Eingabe unterscheidet die Wirkungen?** Vergleiche am jeweiligen direkten Aufruf Rückgabe samt Gründen, Abbruch oder Schreibwirkung an Basis und Ziel. Welche Folge sieht jeder indirekte Leser? Prüfe auch den Fall, in dem die Änderung ausbleiben muss. Nutze den unveränderten Verbraucherfall oder leite ihn mit gültigem Kontrollfall aus dem bisherigen Aufruf ab. Gleiche jede verlorene oder neue Wirkung mit dem [Produktmandat](../anforderungsabgleich/SKILL.md) ab. Verlange bei fehlendem Lauf vom Implementierer genau diesen Aufruf. Erhalte belegte Teilkorrekturen.
4. **Was wurde tatsächlich geprüft?** Halte je Kriterium Quelle, Stand und Reichweite fest. Wer führte welchen Aufruf mit welchem Ergebnis aus? Ordne ausgelassene oder widersprüchliche Proben einzeln zu. Eine Hilfsprobe belegt ihren eigenen Ausgang. Kennzeichne Quellenschluss, Fremdlauf und eigenen Lauf. Prüfe bei Voten Bereich, geladenes Profil und Original, bei Widerspruch den [Belegabgleich](../../../../shared/skills/belegabgleich/SKILL.md). Prüfe Architekturregeln, Styleguide, Patterns und Ausnahmen. Vergleiche rote Dateien bei gleicher Regel und gleichem Umfang. Übernimm bei Regellücken vom [Rechercheauftrag](../rechercheauftrag/SKILL.md) `belegt` mit Geltung oder `offen` mit Rückweg.
5. **Wer entscheidet, korrigiert und berichtet wem?** Gib Einzelbefunde an den Implementierer. Ändert sich eine gemeinsame Zusage oder fehlt ihr Nachweis bei einem fremden Verbraucher, frage jeden betroffenen Eigentümer nach seinem Befund am Stand. Nutze passende Originalvoten. Lege die Vertragsfrage mit Voten oder offenen Antworten dem gemeinsamen Verantwortlichen zum Entscheid vor. Prüfe die Korrektur am ursprünglichen Fall. Sind Tatsachen aus der Vorprüfung im Archiv noch zu ändern, übergib Soll und Ist vor dem abschließenden Urteil an die [Wissenspflege](../wissenspflege/SKILL.md): Jeder betroffene Eigentümer pflegt seinen Inhalt versioniert oder bestätigt die unveränderte Gültigkeit; danach wird das Ziel neu fixiert und neu geprüft. Offene Pflege sperrt das Urteil. Bei Gesamtlieferung und PR koordiniert die beauftragte Architekturleitung die unabhängigen Einzelprüfungen in der Reihenfolge der Wirkungsprüfung. Ein Veto ergibt `abweichung`, eine unvollständige Kette mindestens `unbelegt`. Melde am fixierten Diff nur noch das Urteil im beauftragten Umfang zurück und lege das Original ab; jede weitere fachliche Änderung und jedes neue Kriterium braucht ein neues Ziel und alle fälligen frischen Voten. Ein reiner Beratungsauftrag ohne Produktlieferung behält die Übergabe an die Wissenspflege nach dem Urteil und den Rückweg an den Auftraggeber. Der zuständige Implementierer, bei paralleler Lieferung der Integrator, meldet dem Produktauftraggeber Ergebnis und Restlücken.

## Ausgänge

- `abweichung` – Pflichtkriterium verletzt oder unbeauftragte Wirkung belegt. Gib Fundstelle, erwartete Wirkung und Korrektur zurück, auch bei weiteren Lücken.
- `unbelegt` – Pflichtnachweis offen. Nenne Eingabe, erwartetes Ergebnis und Empfänger des Nachtests.
- `bestätigt` – Jede betroffene Zusage ist am fixierten Lieferstand belegt und keine Eigentümerpflege offen. Kennzeichne Teilvoten. Eine Gesamtbestätigung verlangt alle positiven Originale bis zur Solution.

## Abschlussfragen

- Sind Erfüllung, Abweichungen und Reichweite für diesen Stand einzeln belegt oder als Lücke benannt?
