# 0003 Auftragslotse und Implementierer statt Router

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag.

## Herkunft

Anlass ist `skills/engineering/ask-matt/SKILL.md` am Pin, ein nutzerausgelöster Router über die Skills der Quelle. Die Zweige folgen dem Nutzerauftrag: umsetzen, beraten, prüfen, lernen, fortsetzen und weitere Absichten. Die Regel „ein Ticket, eine Sitzung“ stammt aus `to-tickets` am Pin. Dort ist jeder Schnitt auf ein frisches Kontextfenster bemessen.

## Entscheidung

Das Setup `entwicklung` hat zwei Rollen.

Der **Auftragslotse** ist der Einstieg. Der Skill `auftragsklassifikation` gibt genau einen Zweig zurück: `klären`, `umsetzen`, `beraten`, `prüfen`, `diagnostizieren`, `fortsetzen`, `lernen`, `ordnen`, `einrichten` oder `unklar`. Der Lotse öffnet nur den gewählten Zweig und dessen Originale.

Der **Implementierer** setzt genau ein Ticket in frischer Instanz um. Ohne Unteragent übergibt der Lotse Ticketpfad und Basis-Commit für eine neue Sitzung.

`ask-matt` ist `ersetzt` mit Klasse `inspiration`.

## Alternativen

- **`ask-matt` als Original verwenden.** Verworfen. Es antwortet mit Slash-Befehlen, die der Nutzer selbst eintippen soll, und kennt weder Architekturpartner noch lokale Akten.
- **Eine einzige Rolle.** Verworfen. Klärung und Umsetzung in einem Kontext widerspricht dem Zuschnitt der Tickets.
- **Je Zweig eine Rolle.** Verworfen. Zehn Rollen bräuchten zwanzig Pflichtszenarien, ohne dass die Verantwortung klarer würde.

## Folgen

- Der Nutzer formuliert einen gewöhnlichen Auftrag. Er muss keinen Skillnamen kennen.
- Ein nutzerausgelöstes Original wird nur geöffnet, wenn der Auftrag seinen Zweig wählt. Siehe ADR 0008.
- Die Klassifikation ist ein Entscheidungsskill. Der Katalogcheck verlangt jeden Ausgang im Aufrufschritt.

## Nachtrag vom 10.12.2026: Rückweg aus der laufenden Umsetzung

Beschlossen durch Fable im Nutzerauftrag.

**Anlass.** Durchsicht des Ablaufs. Der Implementierer kannte für einen Widerspruch nur „kommentiere es und gib es zurück“. Offen blieben die unbekannte Ursache während der Umsetzung, die Änderung der Anforderung durch den Nutzer in der laufenden Sitzung und der Ort, an dem der Lotse eine Rückgabe aufnimmt.

**Entscheidung.**

- Der Implementierer klärt eine unbekannte Ursache im Umfang des Tickets mit `diagnosing-bugs` oder `research`. Er baut nicht auf Vermutung.
- Ändert sich Anforderung, Kriterium oder Umfang, hält er an. Die Commits bleiben lokal, das Ticket bleibt `claimed` mit Kommentar und geht an den Auftragslotsen. Den Plan rollt er weiterhin nicht selbst neu auf.
- Der Lotse prüft die Rückgabe gegen Spec, Kundenanforderungen und geltende Voten. Eine Anforderung ändert nur der Nutzer, ein Votum nur sein Aussteller. Die Spec wird fortgeschrieben, geht bei geändertem Stand erneut an den Aussteller des Votums, und das Ticket wird angepasst. Die Form steht in `setups/entwicklung/knowledge/akten.md`.
- Ein Auftrag, der eine Anforderung eines laufenden Vorhabens ändert, ist `klären`.

**Alternativen.**

- **Der Implementierer passt Spec und Ticket selbst an.** Verworfen. Er hätte Auftrag und Lieferung in einer Hand, und das Frühvotum gälte für einen Stand, den niemand vorgelegt hat.
- **Ticket auf `ready-for-agent` zurücksetzen.** Verworfen. Eine zweite Instanz könnte es mit veralteten Kriterien übernehmen.

**Folgen.** Geändert sind Schritt 4 beider Rollen, Schritt 3 der Auftragsklassifikation und der Abschnitt „Eine Anforderung ändert sich“ der Akten. Ein Szenario dazu fehlt. Die Frühberatung nach ADR 0006 ist unverändert.

## Nachtrag vom 10.12.2026: Kleiner Direktauftrag und Parallelmodus

Korrektur im Nutzerauftrag. Anlass ist Befund 4 des Erstreviews in `docs/pocock-belege/katalogarchitektur.json`: `umsetzen` nannte einen kleinen Plan und einen bekannten Fehler ohne Weg zum Implementierer, und `implement-spec` startete Unteragenten, die der Rollenvertrag nicht band.

**Kleiner Direktauftrag.** Am Produkt baut nur der Implementierer, und nur an einem Ticket. Ein vom Nutzer beauftragter kleiner Plan und die beauftragte Korrektur eines Fehlers mit belegter Ursache erhalten genau ein Ticket nach der lokalen Vorlage. Der Auftragslotse legt es in Schritt 4 an. Der Auftrag im Wortlaut ist Mandat und Freigabe dieses einen Schnitts, das Ticket trägt deshalb `ready-for-agent` wie in ADR 0004. Es entfallen die Spec und die Rückfrage zum Zuschnitt, und beides steht in der Übergabe. Es bleiben Probe an der Basis, Probe für eine bestehende Zusage, Reviews, Lieferbericht und bei Architekturbezug Frühberatung und Schlussreview. Der Lotse diagnostiziert bis zur belegten Ursache und baut die Korrektur nicht selbst.

**Parallelmodus.** Jedes Kind eines Durchlaufs mit `implement-spec` ist ein Implementierer nach `delegates` mit genau einem Ticket und eigenem Stand. Die Grenze aus ADR 0005 gilt für jedes Kind: kein Draft-PR, Worktrees und Notizen nur unter der Projektwurzel. Ein Votum gilt für seinen Stand, und der Integrationsstand wird eigens geprüft. Rückfragen und Befunde der Kinder gehen im Wortlaut an den Nutzer. Die Regeln stehen in `setups/entwicklung/knowledge/originale.md`.

Verworfen sind drei Varianten. Ein Bau ohne Ticket nähme dem Implementierer Übernahme, Basisprobe und Abschlussbeleg. Eine Korrektur durch den Lotsen in Phase 5 von `diagnosing-bugs` liefe ohne Review und mischte Klärung und Umsetzung in einem Kontext. `implement-spec` aus dem Manifest zu nehmen, entzöge ein dokumentiertes Feature, das mit diesen Regeln ausführbar ist.

Grenzen: Ob ein Auftrag klein ist und Architekturbezug hat, beurteilt zuerst der Lotse. Der Implementierer prüft den Architekturbezug in seinem Schritt 3 erneut. Den Ort der Worktrees prüft kein Werkzeug, die Regel ist eine Anweisung wie ADR 0005. Beschlossen durch Fable im Nutzerauftrag. Ein Votum einer getrennten Architekturinstanz liegt nicht vor, ein Laufbeleg steht aus.
