# Datacool-Erweiterung für Chrome

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · **Deutsch** · [Italiano](README.it.md) · [Português](README.pt.md)

Bevor eine Nachricht an Claude, ChatGPT oder Gemini geht, ersetzt die Erweiterung die Namen aus Ihrem Wörterbuch, E-Mail-Adressen, Telefonnummern und Kennungen durch Codes (`[[PER_5A1B2C]]`). Der Seitenbereich zeigt, was ersetzt wird, und danach die Antwort mit den echten Namen. Alles bleibt im Browser.

## Installation

Rechnen Sie mit fünf Minuten, dazu der Download des Erkennungsmodells (580 MB).

### 1. Zu Chrome hinzufügen

1. Öffnen Sie die [datacool-Seite im Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) und klicken Sie auf „Zu Chrome hinzufügen“, dann auf „Erweiterung hinzufügen“.
2. Ist in Chrome das erweiterte Safe Browsing aktiviert, erscheint ein Warnfenster. Chrome zeigt es bei jeder Erweiterung eines neuen Entwicklerkontos; es weist nicht auf ein Problem in datacool hin. Setzen Sie die Installation fort.
3. Damit das Symbol sichtbar bleibt, klicken Sie auf das Puzzleteil rechts neben der Adressleiste und dann auf die Stecknadel neben datacool.
4. Laden Sie bereits geöffnete Tabs mit Claude, ChatGPT oder Gemini neu.

### 2. Einrichten

1. Klicken Sie auf das datacool-Symbol: Der Bereich öffnet sich rechts neben der Seite.
2. Wählen Sie eine Passphrase mit mindestens 12 Zeichen und klicken Sie auf „Tresor anlegen“. Sie wird nirgends gespeichert: Wenn Sie sie vergessen, lassen sich die bereits erzeugten Codes nicht mehr zurückübersetzen.
3. Die Einstellungen öffnen sich bei „Namenserkennung“. Klicken Sie auf „Von Hugging Face herunterladen (580 MB)“ und erlauben Sie den Zugriff auf huggingface.co, den Chrome für diesen Download erfragt. **Ohne dieses Modell werden nur die Namen aus Ihrem Wörterbuch, E-Mail-Adressen, Telefonnummern und Kennungen ersetzt**: Ein Vorname wie „Paul“ geht im Klartext raus. Solange das Modell fehlt, weist der Bereich oben darauf hin.
4. Optional: Tragen Sie im selben Tab die Personen, Firmen und Projekte ein, die immer ersetzt werden sollen, mit ihren Kurznamen (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Auch eine JSON-Datei `[{ "category": "PER", "term": "…" }]` lässt sich importieren.

### Aktualisieren

Chrome aktualisiert Erweiterungen aus dem Chrome Web Store selbst. Tresor und Wörterbuch bleiben erhalten.

### GitHub-Version (Entwicklermodus)

Zum Testen einer Version, die noch nicht im Chrome Web Store ist. Sie hat eine andere ID als die Store-Version und damit einen eigenen, anfangs leeren Tresor: Exportieren Sie das Wörterbuch aus der einen und importieren Sie es in die andere. Lassen Sie nie beide gleichzeitig aktiv, sonst würden beide das Senden abfangen.

#### 1. Den Ordner der Erweiterung holen

1. Öffnen Sie die [neueste Version](https://github.com/paulduchateau-lgtm/datacool/releases/latest). Klicken Sie unter „Assets“ auf `datacool-extension-<Version>.zip`.
2. Entpacken Sie die Zip-Datei (Doppelklick auf dem Mac, unter Windows Rechtsklick und „Alle extrahieren“). Sie erhalten einen Ordner, der `manifest.json` enthält.
3. Legen Sie diesen Ordner dort ab, wo er bleiben kann, zum Beispiel in `Dokumente`. Chrome liest die Erweiterung bei jedem Start aus diesem Ordner: Wird er verschoben oder gelöscht, verschwindet die Erweiterung.

#### 2. Zu Chrome hinzufügen

1. Geben Sie `chrome://extensions` in die Adressleiste ein.
2. Schalten Sie oben rechts den „Entwicklermodus“ ein.
3. Klicken Sie auf „Entpackte Erweiterung laden“ und wählen Sie den Ordner aus Schritt 1.
4. datacool erscheint in der Liste. Damit das Symbol sichtbar bleibt, klicken Sie auf das Puzzleteil rechts neben der Adressleiste und dann auf die Stecknadel neben datacool.
5. Laden Sie bereits geöffnete Tabs mit Claude, ChatGPT oder Gemini neu.

#### GitHub-Version aktualisieren

Laden Sie die neue Zip-Datei herunter und ersetzen Sie den Inhalt **desselben Ordners**. Klicken Sie in `chrome://extensions` auf die Neuladen-Schaltfläche von datacool und laden Sie die offenen Tabs neu. Tresor und Wörterbuch bleiben erhalten. Wird die Erweiterung aus einem anderen Ordner geladen, entsteht eine neue, mit leerem Tresor. Jede Version nennt den SHA-256-Fingerabdruck der Zip-Datei.

### Aus dem Quellcode

```bash
cd extension
npm install
npm run build
```

Laden Sie dann `extension/dist` auf dieselbe Weise.

## Nutzung

1. Schreiben Sie auf Claude, ChatGPT oder Gemini wie gewohnt, bei geöffnetem Bereich.
2. Beim Senden zeigt der Bereich, was ersetzt wird: „Geschützte Fassung senden“ oder „Abbrechen“.
3. Die Antwort erscheint im Klartext im Bereich, unter „Letzte Antwort, im Klartext“.

In der ersten Nachricht einer Unterhaltung mit Codes fügt datacool einen Satz an, der der KI erklärt, dass es Pseudonyme sind, die sie unverändert übernehmen soll. Ohne ihn wundert sich die KI oft zuerst darüber. Er lässt sich unter „Wörterbuch und Einstellungen“ abschalten.

Die Oberfläche folgt der Sprache des Browsers (Französisch, Englisch, Spanisch, Deutsch, Italienisch, Portugiesisch); unter „Wörterbuch und Einstellungen“ können Sie eine andere wählen.

### Auf jeder Website

Claude, ChatGPT und Gemini sind ohne weitere Einstellung geschützt: Das Senden wird abgefangen. Für eine andere Website (ein CRM, ein Webmailer, Mission OS…) klicken Sie auf dieser Website auf das datacool-Symbol in der Chrome-Symbolleiste: Der Bereich öffnet sich mit der Schaltfläche „Auf dieser Website aktivieren“. Klicken Sie darauf. Chrome fragt nur nach Zugriff auf diese Website; „Auf dieser Website deaktivieren“ entzieht ihn wieder.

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
