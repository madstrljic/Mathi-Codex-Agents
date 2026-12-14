---
name: szenario-pruefung
description: Einen Agentenlauf am vorab festgelegten Soll erproben oder bewerten.
---

# Szenario prüfen

## Ablauf

Beantworte jede Arbeitsfrage einzeln mit Beleg oder Lücke.

1. **Vorliegender Lauf oder neue Probe?** Gehe beim Review mit Originalartefakten zu Schritt 3. Lege für neue Proben vorab Basis, Auftrag und Wirkung für Normalfall, Gegenprobe und bei Regression den ursprünglichen Fehler fest.
2. **Lief der vorgesehene Einstieg?** Starte die Rolle darüber im frischen Kontext. `python shared/skills/szenario-pruefung/scripts/auftrag.py <Fall.toml>` liefert die Eingabe. Sichere Stand, Modell oder Werkzeug und Ergebnis. Wiederhole Schwankungen unter gleichen Bedingungen. Bekannte Fälle sind Regressionstests. Halte das Soll neuer unabhängiger Fälle aus Arbeitskopie, Git und früheren Belegen heraus.
3. **Was zeigt der Lauf?** Übergib Soll, Stand und Artefakte oder Einzelbefunde an die [Laufbewertung](../laufbewertung/SKILL.md). Prüfe bei der Erprobung Zweig, Urteil und Ergebnis. `freigeben` heißt beim Review freigeben, bei der Erprobung Soll erfüllt. Dazu kann ein korrektes Zurückhalten der Lieferung gehören. `zurückhalten` liefert Abweichung oder Lücke.
4. **Was ist nachzuprüfen?** Korrigiere Ursachen im Auftragsumfang und wiederhole den betroffenen Fall. Gib Befunde und fehlende Läufe an den Aufrufer.

## Abschlussfragen

- Ist jede angeforderte Bewertung am geprüften Stand durch Befunde oder benannte Nachweislücken begründet?
