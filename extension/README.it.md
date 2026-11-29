# Estensione Chrome di Datacool

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Italiano** · [Português](README.pt.md)

Prima che un messaggio parta verso Claude, ChatGPT o Gemini, l'estensione sostituisce con dei codici (`[[PER_5A1B2C]]`) i nomi del tuo dizionario, le e-mail, i numeri di telefono e gli identificativi. Il pannello laterale mostra cosa verrà sostituito, poi la risposta con i nomi reali. Tutto resta nel browser.

Per ora l'interfaccia dell'estensione è in francese. Le etichette qui sotto sono citate in francese, con una traduzione.

## Installare

1. Scarica `datacool-extension-0.1.0.zip` dalla [pagina delle release](https://github.com/paulduchateau-lgtm/datacool/releases/latest) e decomprimilo in una cartella che conserverai (Chrome legge l'estensione da quella cartella).
2. In Chrome, apri `chrome://extensions` e attiva la modalità sviluppatore (in alto a destra).
3. Clicca "Carica estensione non pacchettizzata" e scegli la cartella decompressa (quella che contiene `manifest.json`).
4. Fissa l'icona di datacool, poi ricarica le schede di Claude, ChatGPT o Gemini già aperte.

Ogni release indica l'impronta SHA-256 dello zip. Per aggiornare: sostituisci il contenuto della stessa cartella, clicca il pulsante di ricaricamento dell'estensione in `chrome://extensions`, poi ricarica le schede aperte. Il tuo vault e il tuo dizionario vengono conservati. Caricarla da un'altra cartella crea una nuova estensione, con un vault vuoto.

Dai sorgenti:

```bash
cd extension
npm install
npm run build
```

Poi carica `extension/dist` allo stesso modo.

## Usare

1. Clicca l'icona: si apre il pannello. Scegli una passphrase (almeno 12 caratteri). Non viene salvata da nessuna parte: se la dimentichi, i codici già creati non si possono più rileggere.
2. In « Dictionnaire et réglages » (dizionario e impostazioni), elenca le persone, le aziende e i progetti da sostituire sempre, con i loro soprannomi (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Puoi anche importare un file JSON `[{ "category": "PER", "term": "…" }]`.
3. Scrivi sul sito come al solito, con il pannello aperto. Quando invii, il pannello mostra cosa verrà sostituito: « Envoyer la version protégée » (invia la versione protetta) o « Annuler » (annulla).
4. La risposta in chiaro compare nel pannello, sotto « Dernière réponse » (ultima risposta).

### Varianti: errori di battitura, iniziali, un nome da solo

L'estensione ricorda le persone, le aziende e i progetti che ha già visto (dizionario e messaggi precedenti, nel vault cifrato). Una variante riceve lo stesso codice del nome completo: "JM" o "Jean-Michel" per Jean-Michel Bernard, "Marchetti" per Hélène Marchetti, "nova industires" per Nova Industrie. L'IA vede quindi una sola persona, e la risposta torna con il nome completo. Il pannello mostra ogni collegamento e il suo motivo; « séparer » (separa) dà alla variante un codice proprio. Se più nomi noti sono compatibili, non viene collegato niente.

### Rilevamento dei nomi senza dizionario

In « Dictionnaire et réglages », sezione « Détection des noms » (rilevamento dei nomi): scarica da Hugging Face (580 MB) o importa il file `model_fp16.onnx` di `onnx-community/gliner_multi-v2.1`. Dimensione e impronta vengono verificate, poi il rilevamento si attiva. Il modello trova persone, aziende e progetti assenti dal dizionario, nel browser, senza inviare niente. Primo invio: circa 2 secondi di caricamento; dopo, meno di 100 ms. Non trova tutto: il dizionario resta utile per i soprannomi e i nomi da soli. Se il modello non può funzionare, non viene inviato niente.

Da sapere:

- Pannello chiuso, vault bloccato o casella di testo non trovata: non viene inviato niente.
- Tutto ciò che digiti nella casella di testo del sito, il sito lo vede prima dell'invio. Per un testo sensibile, scrivilo in « Rédiger ici » (scrivi qui), nel pannello.
- I file non sono protetti.
- Senza rilevamento dei nomi, un nome assente dal dizionario e senza una forma riconoscibile ("M. Durand", "Sophie Garnier", "Durand SAS") parte così com'è.
- Dopo ogni aggiornamento dell'estensione, ricarica le schede già aperte.

Decisioni e limiti (in francese): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Sviluppo

```bash
npm test          # engine, IndexedDB vault, passphrase, dictionary
npm run e2e       # extension loaded in Chromium on a local page that mimics a chat site
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # also: the real model, empty dictionary
npm run typecheck
```

`npm run build:dev` aggiunge `localhost` ai siti coperti, per la pagina di test (`test/e2e/bench.html`). I selettori di ogni sito sono in `src/content/sites.ts`.
