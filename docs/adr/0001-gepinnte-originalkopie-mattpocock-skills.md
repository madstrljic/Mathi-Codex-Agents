# 0001 Gepinnte Originalkopie von mattpocock/skills

Status: beschlossen am 10.12.2026 durch Fable im Nutzerauftrag, Katalogbasis `c640c0b`. Am selben Tag nach der Nachprüfung des Werkzeugs präzisiert: Erstbestand und Modus unter Bereitstellung.

## Herkunft

- Quelle `https://github.com/mattpocock/skills`
- Commit `1fffdf0c54d934d4cde43044cdf7477ec5284dfd` vom 09.12.2026, Plugin 1.3.2 laut `.claude-plugin/plugin.json`
- Lizenz MIT, Copyright (c) 2026 Matt Pocock, Datei `LICENSE` am Pin

## Entscheidung

Der Katalog führt eine bytegleiche Kopie ausgewählter Pfade dieses Commits unter `upstream/mattpocock-skills/`. Übertragen werden genau diese Pfade des Gitbaums.

| Pfad am Pin | Inhalt |
| --- | --- |
| `LICENSE` | Lizenztext, bleibt bei der Kopie |
| `.claude-plugin/plugin.json` | Liste der 27 dokumentierten Skills |
| `skills/` mit allen Dateien darunter | 40 Skillordner samt Begleitdateien und die README der Sammelordner |

Nicht übertragen werden `docs/`, `CHANGELOG.md`, `README.md`, `SCOPE.md`, `scripts/`, `.agents/`, `.out-of-scope/` und alles Übrige. Die Dateien unter `docs/` sind textgleich mit den Website-Seiten. Kein Skill verweist auf sie. `scripts/link-skills.sh` verlinkt in Nutzerordner und passt nicht zur projektgebundenen Auswahl.

Neben den Originalen liegen drei Katalogdateien. `herkunft.toml` nennt Quelle, Lizenz und Auswahl. `zuordnung.toml` ordnet jeden Skillordner ein. `bestand.json` hält Commit, Entscheidung, Verlauf und je Datei Git-Blob-ID und Modus. Diese drei Namen sind in der Kopie reserviert.

`upstream/.gitattributes` setzt `* -text`. Git wandelt damit keine Zeilenenden. Die Regel liegt im Ordner, damit sie auch in Testkopien und im Submodul gilt.

## Bereitstellung

Codex überträgt die Dateien mechanisch mit dem Werkzeug des Katalogs. `<Quelle>` steht für ein lokales Git-Repository mit dem unten genannten damaligen Commit. Die Befehle dokumentieren den Erstimport. Für den gewählten Stand gilt `upstream/mattpocock-skills/bestand.json`.

```powershell
python shared/tools/herkunft.py vergleichen mattpocock-skills --quelle <Quelle> --commit 1fffdf0c54d934d4cde43044cdf7477ec5284dfd
python shared/tools/herkunft.py uebernehmen mattpocock-skills --quelle <Quelle> --commit 1fffdf0c54d934d4cde43044cdf7477ec5284dfd --entscheidung docs/adr/0001-gepinnte-originalkopie-mattpocock-skills.md
python shared/tools/herkunft.py pruefen
```

Das Werkzeug liest den Baum mit `git ls-tree` und die Inhalte mit `git cat-file`. Es führt in der Quelle nichts aus.

Der Erstbestand war ein Einmalfall. Für seine Vorbereitung wurden mit ausdrücklicher Autorisierung 153 Git-Blobs des Pins unter `upstream/mattpocock-skills/` materialisiert. 30 davon lagen außerhalb der Auswahl, nämlich die Dateien unter `docs/` und `CHANGELOG.md`. Sie stammten eindeutig aus dieser eigenen Vorbereitung, waren unverändert und wurden mit derselben Autorisierung entfernt. Übrig blieben die 123 originalen Git-Blobs aus `skills/`, `LICENSE` und `.claude-plugin/plugin.json`.

Daraus folgt keine allgemeine Befugnis. Bytegleichheit mit dem Pin berechtigt nicht dazu, eine vorhandene Datei zu entfernen oder zu überschreiben. Auf der damaligen Kopie mit 153 Dateien hält derselbe Erstimport heute an. Ohne Bestand ist keine Datei verwaltet. Das Werkzeug meldet jede nie verwaltete Datei außerhalb der Auswahl als Konflikt `lokal fremd`, auch mit `--abweichungen-verwerfen`. Eine Datei am Pfad eines Originals mit dessen Bytes bleibt stehen und geht in den Bestand ein. Die Regeln für spätere Wechsel und für den Modus im Git-Index stehen in ADR 0009.

Am Pin nennt der Bestand 123 Dateien und 40 Skillordner. Ein Original ist ausführbar: `skills/misc/git-guardrails-claude-code/scripts/block-dangerous-git.sh` mit Modus `100755`. Der Nachtest am echten Pin bestätigt diese Zahlen und unter Linux den Dateimodus 0755. Beleg des Nachtests (im lokalen Prüfarchiv)

## Alternativen

- **Git-Submodul der Quelle.** Verworfen. Ein Zielprojekt hätte ein Submodul im Submodul, und der Check könnte die Auswahl nicht auf geprüfte Pfade begrenzen.
- **Installation über das Plugin oder `scripts/link-skills.sh`.** Verworfen. Beides legt Skills im Nutzerordner ab. Der Stand wäre je Rechner verschieden und im Projekt nicht versioniert.
- **Kopie einschließlich `docs/` und `CHANGELOG.md`.** Im Entwurf vorgesehen, hier verworfen. Der Auftrag schließt den Nachdruck von Website-Texten aus.
- **Nur die 27 dokumentierten Skills.** Verworfen. Die übrigen 13 sind unter derselben Lizenz verfügbar und einzeln brauchbar. Die Zuordnung trennt sie.

## Folgen

- Der Katalogcheck vergleicht jede Datei der Kopie mit dem Bestand. Eine bearbeitete, fehlende oder zusätzliche Datei ist ein Katalogfehler.
- Die Website-Dokumentation ist nicht im Katalog. Wer sie braucht, liest sie an der Quelle.
- Ein anderer Commit oder eine andere Quelle braucht einen neuen Record. Siehe ADR 0009.
