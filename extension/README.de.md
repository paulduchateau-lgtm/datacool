# Datacool-Erweiterung für Chrome

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · **Deutsch** · [Italiano](README.it.md) · [Português](README.pt.md)

Bevor eine Nachricht an Claude, ChatGPT oder Gemini abgeht, ersetzt die Erweiterung die Namen aus Ihrem Wörterbuch, E-Mail-Adressen, Telefonnummern und Kennungen durch Codes (`[[PER_5A1B2C]]`). Die Seitenleiste zeigt, was ersetzt wird, und danach die Antwort mit den echten Namen. Alles bleibt im Browser.

Die Oberfläche der Erweiterung ist vorerst auf Französisch. Die Beschriftungen unten werden auf Französisch zitiert, mit Übersetzung.

## Installieren

1. Laden Sie `datacool-extension-0.1.0.zip` von der [Release-Seite](https://github.com/paulduchateau-lgtm/datacool/releases/latest) herunter und entpacken Sie die Datei in einen Ordner, den Sie behalten (Chrome liest die Erweiterung aus diesem Ordner).
2. Öffnen Sie in Chrome `chrome://extensions` und schalten Sie den Entwicklermodus ein (oben rechts).
3. Klicken Sie auf "Entpackte Erweiterung laden" und wählen Sie den entpackten Ordner (den, der `manifest.json` enthält).
4. Heften Sie das datacool-Symbol an und laden Sie dann alle bereits geöffneten Tabs mit Claude, ChatGPT oder Gemini neu.

Jedes Release nennt den SHA-256-Fingerabdruck der ZIP-Datei. Zum Aktualisieren: Ersetzen Sie den Inhalt desselben Ordners, klicken Sie in `chrome://extensions` auf die Schaltfläche zum Neuladen der Erweiterung und laden Sie dann die geöffneten Tabs neu. Ihr Tresor und Ihr Wörterbuch bleiben erhalten. Wenn Sie die Erweiterung aus einem anderen Ordner laden, erhalten Sie eine neue Erweiterung mit leerem Tresor.

Aus dem Quellcode:

```bash
cd extension
npm install
npm run build
```

Laden Sie dann `extension/dist` auf dieselbe Weise.

## Verwenden

1. Klicken Sie auf das Symbol: Die Seitenleiste öffnet sich. Wählen Sie eine Passphrase (mindestens 12 Zeichen). Sie wird nirgends gespeichert: Wenn Sie sie vergessen, lassen sich die bereits erstellten Codes nicht mehr zurücklesen.
2. Tragen Sie unter « Dictionnaire et réglages » (Wörterbuch und Einstellungen) die Personen, Firmen und Projekte ein, die immer ersetzt werden sollen, mit ihren Spitznamen (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Sie können auch eine JSON-Datei `[{ "category": "PER", "term": "…" }]` importieren.
3. Schreiben Sie wie gewohnt auf der Website, bei geöffneter Seitenleiste. Beim Senden zeigt die Seitenleiste, was ersetzt wird: « Envoyer la version protégée » (geschützte Fassung senden) oder « Annuler » (abbrechen).
4. Die Antwort im Klartext erscheint in der Seitenleiste unter « Dernière réponse » (letzte Antwort).

### Varianten: Tippfehler, Initialen, ein Name allein

Die Erweiterung merkt sich die Personen, Firmen und Projekte, die sie schon gesehen hat (Wörterbuch und frühere Nachrichten, im verschlüsselten Tresor). Eine Variante erhält denselben Code wie der vollständige Name: "JM" oder "Jean-Michel" für Jean-Michel Bernard, "Marchetti" für Hélène Marchetti, "nova industires" für Nova Industrie. Die KI sieht also eine einzige Person, und die Antwort kommt mit dem vollständigen Namen zurück. Die Seitenleiste zeigt jede Verknüpfung und ihren Grund; « séparer » (trennen) gibt der Variante einen eigenen Code. Passen mehrere bekannte Namen, wird nichts verknüpft.

### Namenserkennung ohne Wörterbuch

Unter « Dictionnaire et réglages », Abschnitt « Détection des noms » (Namenserkennung): Laden Sie die Datei `model_fp16.onnx` aus `onnx-community/gliner_multi-v2.1` von Hugging Face herunter (580 MB) oder importieren Sie sie. Größe und Fingerabdruck werden geprüft, danach schaltet sich die Erkennung ein. Das Modell findet Personen, Firmen und Projekte, die nicht im Wörterbuch stehen, im Browser und ohne etwas zu senden. Erstes Senden: etwa 2 Sekunden Ladezeit; danach unter 100 ms. Es findet nicht alles: Das Wörterbuch bleibt nützlich für Spitznamen und alleinstehende Namen. Kann das Modell nicht laufen, wird nichts gesendet.

Gut zu wissen:

- Seitenleiste geschlossen, Tresor gesperrt oder Eingabefeld nicht gefunden: Es wird nichts gesendet.
- Was Sie in das Eingabefeld der Website tippen, sieht die Website schon vor dem Senden. Schreiben Sie sensible Texte deshalb in « Rédiger ici » (hier verfassen), in der Seitenleiste.
- Dateien werden nicht geschützt.
- Ohne Namenserkennung geht ein Name, der nicht im Wörterbuch steht und keine erkennbare Form hat ("M. Durand", "Sophie Garnier", "Durand SAS"), unverändert hinaus.
- Laden Sie nach jeder Aktualisierung der Erweiterung die bereits geöffneten Tabs neu.

Entscheidungen und Grenzen (auf Französisch): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Entwicklung

```bash
npm test          # engine, IndexedDB vault, passphrase, dictionary
npm run e2e       # extension loaded in Chromium on a local page that mimics a chat site
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # also: the real model, empty dictionary
npm run typecheck
```

`npm run build:dev` fügt `localhost` zu den abgedeckten Websites hinzu, für die Testseite (`test/e2e/bench.html`). Die Selektoren jeder Website stehen in `src/content/sites.ts`.
