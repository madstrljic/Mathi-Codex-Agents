# 0018 · Welche Zusage verändert sich?

Entschieden am 12. Dezember 2026. Präzisiert [0003](0003-auftragslotse-statt-router.md) und [0017](0017-entscheidungswege-und-quellenstand.md). Nur lokale Aufrufregeln. Die Originale von mattpocock/skills bleiben unverändert.

## Anlass

Bei der Betriebsprobe von `fa8dca9` hinterließ die offene Abholfrage in zwei unabhängigen Klonen jeweils einen Record und eine Notiz. Die anschließende Bestätigung des einzigen Schnitts führte bei `ab80cb6` zu einem Ticket ohne eigene Spec und ohne Plan. Der neue Vertrag war ausdrücklich als NEW AB-4 ausgewiesen. Damit fehlte die maschinell prüfbare Planbindung.

## Entscheidung

- Eine reine Ideenfrage bleibt ohne Schreib- oder Bauauftrag im Gespräch. Der Lotse gibt das Lesemandat weiter. Eine solche Beratung lässt sich später nur dann als Freigabe verwenden, wenn das zuständige Original vorliegt. Bestehende Dokumentationspflichten bei beauftragter Arbeit bleiben bestehen.
- Maßstab ist der bisherige Produktvertrag. Neue, geänderte und entfallende Zusagen durchlaufen auch bei einem Ticket die Spezifikation und Planprüfung. Eine passende Nutzerbestätigung gilt weiter. Bei der Übernahme prüft der Implementierer dieselbe Grenze. Ein fehlerhaft deklarierter Direktauftrag geht vor dem Bau zurück.
- Die belegte Wiederherstellung einer Zusage kann direkt als ein Ticket laufen. Die vollständige Diffprüfung bleibt.

## Abwägung

Die Ticketanzahl allein unterscheidet eine neue Funktion kaum von einer Reparatur. Für jede Reparatur eine eigene Spec zu verlangen, würde bewährte Arbeit verdoppeln. Für die Abgrenzung braucht es den Vergleich mit Lastenheft, Entscheidung und tatsächlichem Verhalten. Ein Textfilter auf Stichwörter würde bei freier Formulierung versagen. Das Werkzeug bleibt eine formale Kontrolle. Die fachliche Zuordnung bleibt Aufgabe der Rollen.

Die stille Gesprächsphase spart lokale Dateien. Ohne dauerhafte Ablage kann eine neue Sitzung den mündlichen Stand verlieren. Bei gewünschter Fortsetzung die Dokumentation ausdrücklich beauftragen.

## Nachtrag zur Wiederherstellung

Im Folgeticket 02 erschien die Einführung aus 01 erneut als `NEW`. Das Werkzeug bezog die Kennzeichnung aus dem Gesamtplan. Ein zweites Vorhaben würde die Geschichte derselben Anforderung verteilen. Wir erhalten stattdessen den Plan und ergänzen im späteren Ticket einen [Verweis auf den ursprünglichen Schnitt](../../setups/entwicklung/knowledge/ticketplan.md). Er fließt in die bestehende Plan- und Ticketprüfung ein. Altpläne bleiben lesbar. Bei mehreren möglichen Zuordnungen ohne Verweis kennzeichnet die Ansicht den Geltungsbereich der Aussage. Aus der Reihenfolge allein leitet das Werkzeug keine Übernahme ab.
