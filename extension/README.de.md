# Datacool-Erweiterung für Chrome

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · **Deutsch** · [Italiano](README.it.md) · [Português](README.pt.md)

Bevor eine Nachricht an Claude, ChatGPT oder Gemini geht, ersetzt die Erweiterung die Namen aus Ihrem Wörterbuch, E-Mail-Adressen, Telefonnummern und Kennungen durch Codes (`[[PER_5A1B2C]]`). Der Seitenbereich zeigt, was ersetzt wird, und danach die Antwort mit den echten Namen. Alles bleibt im Browser.

## Installation

1. Laden Sie die ZIP-Datei von der [Release-Seite](https://github.com/paulduchateau-lgtm/datacool/releases/latest) herunter und entpacken Sie sie in einen Ordner, den Sie behalten (Chrome liest die Erweiterung aus diesem Ordner).
2. Öffnen Sie in Chrome `chrome://extensions` und aktivieren Sie den Entwicklermodus (oben rechts).
3. Klicken Sie auf „Entpackte Erweiterung laden“ und wählen Sie den entpackten Ordner (den, der `manifest.json` enthält).
4. Heften Sie das datacool-Symbol an und laden Sie dann die bereits geöffneten Tabs mit Claude, ChatGPT oder Gemini neu.

Jedes Release nennt den SHA-256-Fingerabdruck der ZIP-Datei. Zum Aktualisieren: Ersetzen Sie den Inhalt desselben Ordners, klicken Sie in `chrome://extensions` auf die Schaltfläche zum Neuladen der Erweiterung und laden Sie dann die geöffneten Tabs neu. Ihr Tresor und Ihr Wörterbuch bleiben erhalten. Wenn Sie sie aus einem anderen Ordner laden, entsteht eine neue Erweiterung mit leerem Tresor.

Aus dem Quellcode:

```bash
cd extension
npm install
npm run build
```

Laden Sie dann `extension/dist` auf dieselbe Weise.

## Nutzung

1. Klicken Sie auf das Symbol: Der Bereich öffnet sich. Wählen Sie eine Passphrase (mindestens 12 Zeichen). Sie wird nirgends gespeichert: Wenn Sie sie vergessen, lassen sich die bereits erzeugten Codes nicht mehr zurückübersetzen.
2. Tragen Sie unter „Wörterbuch und Einstellungen“ die Personen, Unternehmen und Projekte ein, die immer ersetzt werden sollen, mit ihren Spitznamen (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Sie können auch eine JSON-Datei `[{ "category": "PER", "term": "…" }]` importieren.
3. Schreiben Sie wie gewohnt auf der Website, mit geöffnetem Bereich. Beim Senden zeigt der Bereich, was ersetzt wird: „Geschützte Fassung senden“ oder „Abbrechen“.
4. Die Antwort im Klartext erscheint im Bereich unter „Letzte Antwort, im Klartext“.

Die Oberfläche folgt der Sprache des Browsers (Französisch, Englisch, Spanisch, Deutsch, Italienisch, Portugiesisch); unter „Wörterbuch und Einstellungen“ können Sie eine andere wählen.

### Auf jeder Website

Claude, ChatGPT und Gemini sind ohne weitere Einstellung geschützt: Das Senden wird abgefangen. Für eine andere Website (ein CRM, ein Webmailer, Mission OS…) öffnen Sie den Bereich auf dieser Website und klicken auf „Auf dieser Website aktivieren“. Chrome fragt nur nach Zugriff auf diese Website; „Auf dieser Website deaktivieren“ entzieht ihn wieder.

Auf einer Website, die Sie aktiviert haben, erscheint in der Ecke des Feldes, in das Sie schreiben (Textbereich, Textfeld, Rich-Text-Editor; nie ein Passwortfeld), eine Schaltfläche „Schützen“. Sie ersetzt den Text des Feldes durch seine geschützte Fassung, nach Prüfung im Bereich. Gesendet wird dann mit der Schaltfläche der Website selbst: Auf einer unbekannten Website errät datacool nicht, was ein Senden auslöst, und sendet deshalb nie selbst etwas. Tastenkürzel: ⌘⇧E (Strg+Umschalt+E), änderbar unter `chrome://extensions/shortcuts`.

Um eine Antwort im Klartext zu lesen, markieren Sie sie auf der Seite und klicken dann im Bereich auf „Auswahl lesen“.

Die Website speichert, was sie erhält: die Codes. Bei einer Anwendung, die Ihre Daten aufbewahrt (Mission OS, ein CRM), arbeiten deren eigene Funktionen (Suche, Datensätze, Verknüpfungen zwischen Personen) dann mit Codes, und nur die Erweiterung kann sie zurückübersetzen.

### Varianten: Tippfehler, Initialen, ein Name allein

Die Erweiterung merkt sich die Personen, Unternehmen und Projekte, die sie schon gesehen hat (Wörterbuch und frühere Nachrichten, im verschlüsselten Tresor). Eine Variante erhält denselben Code wie der vollständige Name: „JM“ oder „Jean-Michel“ für Jean-Michel Bernard, „Marchetti“ für Hélène Marchetti, „nova industires“ für Nova Industrie. Die KI sieht also eine einzige Person, und die Antwort kommt mit dem vollständigen Namen zurück. Der Bereich zeigt jede Verknüpfung und ihren Grund; „trennen“ gibt der Variante einen eigenen Code. Passen mehrere bekannte Namen, wird nichts verknüpft.

### Namenserkennung ohne Wörterbuch

Unter „Wörterbuch und Einstellungen“, Abschnitt „Namenserkennung“: Laden Sie die Datei `model_fp16.onnx` aus `onnx-community/gliner_multi-v2.1` von Hugging Face herunter (580 MB) oder importieren Sie sie. Größe und Fingerabdruck werden geprüft, dann wird die Erkennung aktiviert. Das Modell findet Personen, Unternehmen und Projekte, die nicht im Wörterbuch stehen, im Browser, ohne etwas zu senden. Erstes Senden: etwa 2 Sekunden Ladezeit; danach unter 100 ms. Es findet nicht alles: Das Wörterbuch bleibt für Spitznamen und alleinstehende Namen nützlich. Kann das Modell nicht laufen, wird nichts gesendet.

Gut zu wissen:

- Bereich geschlossen, Tresor gesperrt oder Eingabefeld nicht gefunden: Es wird nichts gesendet.
- Auf einer Website, die Sie aktiviert haben, wird nichts abgefangen: Wenn Sie senden, ohne auf „Schützen“ zu klicken, geht der Text unverändert raus.
- Was Sie in das Eingabefeld der Website tippen, sieht die Website schon vor dem Senden. Schreiben Sie sensible Texte unter „Hier schreiben“, im Bereich.
- Dateien werden nicht geschützt.
- Ohne Namenserkennung geht ein Name, der nicht im Wörterbuch steht und keine erkennbare Form hat („Herr Durand“, „Sophie Garnier“, „Durand SAS“), unverändert raus.
- Laden Sie nach jeder Aktualisierung der Erweiterung die bereits geöffneten Tabs neu.

Entscheidungen und Grenzen (auf Französisch): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Entwicklung

```bash
npm test          # Engine, IndexedDB-Tresor, Passphrase, Wörterbuch, Sprachen
npm run e2e       # Erweiterung in Chromium geladen: eine Seite, die eine Chat-Website nachahmt, und eine gewöhnliche Seite (Modus „jede Website“)
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # zusätzlich: das echte Modell, leeres Wörterbuch
npm run typecheck
```

`npm run build:dev` fügt `localhost` und `127.0.0.1` zu den abgedeckten Websites hinzu, für die Testseiten (`test/e2e/bench.html` auf 127.0.0.1, `test/e2e/generic.html` auf localhost). Die Selektoren jeder bekannten Website stehen in `src/content/sites.ts`; die Texte der Oberfläche in `src/i18n.ts`.
