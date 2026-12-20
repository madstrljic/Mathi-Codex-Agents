# Lokale Wirkung

Die Rollen dieses Setups brauchen Lese- und Schreibzugriff auf den Arbeitsbaum des Zielprojekts, eine Shell für Git, Tests und die Katalogwerkzeuge und nach Möglichkeit eine getrennte Instanz für Unteragenten. Lesender Netzzugriff dient der Recherche in Primärquellen.

## Umfang

| Erlaubt | Ohne Liefermandat nicht ausgeführt |
| --- | --- |
| Dateien im Arbeitsbaum anlegen und ändern | `git push`, auch nicht für Research-Branches |
| Lokale Commits und lokale Branches | Pull Request oder Merge Request eröffnen oder ändern |
| Tests, Typprüfung und Katalogwerkzeuge ausführen | Issues, Labels oder Kommentare bei einem Dienst anlegen oder ändern |
| GitHub-Ereignisse lokal am Commit abgleichen | Actions oder sonstige Dienstworkflows starten oder bestätigen |
| Aus dem Netz lesen | `git remote add` oder das Ändern eines Remotes |
| `git fetch` für das Submodul `.agentenkatalog` | Jede andere Veröffentlichung bei einem Dienst |

Grundlage ist `docs/adr/0005-keine-externen-mutationen.md` im Katalog. Die Projektregel kann den Umfang enger fassen. Weiter fassen kann ihn nur ein Liefermandat, das der Nutzer in `docs/agents/lieferung.md` auf der Basis committet hat: für Push, PR, Prüfkommentar, PR-Approve, Merge und, wenn das Mandat ihn nennt, den Abschluss gelieferter Issues nach `skills/pr-vorbereitung` Schritt 7 (`docs/adr/0036-lieferung-mit-mandat.md`). Die Rolle legt das Mandat nie selbst an und ändert es nie.

## Verhalten an der Grenze

Verlangt ein Original oder der Auftrag einen nicht ausgeführten Schritt, entfällt genau dieser Schritt. Die Rolle arbeitet lokal weiter und nennt im Bericht den entfallenen Schritt mit Fundstelle. Der Nutzer kann ihn selbst ausführen.

Verlangt der Auftrag ohne Liefermandat einen Pull Request, liefert die Rolle dafür nach `skills/pr-vorbereitung` eine Datei im Projekt mit Titel und Text und nur bei belegtem GitHub-Ziel und vollständiger Freigabe den Befehl für den Nutzer. Sie liest die geschriebene Datei, bevor sie die Lieferung meldet. Lässt sich der Befehl nicht aus dem Repository belegen, nennt sie die fehlenden Angaben und meldet keine Lieferung.

Fehlt die Shell, liefert die Rolle die Dateien und nennt die Befehle, die noch auszuführen sind. Fehlt eine getrennte Instanz, nennt sie das unabhängige Urteil als fehlenden Nachweis.

Die Grenze ist eine Anweisung. Die tatsächlichen Rechte bestimmt die Zielumgebung.
