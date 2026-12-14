# 0020 · GitHub-Issues lokal mit der Lieferung abgleichen

12. Dezember 2026 · Beschlossen für das Setup Entwicklung. Ergänzt [0004](0004-lokale-tickets-als-standard.md) und [0005](0005-keine-externen-mutationen.md).

## Anlass und Wahl

Ein lokales Ticket kann formal frei sein, obwohl der Betreiber eine Abnahme widerrufen hat. Ein Projekt kann zudem eine eigene Implementierungssteuerung verlangen. Deshalb entscheidet die Projektführung über Übergabe und externe Wirkung. Das lokale Ticket bleibt Arbeitsakte. Ein optionaler [Abgleich](../../setups/entwicklung/knowledge/github.md) verbindet beide Seiten über das erwartete Repository, eine stabile Markierung, die beobachtete ID und die zurückgelesene Nummer. Das Setup liefert Entwürfe. Der Betreiber verantwortet eine geschützte, aktuelle Momentaufnahme und die Bestätigung jedes Rückwegs.

Geschlossene Lieferungen binden den sachlichen Auftrag, die gesamte gesichtete Abnahme und den lokalen Quittungscommit. Die Originale bleiben überprüfbar, auch nachdem neue Arbeit hinzukommt. Offene Nachweise gehen an ihren Aussteller. Bei Änderung der Zusage gelten wieder Grillen, Spec und Plan. Die Originalskills von Matt Pocock für Ticketbildung, Implementierung und PR bleiben unverändert. Die Abgleichslogik und ihre Prüffälle stammen aus diesem Katalog.

## Alternativen und Folgen

Gleichsetzung von Ticketnummer und Issue-Nummer versagt bei unabhängiger Nummernvergabe. Ein zentraler Dienst mit Zugangsdaten und Ereignisempfänger bräuchte Betriebsverantwortung und zusätzliche Rechte. Ein GitHub-Export ohne Rücklesen übersieht konkurrierende Arbeit. Die gewählte Form bleibt einbettbar, kostet einen expliziten Abruf und bietet keine Transaktion mit GitHub. Eine manipulierte Eingabe kann die lokale Prüfung täuschen. Job- und Branchregeln sowie fachlich vollständige Abnahmen erfordern die Sichtung am Original. Die statische Ereignisprüfung nutzt optional PyYAML. Das Inventar funktioniert ohne weitere Pakete.

## Nachprüfung

Eine gekürzte Issue-Liste konnte am ersten Stand eine Bindung verbergen. Der Abgleich prüft deshalb auch Einträge ohne passenden Marker auf die benötigten Felder. Bei einer beidseitig fehlenden Kante fand der Graph einen unveränderten Leser nicht. Die Gegenprobe sucht deshalb zusätzlich nach wörtlichen Vertragsbegriffen in beiden Git-Bäumen. Ihr Eingabeumfang bleibt sichtbar. Treffer brauchen fachliche Einordnung.

## Belege

Am 12. Dezember 2026 herangezogene undatierte Schnittstellenreferenzen von GitHub. Die [Issues-API](https://docs.github.com/en/rest/issues/issues) erläutert PR-Einträge und Abschlussgründe. [Ereignisse](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [Workflow-Syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) und [Actions-API](https://docs.github.com/en/rest/actions/workflows) trennen Filter, manuelle Auslösung und Betriebsrechte. Für mögliche automatische Schließungen gilt die [PR-Verknüpfung](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue). Die Prüfung (im lokalen Prüfarchiv) unterscheidet Entwurf, Simulation und tatsächlich ausgeführte lokale Tests.
