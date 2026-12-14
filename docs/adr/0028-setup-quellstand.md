# 0028 · Aktualisiertes Einrichtungsoriginal bei unveränderter Projektübernahme

14. Dezember 2026 · Katalogpfade am gebundenen Commit für Tageslauf, Architektur und Prüfprotokoll

- `docs/adr/0024-taegliche-quellenpflege.md`
- `docs/architektur/katalog/README.md`
- `.scratch/quellenpflege/2026-12-14.md`

## Anlass und Quelle

Katalogbasis `6d875b170d1247aadbd7737cae65c3029cd58300`. Die Quelle https://github.com/mattpocock/skills wechselt von `8497ce434abe59d36dc159ef47d46b4f84912c4f` auf `dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf`. [Vergleich der beiden Stände](https://github.com/mattpocock/skills/compare/8497ce434abe59d36dc159ef47d46b4f84912c4f...dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf). Die frühere Bindung dokumentiert [ADR 0017](0017-entscheidungswege-und-quellenstand.md).

## Entscheidung und Alternativen

Der Pfleger übernimmt nach Prüfung die unveränderte Quellkopie. Der [lokale Ersatz](../../shared/skills/projektuebernahme/SKILL.md) bleibt für direkte und indirekte Einrichtungsaufträge zuständig. Den früheren Stand zu halten würde den bereits entschiedenen Updateweg ohne Schutzgewinn aussetzen. Die Aktivierung des Originals würde dagegen unter anderem das Recht zum Anlegen von Labels berühren und gehört nicht zum Auftrag.

- **Herkunft Q1 und Q2.** [Änderung 1589](https://github.com/mattpocock/skills/pull/1589) ergänzt in der README ein Beispiel zur Installation eines einzelnen Skills an einer festen Revision. [Änderung 1598](https://github.com/mattpocock/skills/pull/1598) beschränkt das Umbenennungsangebot für alte Kontextdateien auf Glossare und verweist bei verlinkten Regeldateien auf das Linkziel. Beide Changesets und die README liegen außerhalb der Kopie. Nur `skills/engineering/setup-matt-pocock-skills/SKILL.md` ändert sich darin. Lizenz, Plugin, Modus und die drei Projektvorlagen sind gleich.
- **Entwicklung Q3 und Q4.** [Zuordnung](../../upstream/mattpocock-skills/zuordnung.toml) und [Aufrufregeln](../../setups/entwicklung/knowledge/originale.md) gelten unverändert. Die Hinweise aus `code-review`, `implement-spec`, `to-spec`, `to-tickets`, `triage` und `wayfinder` führen weiter zum Ersatz. Auch `ask-matt` ist ersetzt. Trotz unterschiedlicher Aussagen in der Quellanleitung und ihrem Original zur Labelanlage richten wir weder Labels noch Remotes ein. Der neue Installationsbefehl wird nicht ausgeführt.
- **Projektübernahme Q5 und Q6.** [ADR 0012](0012-geschuetzte-projektuebernahme.md) schützt Einstiegsdateien. Ein funktionierender Einstiegslink auf eine zulässige reguläre Datei innerhalb des Projekts bleibt erhalten. Externe und defekte Ziele sperren die Einrichtung. Eine Kontextdatei bleibt bei der Einrichtung unangetastet. Über eine Migration entscheidet der Auftraggeber getrennt.

## Wann ein späteres Projektupdate anhalten kann

Die [Kopienprüfung](../../shared/tools/uebernahme.py) vergleicht auch ersetzte Originale. Bei einer eigenständig installierten gleichnamigen Kopie unter `.agents/skills` oder `.claude/skills` ist die bisherige Fassung `200b2da` nun abweichend. Der Plan hält vor dem Schreiben an. Die neue Fassung `abea3e8` ergibt lediglich einen Hinweis. Im Konflikt entscheidet das Projekt über `--behalten <Pfad>` oder eine eigene Bereinigung. Die ältere Skillbeschreibung nennt auch `--ersetzen` für Kopien. Das Werkzeug unterstützt diese Option dort nicht. Die Projektregel und die Schutzlogik bleiben unberührt.

## Übergabe und Rückweg

Die Freigabe setzt die geprüfte Katalogänderung mit allen Bereichsvoten und der unabhängigen Szenario-Prüfung voraus. Der Prüfstand im genannten Katalogprotokoll gilt nur für den bezeichneten Vergleich. Der Katalogcommit lässt sich mit `git log -1 --diff-filter=A -- docs/adr/0028-setup-quellstand.md` finden. Bestehende Projektbindungen bleiben erhalten. Bei einem Fehler den Tageslauf anhalten und über eine neue Entscheidung mit eigenem Gegencommit zurückgehen.
