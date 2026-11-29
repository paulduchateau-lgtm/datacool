# Estensione Chrome Datacool

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Italiano** · [Português](README.pt.md)

Prima che un messaggio parta verso Claude, ChatGPT o Gemini, l'estensione sostituisce con dei codici (`[[PER_5A1B2C]]`) i nomi del tuo dizionario, gli indirizzi e-mail, i numeri di telefono e gli identificativi. Il pannello laterale mostra cosa verrà sostituito, poi la risposta con i nomi veri. Tutto resta nel browser.

## Installazione

1. Scarica lo zip dalla [pagina delle release](https://github.com/paulduchateau-lgtm/datacool/releases/latest) e decomprimilo in una cartella che conserverai (Chrome legge l'estensione da quella cartella).
2. In Chrome, apri `chrome://extensions` e attiva la modalità sviluppatore (in alto a destra).
3. Fai clic su "Carica estensione non pacchettizzata" e scegli la cartella decompressa (quella che contiene `manifest.json`).
4. Fissa l'icona di datacool, poi ricarica le schede di Claude, ChatGPT o Gemini già aperte.

Ogni release indica l'impronta SHA-256 dello zip. Per aggiornare: sostituisci il contenuto della stessa cartella, fai clic sul pulsante di ricaricamento dell'estensione in `chrome://extensions`, poi ricarica le schede aperte. La cassaforte e il dizionario vengono conservati. Caricarla da un'altra cartella crea una nuova estensione, con una cassaforte vuota.

Dal sorgente:

```bash
cd extension
npm install
npm run build
```

Poi carica `extension/dist` allo stesso modo.

## Uso

1. Fai clic sull'icona: si apre il pannello. Scegli una passphrase (almeno 12 caratteri). Non viene salvata da nessuna parte: se la dimentichi, i codici già creati non si possono più ritradurre.
2. In «Dizionario e impostazioni», elenca le persone, le aziende e i progetti da sostituire sempre, con i loro soprannomi (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Puoi anche importare un file JSON `[{ "category": "PER", "term": "…" }]`.
3. Scrivi sul sito come al solito, con il pannello aperto. Quando invii, il pannello mostra cosa verrà sostituito: «Invia la versione protetta» oppure «Annulla».
4. La risposta in chiaro compare nel pannello, sotto «Ultima risposta, in chiaro».

L'interfaccia segue la lingua del browser (francese, inglese, spagnolo, tedesco, italiano, portoghese); «Dizionario e impostazioni» ti permette di sceglierne un'altra.

### Su qualsiasi sito

Claude, ChatGPT e Gemini sono protetti fin da subito: l'invio viene intercettato. Per un altro sito (un CRM, una webmail, Mission OS…), apri il pannello su quel sito e fai clic su «Attiva su questo sito». Chrome chiede l'accesso solo a quel sito; «Disattiva su questo sito» lo restituisce.

Su un sito che hai attivato, un pulsante «Proteggi» compare nell'angolo del campo in cui scrivi (area di testo, campo di testo, editor avanzato; mai un campo password). Sostituisce il testo del campo con la sua versione protetta, dopo la rilettura nel pannello. Poi invii con il pulsante del sito: su un sito sconosciuto, datacool non indovina cosa fa partire un invio, quindi non invia mai niente da solo. Scorciatoia: ⌘⇧E (Ctrl+Shift+E), che puoi cambiare in `chrome://extensions/shortcuts`.

Per leggere una risposta in chiaro, selezionala nella pagina, poi fai clic su «Leggi la selezione» nel pannello.

Il sito conserva quello che riceve: i codici. Su un'applicazione che conserva i tuoi dati (Mission OS, un CRM), le sue funzioni (ricerca, schede, collegamenti tra persone) lavorano quindi sui codici, e solo l'estensione può ritradurli.

### Varianti: refusi, iniziali, un nome da solo

L'estensione ricorda le persone, le aziende e i progetti che ha già visto (dizionario e messaggi precedenti, nella cassaforte cifrata). Una variante riceve lo stesso codice del nome completo: "JM" o "Jean-Michel" per Jean-Michel Bernard, "Marchetti" per Hélène Marchetti, "nova industires" per Nova Industrie. L'IA vede quindi una sola persona, e la risposta torna con il nome completo. Il pannello mostra ogni collegamento e il suo motivo; «separa» dà alla variante un codice suo. Se più nomi noti corrispondono, non viene collegato niente.

### Rilevamento dei nomi senza dizionario

In «Dizionario e impostazioni», sezione «Rilevamento dei nomi»: scarica da Hugging Face (580 MB) oppure importa il file `model_fp16.onnx` di `onnx-community/gliner_multi-v2.1`. Dimensione e impronta vengono verificate, poi il rilevamento si attiva. Il modello trova le persone, le aziende e i progetti che mancano nel dizionario, nel browser, senza inviare niente. Primo invio: circa 2 secondi di caricamento; dopo, meno di 100 ms. Non trova tutto: il dizionario resta utile per i soprannomi e i nomi da soli. Se il modello non può funzionare, non viene inviato niente.

Da sapere:

- Pannello chiuso, cassaforte bloccata o casella di scrittura non trovata: non viene inviato niente.
- Su un sito che hai attivato, non viene intercettato niente: se invii senza fare clic su «Proteggi», il testo parte così com'è.
- Tutto quello che scrivi nella casella di scrittura del sito, il sito lo vede prima dell'invio. Per un testo sensibile, scrivilo in «Scrivi qui», nel pannello.
- I file non sono protetti.
- Senza rilevamento dei nomi, un nome assente dal dizionario e senza una forma riconoscibile ("Mr Durand", "Sophie Garnier", "Durand SAS") parte così com'è.
- Dopo ogni aggiornamento dell'estensione, ricarica le schede già aperte.

Decisioni e limiti (in francese): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Sviluppo

```bash
npm test          # motore, cassaforte IndexedDB, passphrase, dizionario, lingue
npm run e2e       # estensione caricata in Chromium: una pagina che imita un sito di chat, e una pagina qualsiasi (modalità qualsiasi sito)
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # inoltre: il modello vero, dizionario vuoto
npm run typecheck
```

`npm run build:dev` aggiunge `localhost` e `127.0.0.1` ai siti coperti, per le pagine di test (`test/e2e/bench.html` su 127.0.0.1, `test/e2e/generic.html` su localhost). I selettori di ogni sito noto sono in `src/content/sites.ts`; i testi dell'interfaccia sono in `src/i18n.ts`.
