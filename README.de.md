# Datacool

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · **Deutsch** · [Italiano](README.it.md) · [Português](README.pt.md)

Mit Datacool arbeiten Sie mit einer externen KI (ChatGPT, Claude, Mistral…) an vertraulichen Dokumenten, ohne ihr die Namen, Kontaktdaten, Nummern und Beträge zu übergeben, die darin stehen.

Datacool läuft auf Ihrem Rechner oder auf Ihrem Server. Es ersetzt jede sensible Angabe durch einen Platzhalter und bewahrt die Zuordnung verschlüsselt bei Ihnen auf. Wenn die Antwort der KI zurückkommt, setzt es die echten Werte wieder an die Stelle der Platzhalter.

```
Vorher         Besprechung am 12. März mit Claire Moreau (Nova Industrie), IBAN FR76 3000 6000 0112 3456 7890 189.
Gesendet       Besprechung am 12. März mit [[PER_3F9A1C2B]] ([[ORG_81D04E77]]), IBAN [[REF_C02B5A19]].
Antwort        [[PER_3F9A1C2B]] muss den Nachtrag vor Monatsende genehmigen.
Wiederhergest. Claire Moreau muss den Nachtrag vor Monatsende genehmigen.
```

Innerhalb eines Projekts bleiben die Platzhalter von einem Dokument zum nächsten gleich. So kann die KI verfolgen, wer was tut, ohne zu wissen, um wen es sich handelt.

> Umkehrbare Pseudonymisierung ist keine Anonymisierung. Datacool verringert, was Ihre Umgebung verlässt; es garantiert keine DSGVO-Konformität und erkennt nicht alles (siehe [Grenzen](#grenzen)).

## Zwei Produkte

| | Wofür | Wo | Erste Schritte |
|---|---|---|---|
| **Datacool Studio** | Dokumente: PDF, Word, Tabellen, Scans. Sie legen sie ab, prüfen die Referenzliste, exportieren die geschützte Fassung und stellen dann die Antwort wieder her. | Auf Ihrem Mac oder Ihrem Server | [Lokal installieren (Mac)](#lokal-installieren-mac) |
| **Datacool für Chrome** | Unterhaltungen in Claude, ChatGPT und Gemini. Jede Nachricht wird in einer Seitenleiste geprüft, bevor sie abgeht, und die Antwort erscheint dort mit den echten Namen. | In Ihrem Browser | [`extension/README.de.md`](extension/README.de.md) · [Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) |

Beide verwenden dasselbe Platzhalterformat und dieselben Erkennungsregeln. Die Engine der Erweiterung, **Datacool Lite** ([`lite/`](lite/README.md)), ist eine TypeScript-Bibliothek ohne Abhängigkeiten, die andere Anwendungen einbinden können.

Der Rest dieses Dokuments behandelt Studio; die Erweiterung hat ihr eigenes [README](extension/README.de.md). Die Oberflächen beider Produkte gibt es auf Französisch, Englisch, Spanisch, Deutsch, Italienisch und Portugiesisch, je nach Sprache des Browsers.

## So funktioniert es (Studio)

1. Import von PDF (Text oder gescannt), DOCX, TXT, Markdown, Bildern, CSV, XLSX und JSON. Das Format wird am Inhalt der Datei erkannt, unabhängig von der Endung, und jede Datei wird gleich beim Eingang verschlüsselt.
2. Erkennung durch mehrere Engines, die sich ergänzen: Regeln und Prüfroutinen (IBAN, SIREN, E-Mail-Adressen, Telefonnummern…), das lokal ausgeführte Modell GLiNER für Namen von Personen und Organisationen, ein projekteigenes Wörterbuch und schließlich die Übertragung bereits bekannter Werte.
3. Aufbau der Referenzliste: Jede Person, Organisation oder Nummer wird zu einer Entität mit einem eindeutigen Platzhalter. Wahrscheinliche Varianten ("C. Moreau", "Moreau" allein) werden zur Verknüpfung vorgeschlagen, und Sie entscheiden.
4. Kontrollierter Export. Ein zweiter Durchgang liest jede pseudonymisierte Datei erneut und hält jede zurück, die noch einen verdächtigen Wert enthält. Ist die Erkennungs-Engine nicht verfügbar, geht nichts hinaus.
5. Wiederherstellung: Sie fügen die Antwort der KI ein, und die Platzhalter des Projekts werden lokal durch die echten Werte ersetzt. Unbekannte oder veränderte Platzhalter werden markiert.

Bei Tabellen bestimmen spaltenweise Regeln die Umwandlung: Platzhalter, erfundener Wert, Betragsspanne, Datumsverschiebung, Entfernen oder unverändert lassen.

Alles läuft über eine HTTP-API (`/api/v1`). Die Weboberfläche ist nur einer ihrer Clients, sodass eine andere Anwendung Datacool als privaten Dienst aufrufen kann.

## Technik

| Ebene | Wahl |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, SQLite, Alembic-Migrationen |
| Erkennung | GLiNER `gliner_multi-v2.1` (lokal, offline), eigene Regeln und Prüfroutinen |
| OCR | Apple Vision auf dem Mac, Tesseract im Container |
| Verschlüsselung | AES-256-GCM (Bibliothek `cryptography`), ein Schlüssel pro Projekt, geschützt durch einen Hauptschlüssel im macOS-Schlüsselbund oder in einer geheimen Datei |
| Oberfläche | React, Vite, Tailwind, von der API auf demselben Port ausgeliefert |
| Werkzeuge | uv (Python), npm (Oberfläche), pytest |
| Server-Bereitstellung | Docker, Caddy (HTTPS) |

Kein Aufruf eines externen LLM, keine Telemetrie, keine Schrift und kein Skript aus dem Internet.

## Lokal installieren (Mac)

Voraussetzungen: ein Mac mit Apple Silicon und 8 GB Arbeitsspeicher, [uv](https://docs.astral.sh/uv/) und Node.js.

```bash
brew install uv node
```

```bash
scripts/install-mac.sh
```

```bash
scripts/start-mac.sh
```

Die Installation lädt Python 3.12, die Abhängigkeiten und das Modell GLiNER herunter (etwa 1,2 GB). Danach funktioniert Datacool ohne Internet.

Öffnen Sie http://127.0.0.1:8765. Die interaktive API-Dokumentation finden Sie unter http://127.0.0.1:8765/api/v1/docs. Datacool lauscht nur auf 127.0.0.1.

Das Modell GLiNER (etwa 2,6 GB im Arbeitsspeicher) wird erst bei der ersten Erkennung geladen und nach 15 Minuten ohne Nutzung entladen; die nächste Erkennung wartet dann etwa 10 s.

Beim ersten Start wird im macOS-Schlüsselbund ein Hauptschlüssel angelegt (Dienst `fr.datacool.app`). **Ohne ihn lassen sich die Projekte nicht lesen.** Die Daten liegen in `~/Library/Application Support/Datacool/`.

Details und Fehlerbehebung: [`docs/INSTALL_MAC.md`](docs/INSTALL_MAC.md). Installation auf einem Server (Linux, Docker): [`docs/INSTALL_SERVER.md`](docs/INSTALL_SERVER.md). Diese Anleitungen sind auf Französisch.

### Mit dem fiktiven Korpus ausprobieren

Das Repository enthält eine Reihe erfundener Dokumente (die Firma Nova Industrie: Vertrag, Besprechungsnotizen, CRM-Export, gescannter Mietvertrag…) mit absichtlich eingebauten Fallen, beschrieben in `demo/nova/TRAPS.md`.

```bash
cd backend && uv run datacool demo load ../demo/nova
```

Öffnen Sie dann das Projekt in der Oberfläche, starten Sie die Verarbeitung, prüfen Sie die Referenzliste und exportieren Sie.

### Entwickeln

```bash
cd backend && uv sync --group demo --extra ner
```

```bash
cd backend && DATACOOL_MODE=mac uv run --extra ner datacool serve
```

Um an der Oberfläche mit Hot Reload zu arbeiten, starten Sie Vite in einem zweiten Terminal (http://127.0.0.1:5173, die API wird über den Proxy von Vite erreicht). Der Server muss dann diesen Ursprung zulassen: Ergänzen Sie den vorherigen Befehl um `DATACOOL_ALLOWED_ORIGINS='["http://127.0.0.1:5173"]'`.

```bash
cd frontend && npm ci && npm run dev
```

Tests (ohne ausgehenden Netzwerkzugriff):

```bash
cd backend && uv run pytest
```

`uv run datacool --help` listet den Rest auf: Sicherungen, Schlüsselrotation, Dienstkonten, Modelle, Leistungsmessungen.

## Grenzen

- Die Erkennung ist unvollkommen: Auf unseren fiktiven Datensätzen findet sie je nach Datensatz 83 bis 97 % der zu schützenden Erwähnungen (`docs/BENCHMARK.md`). Was keine Engine erkennt, geht im Klartext hinaus: Prüfen Sie die Referenzliste vor dem Export.
- Eine Berufsbezeichnung, ein Ort oder eine Nummer im Klartext kann genügen, um jemanden zu erkennen (indirekte Identifizierung).
- Geht der Hauptschlüssel verloren, sind die Daten nicht wiederherstellbar. Sicherung und Rotation des Schlüssels sind manuelle Abläufe.
- Noch nicht unter realen Bedingungen geprüft: Installation auf einem frisch eingerichteten Mac, amd64-Image, Bereitstellung bei Scaleway.
- Chrome-Erweiterung: Sie schützt nur Text (eine über die Schaltfläche der Website angehängte Datei geht unverändert hinaus). Ohne ihr Erkennungsmodell geht ein Name, der nicht im Wörterbuch steht und keine erkennbare Form hat, im Klartext hinaus.

Vollständige Liste: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md). Fortschritt nach Phasen: [`ROADMAP.md`](ROADMAP.md).

## Dokumentation

Die folgenden Dokumente sind auf Französisch.

| Datei | Inhalt |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Module, Datenmodell, API |
| [`SECURITY.md`](SECURITY.md), [`THREAT_MODEL.md`](THREAT_MODEL.md) | Sicherheitsmaßnahmen, Bedrohungsmodell |
| [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md), [`docs/openapi-v1.json`](docs/openapi-v1.json) | Verträge der API v1 |
| [`docs/BENCHMARK.md`](docs/BENCHMARK.md) | Erkennungs- und Leistungsmessungen |
| [`docs/DEPLOY_SCALEWAY.md`](docs/DEPLOY_SCALEWAY.md) | Bereitstellung als privater Dienst |
| [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md) | Abhängigkeiten und Lizenzen |
| [`docs/adr/`](docs/adr/) | Architekturentscheidungen |
| [`extension/README.de.md`](extension/README.de.md) | Chrome-Erweiterung: Installation, Verwendung, Tests (auf Deutsch) |
| [`lite/README.md`](lite/README.md) | Datacool Lite, die TypeScript-Engine |
| [`PRODUCT_SPEC.md`](PRODUCT_SPEC.md), [`UX_SPEC.md`](UX_SPEC.md) | Produktspezifikation, UX-Entscheidungen |
| [`TEST_PLAN.md`](TEST_PLAN.md) | Was die Tests abdecken |

## Lizenz

Apache 2.0, siehe [`LICENSE`](LICENSE) und [`NOTICE`](NOTICE). Das Modell GLiNER, das bei der Installation heruntergeladen wird, hat eine eigene Lizenz (Apache 2.0).
