# Estensione Chrome Datacool

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Italiano** · [Português](README.pt.md)

Prima che un messaggio parta verso Claude, ChatGPT o Gemini, l'estensione sostituisce con dei codici (`[[PER_5A1B2C]]`) i nomi del tuo dizionario, gli indirizzi e-mail, i numeri di telefono e gli identificativi. Il pannello laterale mostra cosa verrà sostituito, poi la risposta con i nomi veri. Tutto resta nel browser.

## Installazione

Calcola cinque minuti, più il download del modello di rilevamento (580 MB).

### 1. Aggiungerla a Chrome

1. Apri la [scheda di datacool sul Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) e fai clic su «Aggiungi a Chrome», poi su «Aggiungi estensione».
2. Se in Chrome è attiva la protezione avanzata di Navigazione sicura, compare una finestra di avviso. Chrome la mostra per ogni estensione di un account sviluppatore recente; non segnala un problema in datacool. Prosegui con l'installazione.
3. Per tenere l'icona in vista, fai clic sul pezzo di puzzle a destra della barra degli indirizzi, poi sulla puntina accanto a datacool.
4. Ricarica le schede di Claude, ChatGPT o Gemini già aperte.

### 2. Prepararla

1. Fai clic sull'icona di datacool: il pannello si apre a destra della pagina.
2. Scegli una passphrase di almeno 12 caratteri, poi fai clic su «Crea la cassaforte». Non viene salvata da nessuna parte: se la dimentichi, i codici già creati non potranno più essere ritradotti.
3. Le impostazioni si aprono su «Rilevamento dei nomi». Fai clic su «Scarica da Hugging Face (580 MB)» e accetta l'accesso a huggingface.co che Chrome chiede per questo download. **Senza questo modello, vengono sostituiti solo i nomi del tuo dizionario, le e-mail, i telefoni e gli identificativi**: un nome come «Paul» parte in chiaro. Finché il modello manca, il pannello lo segnala in alto.
4. Facoltativo: nella stessa scheda, elenca le persone, le aziende e i progetti da sostituire sempre, con i loro soprannomi (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Puoi anche importare un file JSON `[{ "category": "PER", "term": "…" }]`.

### Aggiornare

Chrome aggiorna da solo le estensioni del Chrome Web Store. La cassaforte e il dizionario restano.

### Versione GitHub (modalità sviluppatore)

Per provare una versione non ancora pubblicata sul Chrome Web Store. Ha un identificativo diverso da quella dello store, quindi una cassaforte propria, vuota all'inizio: esporta il dizionario dall'una e importalo nell'altra. Non tenere mai attive le due insieme: ciascuna intercetterebbe l'invio.

#### 1. Ottenere la cartella dell'estensione

1. Apri l'[ultima versione](https://github.com/paulduchateau-lgtm/datacool/releases/latest). In «Assets», fai clic su `datacool-extension-<versione>.zip`.
2. Decomprimi lo zip (doppio clic su Mac; clic destro e poi «Estrai tutto» su Windows). Ottieni una cartella che contiene `manifest.json`.
3. Metti questa cartella dove resterà, per esempio in `Documenti`. Chrome legge l'estensione da questa cartella a ogni avvio: se viene spostata o eliminata, l'estensione scompare.

#### 2. Aggiungerla a Chrome

1. Digita `chrome://extensions` nella barra degli indirizzi.
2. In alto a destra, attiva «Modalità sviluppatore».
3. Fai clic su «Carica estensione non pacchettizzata» e scegli la cartella del passo 1.
4. datacool compare nell'elenco. Per tenere l'icona in vista, fai clic sul pezzo di puzzle a destra della barra degli indirizzi, poi sulla puntina accanto a datacool.
5. Ricarica le schede di Claude, ChatGPT o Gemini già aperte.

#### Aggiornare la versione GitHub

Scarica il nuovo zip e sostituisci il contenuto della **stessa cartella**. In `chrome://extensions`, fai clic sul pulsante di ricarica di datacool, poi ricarica le schede aperte. Cassaforte e dizionario restano. Caricare l'estensione da un'altra cartella ne crea una nuova, con la cassaforte vuota. Ogni versione indica l'impronta SHA-256 dello zip.

### Dal codice sorgente

```bash
cd extension
npm install
npm run build
```

Poi carica `extension/dist` allo stesso modo.

## Uso

1. Scrivi su Claude, ChatGPT o Gemini come sempre, con il pannello aperto.
2. All'invio, il pannello mostra cosa verrà sostituito: «Invia la versione protetta» o «Annulla».
3. La risposta compare in chiaro nel pannello, sotto «Ultima risposta, in chiaro».

Nel primo messaggio di una conversazione che contiene codici, datacool aggiunge una frase che spiega all'IA che sono pseudonimi da riprendere così come sono. Senza, l'IA spesso comincia stupendosene. Si disattiva in «Dizionario e impostazioni».

L'interfaccia segue la lingua del browser (francese, inglese, spagnolo, tedesco, italiano, portoghese); «Dizionario e impostazioni» ti permette di sceglierne un'altra.

### Su qualsiasi sito

Claude, ChatGPT e Gemini sono protetti fin da subito: l'invio viene intercettato. Per un altro sito (un CRM, una webmail, Mission OS…), fai clic sull'icona di datacool nella barra degli strumenti di Chrome, mentre sei su quel sito: il pannello si apre con il pulsante «Attiva su questo sito». Fai clic su di esso. Chrome chiede l'accesso solo a quel sito; «Disattiva su questo sito» lo restituisce.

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
