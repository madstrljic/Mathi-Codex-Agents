# 0022 · Geteilte Zustände vom Wunsch bis zur Lieferung

12. Dezember 2026 · Beschlossen für Entwicklung und Architektur

## Anlass

Auch wenn ein Händlerprofil, ein Kontosaldo oder eine Freigabe über getrennte Dateien hinweg wirken, kennt jede Vertragsseite nur einen Teil der Folgen. Die Gegenprobe über zwei PRs (im lokalen Prüfarchiv) verliert eine einzelne Zusage ohne Änderung der gebundenen Bytes. Eine zweite, korrekte Bindung an dieselbe ID verdeckt den Verlust. Eine Quersuche kann solche Fehler finden, aber nicht ausschließen.

## Entscheidung

Der Lotse führt die Klärung. Ein ausdrücklich gewünschtes Grill Me bleibt auch im Bestand lesend. Bei erteilter Dokumentation führt der bestehende Weg über Grill with Docs zu den Akten der Eigentümer. Die Übernahme der Originale und ihre Lizenz bleiben unberührt. Korrigiert ist die lokale Zuordnung für Gespräche im Bestand.

Architekten fragen bereits am Wunsch, wer einen Zustand schreibt, schützt und liest. Sie vertreten die früheren und die neuen Pflichten einzeln durch Planung, Übergabe, Korrektur und Abnahme. Ein gemeinsamer Elternbereich begründet keine pauschale Betroffenheit. Eine einzelne entfernte Bindung bleibt prüfpflichtig, auch wenn die Datei oder ID weiter existiert. Beim Entfall eines Objekts gilt das für das Objekt **und** seine früheren Rollen. Der Implementierer prüft den vollständigen Diff und gibt Widersprüche im fertigen PR-Text zurück.

Die fachliche Ergänzung zu [Wirkung v1](../../setups/architektur/knowledge/wirkung.md) ist eine optionale, versionierte [Zustandsdatei](../../setups/architektur/knowledge/zustandswirkung.md) im Zielprojekt. Die Definitionen verbleiben bei den Eigentümern. Für Projekte mit diesem Register berechnet die [Lieferprüfung](../../setups/entwicklung/knowledge/github.md) den Zustandsbericht an beiden Git-Ständen erneut. Ein widersprüchlicher Codebericht, eine bloße Sammelsichtung oder ein veralteter Nachfolger genügt auch bei Wiederaufnahme nicht. Die manuelle Bewertung der Originale, aller beteiligten Voten und fachlicher Widersprüche bleibt notwendig.

## Alternativen und Folgen

- Gemeinsame Codepfade und Symbolbindungen allein erfassen externe Zustände und entfallene Einzelpflichten unvollständig. Die Compileranalyse bleibt zuständig für Symbole. Die Ergänzung liest versionierte Daten mit der Python-Standardbibliothek.
- Ein pauschaler Vollscan jedes Nachbarn erhöht die Last und sperrt unabhängige Tickets. Der gerichtete Weg begrenzt die Suche. Breite Dateien bleiben konservativ, bei unklarer Vorgeschichte braucht es zusätzlich die letzte bestätigte Basis.
- Ein zentraler Graphdienst oder Markierungen im Produktcode würden Installation und Übernahme erschweren. Das lokale Register erfordert dafür Pflege, Gegenproben und unabhängige Verbrauchersuche. Nicht dokumentierte Zusammenhänge können fehlen.
- Die Sperre gilt für die Lieferung, nicht für das Sammeln neuer Belege. Ein positives Architekturvotum an genau diesem Ziel ist bei ermittelten Eigentümern erforderlich. Es bestätigt keinen Produktauftrag. Ein Rechner kann weder Vollständigkeit aller Fachstimmen noch Wahrheitsgehalt des PR-Texts garantieren.

Erprobung und Grenzen (im lokalen Prüfarchiv)
