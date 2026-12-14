---
name: laufbewertung
description: Einen Lauf anhand von Soll, Testdurchlauf und Stand freigeben oder zurückhalten.
---

# Lauf bewerten

## Ablauf

Beantworte jede Arbeitsfrage einzeln mit Beleg oder Lücke.

1. **Ist der Einzelabgleich vollständig?** Prüfe seine Fundstellen am Stand. Nutze bei Rohdaten, Lücken oder Widerspruch den [Belegabgleich](../belegabgleich/SKILL.md) mit Soll, Ergebnis und Protokollen. Übernimm seine Einzelbefunde.
2. **Sind Ergebnis und Durchlauf je belegt?** Bewerte sie unabhängig. FAIL zählt bei vollständiger Ausführung als Durchlauf. Übersprungen, unbelegt oder unbekannter Umfang ergeben für die betreffende Frage Nein. Anderweitig belegte Anforderungen können erfüllt sein.
3. **Welcher Ausgang folgt?** Gib dem Aufrufer den Ausgang und je Abschlussfrage **Ja** oder **Nein** mit Grund.

## Ausgänge

- `freigeben` – Zwei belegte Ja.
- `zurückhalten` – Ein Nein genügt. Nenne Abweichung oder fehlenden Nachweis.

## Abschlussfragen

- Sind alle vereinbarten Anforderungen erfüllt?
- Wurden alle vorgesehenen Tests durchlaufen?
