# Vom Zustand zur Deklaration und zurück

Welches Kriterium verbindet diesen Zustand mit welchem Code? Rufe den [Belegpfad](../tools/belegpfad.py) in der Git-Wurzel am vollständigen lokalen Commit auf. Die Zuordnungen stammen aus dem [Wirkungsindex](wirkung.md) und den [Zustandsrollen](zustandswirkung.md) desselben Commits. Nutze Python ab 3.11 und Git über vertrauenswürdige absolute Suchpfade außerhalb des Projekts. Für Symboltreffer gelten zusätzlich die Voraussetzungen der Codeanalyse mit Node und `ARCH_TYPESCRIPT`.

```powershell
$tool = '.agentenkatalog/setups/architektur/tools/belegpfad.py'
$I = git rev-parse HEAD
python -IB $tool $I BESTELLUNG
python -IB $tool $I BUCHEN
python -IB $tool --kurz $I BUCHEN
python -IB $tool $I 'kasse.ts#buchen'
python -IB $tool $I 'kasse.ts'
```

Wähle pro Aufruf genau eine Zustands-ID, Anforderungs-ID oder exakte Bindung. Die letzten beiden Beispiele setzen entsprechende Einträge in `symbols` und `files` voraus. Ein Pfad sucht ausschließlich die ganze Datei. Ein Symbol braucht seine eigene Zuordnung. Gemeinsame Bindungen liefern mehrere IDs. Eine ID führt zu allen ihren direkten Belegen und Rollen, auch als reiner Leser. Ist dieselbe Zeichenfolge als ID und Pfad eingetragen, bleibt die Anfrage auch bei fehlender Datei mehrdeutig und liefert keine Treffer.

1. Prüfe `commit` und `query`. Folge in `requirements` je ID dem Eigentümer `owner` und der ersten Spalte des Lastenhefts unter `ref` und `line`. Eine mit der ID beginnende Kriterienzeile hat Vorrang vor beiläufigen Erwähnungen. Ohne solche Zeile dient die erste Erwähnung nur als Suchhilfe.
2. Lies in `roles` den Zustand `state`, dessen Eigentümer, die Rolle und den Zweck. Bei `purpose: null` kläre den Zweck am Original. Bei leerer Liste ist keine Rolle belegt. Fehlt im Altbestand `architektur/zustaende.json`, bleiben direkte Belege sichtbar und die Zustandsfrage offen.
3. Öffne unter `symbols` die JS/TS-Deklarationen in `file` von `start` bis einschließlich `end`, ab Zeile 1. Mit `file#name` führt der Rückweg zu den gebundenen IDs. Unter `files` stehen gesondert ganze Dateien. Prüfe das tatsächliche Verhalten und die unabhängige Gegenprobe am Original. Bei Umzug dieselbe ID an beiden Commits aufrufen und mit dem [Lebenslauf](archiv.md) abgleichen.

Exit **1** meldet `gaps`. Unbekannte oder mehrdeutige Schlüssel, ungültige Zuordnungen, fehlende Originale und veraltete Fingerabdrücke beim Eigentümer klären und erneut prüfen. Fehlende Dateipfade bleiben aus den Treffern ausgeschlossen. Bei vielen fehlenden Dateien zeigt `--kurz` den angefragten Pfad, alle Lücken der ausgegebenen IDs und höchstens fünf weitere fehlende Dateipfade. `gap_count` zählt alle Meldungen, `omitted_files` die ausgelassenen Pfade. Treffer und Exit bleiben gleich. Für die vollständige Liste ohne `--kurz` wiederholen.

Exit **0** bestätigt nur die Navigation. Für die [Wirkungsprüfung](../skills/wirkungspruefung/SKILL.md) bleiben beide vollständigen Diffberichte, Aufrufer, Laufzeitverhalten und externe Verbraucher gesondert zu prüfen. Die Fundstellen erteilen keine Freigabe.
