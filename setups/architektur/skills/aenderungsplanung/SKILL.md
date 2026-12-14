---
name: aenderungsplanung
description: Für eine Produktänderung die erlaubte Wirkung, Verbraucherproben und Arbeitspakete festlegen.
---

# Änderung planen

## Ablauf

1. **Was nutzt der bisherige Verbraucher?** Ermittle bereits beim offenen Wunsch mit der [Wirkungsprüfung](../wirkungspruefung/SKILL.md) Platzierung, erwartete Wirkung und Beteiligte. Öffne Basisdefinition und [Anforderungsabgleich](../anforderungsabgleich/SKILL.md) mit Auftrag und Eigentümerakte. Ordne jedem betroffenen Erfolgs- und Fehlerausgang Eingabe, bisherigen Status samt Gründen und erlaubtes Soll zu. Lass den Implementierer die unterscheidenden Altproben vor dem Produktumbau an der Basis ausführen und für die Lieferung aufbewahren. Bezeichne fehlenden Zugriff als Lücke.
2. **Wer kann die offene Frage entscheiden?** Beantworte belegte Fragen lokal. Eine entscheidende Quellenlücke geht mit Stand und Kriterien an den [Rechercheauftrag](../rechercheauftrag/SKILL.md). Übernimm `belegt` mit Fundstelle oder `offen` mit betroffener Arbeit. Eine offene Produktwahl klärt ein Ansprechpartner mit dem Berechtigten. Behalte Akteur, Gegenstand und Zustand des Auftrags in der Rückfrage bei. Halte Varianten, Folgen und Originalantwort auch bei Übergabe zusammen.
3. **Wessen Zusage ist betroffen?** Eine belegbar unveränderte Nachbarwirkung bleibt lokal. Nimm die Stellungnahmen aus der Wirkungsprüfung mit Gegenbeispiel und Original in die Entscheidung auf. Bei geänderten Grenzen oder Aufgaben prüfe [Zuschnitt](../../knowledge/archiv.md#zuschnitt-im-laufenden-projekt) und Kriterienübergang. Neue Mandate erteilt der Elternarchitekt. Prüfe gemeinsam genutzte Entscheidungen nach ARCH-CONSENT-001.
4. **Was braucht jeder Implementierer?** Übergib pro Bereich Eigentümer, Implementierer, Mandat, Stand, Ansatz, Grenze, Abhängigkeiten, Freigabe und Rückweg. Welche alten, neuen und geerbten Kriterien-IDs führen über welchen Zustand zu welcher Folge? Verknüpfe direkte und indirekte Verbraucher mit Arbeitspaket und Probe. Markiere fortgeltende Pflichten und offene Widersprüche. Belege Werkzeug, Version, Arbeitsverzeichnis, Styleguide und Prüfschritt aus Fachakte, Manifest, Lockdatei oder CI. Nenne je Prüfung Umfang, Soll und Freigabewirkung. Vor jeder relevanten technischen Wahl, auch einer Eigenentwicklung, nutze den [Technikvergleich](../technikvergleich/SKILL.md) mit Stack und Qualitätsziel. Verknüpfe Kriterien und Arbeitspaket mit dem geltenden ADR oder dokumentiere die neue Wahl samt Alternativen und Recherche beim Eigentümer. Eine Lücke sperrt die betroffene Wahl. Produktarbeit autorisiert der Nutzer oder sein Workflow. Gilt die bisherige Richtlinie noch? Begründe im ADR je Wahl Übernahme, neue oder geänderte Vorgabe, begrenzte Ausnahme oder Ablehnung. Verlinke Geltungsbereich, Fassung, Folgen für Bestände und Nachprüfung.
5. **Was kann jetzt laufen?** Prüfe fachliche Abdeckung, eigenständig prüfbare Schnitte, Abfolge und Parallelität am vollständigen Vorschlag. Gib unabhängige autorisierte Arbeit parallel frei. Benenne Blocker und Empfänger für zurückgestellte Teile. Bei Nachtrag belege geänderte und fortgeltende Kriterien, Entscheider, Fassung und Geltungsbeginn. Erneuere nur betroffene Voten. Der Implementierer bringt Diff und Prüfbelege zum zuständigen Architekten. Gemeinsame Änderungen gehen mit den Originalvoten und dem Integrationsnachweis zum Elternbereich.

## Abschlussfragen

- Hat jedes betroffene Arbeitspaket prüfbare Verbraucherwirkungen, einen zuständigen Empfänger und einen Rückweg?
