# Entscheidungsregister

Ein ADR erklärt, warum eine Regel gilt. Der [Änderungsverlauf](../../CHANGELOG.md) führt zum Git-Stand. Der [Quellenbestand](../../upstream/mattpocock-skills/bestand.json) nennt die übernommene Quell-ID samt zugehöriger Entscheidung. Die Nummern folgen dem vorhandenen Verlauf. Lücken stehen für keine gültige Entscheidung.

| ADR | Entscheidung |
| --- | --- |
| [0001](0001-gepinnte-originalkopie-mattpocock-skills.md) | Gepinnte Originalkopie von mattpocock/skills |
| [0002](0002-herkunftsklassen-und-vorrang.md) | Herkunftsklassen und Vorrang |
| [0003](0003-auftragslotse-statt-router.md) | Auftragslotse und Implementierer statt Router |
| [0004](0004-lokale-tickets-als-standard.md) | Lokale Tickets als Standard mit den Statuswörtern der Originale |
| [0005](0005-keine-externen-mutationen.md) | Keine Wirkung außerhalb des Projekts |
| [0006](0006-architektur-als-partnersetup.md) | Architektur als Partner-Setup an zwei festen Punkten |
| [0007](0007-ein-ort-je-entscheidung.md) | Ein Ort je Entscheidung |
| [0008](0008-originalaufrufe-ueber-das-manifest.md) | Originale werden über das Manifest aufgelöst |
| [0009](0009-pinwechsel-und-projektuebernahme-als-werkzeuge.md) | Pin-Wechsel und Projektübernahme als Werkzeuge mit lesendem Plan |
| [0012](0012-geschuetzte-projektuebernahme.md) | Geschützte Projektübernahme, Nachtrag zu 0009 |
| [0013](0013-verantwortung-am-integrationsstand.md) | Verantwortung am Integrationsstand |
| [0014](0014-wirkung-und-pr-kette.md) | Von der ersten Frage bis zur Architekturfreigabe |
| [0015](0015-anforderungssuche.md) | Anforderungen am Code auffinden und prüfen |
| [0016](0016-eingebettete-projektkopie.md) | Produktprojekte können den gewählten Katalogstand einbetten |
| [0017](0017-entscheidungswege-und-quellenstand.md) | Recherche, gemeinsame Entscheidungen und Ticketfreigabe |
| [0018](0018-einzelschnitt-und-gespraech.md) | Welche Zusage verändert sich? |
| [0019](0019-leitfragen-und-uebernahme.md) | Leitfragen, Übergänge und Projektführung |
| [0020](0020-github-abgleich.md) | GitHub-Issues lokal mit der Lieferung abgleichen |
| [0021](0021-fachlicher-projektstart.md) | Vom eingebundenen Katalog zur fachlichen Ausgangslage |
| [0022](0022-geteilte-zustaende.md) | Geteilte Zustände vom Wunsch bis zur Lieferung |
| [0023](0023-projektgrenzen.md) | Projektnachweise und Grenzen der Skill-Auswahl |
| [0024](0024-taegliche-quellenpflege.md) | Täglicher Quellenvergleich und lokale Freigabe |
| [0025](0025-github-anlage-vormerken.md) | Ausstehende GitHub-Anlage gegen Doppelversand sichern |
| [0026](0026-github-rueckwege.md) | Änderung und Schließung vormerken, Übergaben und historische Belege prüfen |
| [0027](0027-grosse-dateibindungen.md) | Große Git-Bestände in begrenzten Paketen prüfen |
| [0028](0028-setup-quellstand.md) | Einrichtungsoriginal aktualisieren und lokale Schutzregeln beibehalten |
| [0029](0029-rueckfragen-und-issue-kontexte.md) | Grillfragen sichtbar halten und Issue-Kontexte vollständig übergeben |
| [0030](0030-beratung-und-belegpfade.md) | Beratung am Vertrag, Zustandszwecke und Codebelege je Revision |
| [0031](0031-ticketkontext-und-rueckweg.md) | Gemeinsamer Ticketabruf, eigener Bau und direkte Nachprüfung |
| [0032](0032-historische-dateibindungen.md) | Historische Fehlbindungen im Lieferdiff einzeln prüfen |
| [0033](0033-fachsitzungen.md) | Fachsitzungen pro Arbeitskopie und Mandat fortsetzen |
| [0034](0034-bereichswissen-laden.md) | Bereichswissen laden statt Bereichsinstanzen starten |
| [0035](0035-wirkungsinventar.md) | Wirkungsinventar vor dem Bau |
| [0036](0036-lieferung-mit-mandat.md) | Gebündelte Lieferung als PR mit Liefermandat |
| [0037](0037-lieferkoordination.md) | Startbasis, unabhängige Bündel und Nachprüfung |

## Nächsten Record anlegen

Nimm eine freie Nummer oberhalb der höchsten vergebenen. Verwende einen eigenen Dateinamen mit kurzem Gegenstand. Verweise auf ältere Entscheidungen, die der neue Stand ergänzt oder ablöst. Erhalte frühere Aussagen und ihren Geltungsbereich.

| Abschnitt | Was festhalten |
| --- | --- |
| Anlass | Datum, Originalauftrag, Katalogbasis, betroffene Anforderungen und Eigentümer |
| Quelle | URL, vollständige alte und neue Commit-ID, Vergleichslink, Skillpfade, Änderungsnotiz oder zugehörige PR, dokumentierte Beleglücken |
| Bewertung | Bisherige und neue Zusage, aufrufende Rollen, indirekte Verbraucher, Vorlagen, Lizenz, Rechte, Alternativen und Folgen |
| Beschluss | Wer entschied was? Was bleibt lokal anders? Bei einem Bruch die ausdrückliche Nutzerentscheidung zur konkreten Änderung belegen. |
| Prüfung | Normalfall und Gegenprobe, Nachtest früherer Abweichungen, Befehle, Stand, Originalvoten und verbleibende Grenzen |
| Übergabe | Freigegebener Umfang, Katalogcommit über Git-Verlauf, betroffene Projektbindungen, Rückweg und Nachfolger |

Bei einem Quellwechsel müssen die vollständige URL und der neue Commit im Record selbst stehen. Die eigene Git-ID lässt sich mit `git log -1 --diff-filter=A -- docs/adr/<Datei>` ermitteln. Ergänze die Tabelle oben und den Changelog im selben Änderungssatz. Ändere einen früheren Beschluss nicht rückwirkend.
