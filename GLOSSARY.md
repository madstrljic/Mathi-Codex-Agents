# Begriffe des Katalogs

| Begriff | Bedeutung und maßgebliche Stelle |
| --- | --- |
| Setup | Auswählbare Zusammenstellung aus Einstieg, Rollen und Bausteinen. Das [Manifest](shared/knowledge/katalogformat.md) legt die Auswahl fest. |
| Rolle | Instanz mit Auftrag, Zuständigkeit, Empfänger und Abschlussfragen. Eine Rolle kann mehrere Skills verwenden. |
| Skill | Wiederholbares Verfahren für einen Arbeitsschritt. Die [Aufrufwege](docs/entwicklung/skillwege.md) zeigen, wer ein Original wann nutzen darf. |
| Quelle und Pin | Die [Quelle](upstream/mattpocock-skills/herkunft.toml) benennt das Originalrepository. Der Pin ist dessen vollständige, geprüfte Commit-ID im [Bestand](upstream/mattpocock-skills/bestand.json). |
| Katalogstand | Git-Commit in **diesem** Repository. Er enthält Originale, lokale Regeln und Entscheidungen. Ein Quellcommit kann zu mehreren Katalogständen gehören. |
| Projektbindung | `agentenkatalog.json` im Zielprojekt mit der gewählten Einbettung oder Submodulbindung. Maßgeblich sind Katalogstand, Auswahl und Projektregeln. |
| Ersatz und Extra | Beim Ersatz übernimmt ein lokaler Baustein die Aufgabe. Ein Extra ist erfasst und inaktiv. Die [Zuordnung](upstream/mattpocock-skills/zuordnung.toml) nennt den Grund. |
| Lastenheft | Anforderungen und überprüfbare Kriterien beim Eigentümer. Wunsch, Beschluss und belegtes Ist bleiben getrennt. |
| ADR | Architecture Decision Record. Ein [Entscheidungsprotokoll](docs/adr/README.md) begründet die Wahl mit Alternativen, Folgen und Nachweisen. |
| Breaking Change | Eine vorhandene Zusage, Schnittstelle oder Befugnis gilt nach dem Wechsel nicht mehr unverändert. Auch geänderte Formulierungen können eine neue Außenwirkung verlangen. |
| Frühvotum und Schlussvotum | Erstes Urteil zum Entwurf und getrenntes Urteil zum tatsächlichen Diff. Beide gelten nur für das belegte Mandat und den angegebenen Stand. |

Die Begriffe beschreiben den Katalog. Im Zielprojekt führt `docs/agents/domain.md` zum dortigen Fachvokabular. [Beispiel für die Trennung der Akten](setups/entwicklung/knowledge/akten.md).
