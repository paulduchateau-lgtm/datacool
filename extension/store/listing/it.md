# Scheda del Chrome Web Store, italiano

## Nome

datacool

## Descrizione breve (109 caratteri su 132)

Il Chrome Web Store riprende la descrizione del manifest (`_locales/it/messages.json`, generata da `build.mjs`). Niente da inserire.

> Pseudonimizza i tuoi messaggi prima di Claude, ChatGPT e Gemini, e rimette i nomi veri in un pannello locale.

## Descrizione estesa

```text
datacool sostituisce nomi, indirizzi e-mail, numeri e identificativi dei tuoi messaggi con dei codici prima che partano verso Claude, ChatGPT o Gemini. Quando arriva la risposta, il pannello laterale la mostra con i nomi veri. La tabella che collega ogni codice al suo valore resta cifrata nel tuo browser.

Come funziona
• Scrivi come al solito. All'invio, il pannello mostra cosa verrà sostituito e cosa riceverà il sito: «Claire Martin» diventa [[PER_5A1B2C]]. Invii la versione protetta oppure annulli.
• Una variante mantiene lo stesso codice. «Claire», «Martin» o un errore di battitura vengono collegati al nome già visto, e il pannello spiega perché.
• La risposta dell'IA appare con i nomi veri nel pannello, non nella pagina del sito.
• Su un altro sito (un CRM, una webmail) attivi datacool dal pannello. Chrome chiede l'accesso solo a quel sito e nei suoi campi di scrittura compare un pulsante «Proteggi».

Rilevamento dei nomi
Il tuo dizionario elenca le persone, le aziende e i progetti da sostituire sempre. In via facoltativa, un modello di rilevamento (GLiNER, 580 MB, scaricato da Hugging Face quando lo chiedi) trova anche i nomi assenti dal dizionario. Funziona nel browser.

Cosa resta da te
L'estensione non ha server, account né telemetria. La cassaforte è cifrata con una chiave derivata dalla tua frase segreta (PBKDF2, AES-256-GCM). Nel dubbio non parte nulla: una cassaforte bloccata, un pannello chiuso o un campo di scrittura introvabile bloccano l'invio.

Limiti
• Solo testo: i file allegati non sono protetti.
• Senza il modello, un nome assente dal dizionario esce così com'è. Con il modello, alcuni nomi possono ancora sfuggire.
• Ciò che scrivi nel campo del sito, il sito lo vede prima dell'invio. Per un testo sensibile, scrivi nella zona «Scrivi qui» del pannello.
• Su un sito attivato, un messaggio inviato senza fare clic su «Proteggi» esce così com'è.

Interfaccia in francese, inglese, spagnolo, tedesco, italiano e portoghese.

Codice sorgente (Apache-2.0): https://github.com/paulduchateau-lgtm/datacool
Privacy: https://datacool.ijen.fr/privacy.html
```
