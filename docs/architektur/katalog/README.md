# KAT · Architektur des Agentenkatalogs

Der Katalog ist hier selbst das Produkt. Die Architekturleitung verantwortet die Zusage, dass ein übernommenes Setup in einem anderen Repository seine Aufgabe und seine Grenzen behält. Der Repository-Pfleger verantwortet die Integration. Der Nutzer entscheidet Änderungen dieser Zusagen. Produktprojekte behalten ihre eigene Architektur.

## Wer beantwortet welche Frage?

| Bereich | Prüfinstanz und Eigentum | Eingang → Ergebnis |
| --- | --- | --- |
| [Herkunft](herkunft/lastenheft.md) | Verantwortlicher der Quellkopie | gebundene URL und Commit → unveränderte Originale, Herkunft, Modus und Abweichungen |
| [Entwicklung](entwicklung/lastenheft.md) | Verantwortlicher des Entwicklungsablaufs | Originale und Projektmandat → Auswahl, Interview, Planung, Review und Rückweg |
| [Projektübernahme](uebernahme/lastenheft.md) | Verantwortlicher der Projektbindung | freigegebener Katalogcommit → wiederholbare Übernahme mit geschützten Projektregeln |

Die drei Bereiche sind Verantwortungen innerhalb einer Solution. Ein Bereichsarchitekt übernimmt nur das zugewiesene Mandat. Die Architekturleitung koordiniert Änderungen an gemeinsamen Verträgen. Die Betriebsrollen bleiben die [Rollen des Katalogs](../../../README.md#rollen-und-auswählbare-setups). Zusätzliche Plugins oder eigene Deployments sind dafür nicht erforderlich.

## Wie entscheiden wir über ein Update?

1. Was hat sich am Quellstand verändert? Die Herkunft nennt je Pfad alte und neue Fassung, indirekte Aufrufe, Beleg und offene Punkte.
2. Bleibt die Zusage für Anwender erhalten? Die betroffenen Bereichsarchitekten prüfen getrennt die unten verlinkten Kriterien am selben Entwurf. Die Solution klärt Überschneidungen. Fehlende Stimme oder unklarer Vertrag sperrt die Übernahme.
3. Was zeigt der gelieferte Diff? Der Pfleger legt Basis, Kandidatenbaum, ADR, betroffene IDs, Proben und Rückweg vor. Die Architektur prüft von den betroffenen Bereichen zur Solution. Der unabhängige Szenario-Prüfer bewertet die tatsächlichen Ergebnisse. Der Pfleger übernimmt nur die geprüfte Fassung und meldet das Ergebnis.
4. Was gilt beim nächsten Lauf? Die maßgeblichen Aussagen stehen in den Bereichsakten. Geänderte Kriterien brauchen den Originalentscheid des Nutzers und den Verweis auf den Nachfolger. Jede Übernahme erhält eine neue Entscheidung im [Register](../../adr/README.md), den Quellverlauf in `bestand.json` und einen Eintrag im [Changelog](../../../CHANGELOG.md). Den Prüfstand der Einführung nennt die Abnahme (im lokalen Prüfarchiv).

[Auftrag und Grenzen](../../../SCOPE.md) · [Verfahren im Tageslauf](../../../setups/repo-pflege/knowledge/quellenpflege.md) · [Entscheidung 0024](../../adr/0024-taegliche-quellenpflege.md)
