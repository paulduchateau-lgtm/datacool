# Datacool

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Italiano** · [Português](README.pt.md)

Datacool ti permette di lavorare con un'IA esterna (ChatGPT, Claude, Mistral…) su documenti riservati senza consegnarle i nomi, i recapiti, i numeri e gli importi che contengono.

Funziona sul tuo computer o sul tuo server. Sostituisce ogni informazione sensibile con un codice e conserva la corrispondenza cifrata dalla tua parte. Quando torna la risposta dell'IA, rimette i valori reali al posto dei codici.

```
Prima        Riunione del 12 marzo con Claire Moreau (Nova Industrie), IBAN FR76 3000 6000 0112 3456 7890 189.
Inviato      Riunione del 12 marzo con [[PER_3F9A1C2B]] ([[ORG_81D04E77]]), IBAN [[REF_C02B5A19]].
Risposta     [[PER_3F9A1C2B]] deve approvare l'addendum entro fine mese.
Ripristinato Claire Moreau deve approvare l'addendum entro fine mese.
```

All'interno di un progetto i codici restano gli stessi da un documento all'altro, così l'IA può seguire chi fa cosa senza sapere chi sono.

> La pseudonimizzazione reversibile non è anonimizzazione. Datacool riduce ciò che esce dal tuo ambiente; non garantisce la conformità al GDPR e non intercetta tutto (vedi [Limiti](#limiti)).

## Due prodotti

| | A cosa serve | Dove | Per iniziare |
|---|---|---|---|
| **Datacool Studio** | Documenti: PDF, Word, fogli di calcolo, scansioni. Li carichi, controlli l'elenco dei riferimenti, esporti la versione protetta, poi ripristini la risposta. | Sul tuo Mac o sul tuo server | [Installare in locale (Mac)](#installare-in-locale-mac) |
| **Datacool per Chrome** | Conversazioni in Claude, ChatGPT e Gemini. Ogni messaggio viene controllato in un pannello laterale prima di partire, e la risposta compare lì con i nomi reali. | Nel tuo browser | [`extension/README.it.md`](extension/README.it.md) · [Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) |

Entrambi usano lo stesso formato di codice e le stesse regole di rilevamento. Il motore dell'estensione, **Datacool Lite** ([`lite/`](lite/README.md)), è una libreria TypeScript senza dipendenze che altre applicazioni possono integrare.

Il resto di questo documento riguarda Studio; l'estensione ha il suo [README](extension/README.it.md). Le interfacce di entrambi i prodotti sono disponibili in francese, inglese, spagnolo, tedesco, italiano e portoghese, secondo la lingua del browser.

## Come funziona (Studio)

1. Importazione di PDF (testo o scansione), DOCX, TXT, Markdown, immagini, CSV, XLSX e JSON. Il formato viene riconosciuto dal contenuto del file, qualunque sia l'estensione, e ogni file viene cifrato appena arriva.
2. Rilevamento, con più motori che si completano a vicenda: regole e validatori (IBAN, SIREN, e-mail, numeri di telefono…), il modello GLiNER eseguito in locale per i nomi di persone e organizzazioni, un dizionario specifico del progetto, poi propagazione dei valori già noti.
3. Costruzione dell'elenco dei riferimenti: ogni persona, organizzazione o numero diventa un'entità con un codice univoco. Le varianti probabili ("C. Moreau", "Moreau" da solo) vengono proposte per il collegamento, e decidi tu.
4. Esportazione controllata. Un secondo passaggio rilegge ogni file pseudonimizzato e trattiene quelli che contengono ancora un valore sospetto. Se il motore di rilevamento non è disponibile, non esce niente.
5. Ripristino: incolli la risposta dell'IA e i codici del progetto vengono sostituiti dai valori reali, in locale. I codici sconosciuti o alterati vengono segnalati.

Per i fogli di calcolo, regole per colonna scelgono la trasformazione: codice, valore fittizio, intervallo di importo, spostamento di data, rimozione o mantenuto così com'è.

Tutto passa da un'API HTTP (`/api/v1`). L'interfaccia web è solo uno dei suoi client, quindi un'altra applicazione può chiamare Datacool come servizio privato.

## Stack

| Livello | Scelta |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, SQLite, migrazioni Alembic |
| Rilevamento | GLiNER `gliner_multi-v2.1` (locale, offline), regole e validatori interni |
| OCR | Apple Vision su Mac, Tesseract in un container |
| Cifratura | AES-256-GCM (libreria `cryptography`), una chiave per progetto, protetta da una chiave principale conservata nel portachiavi di macOS o in un file segreto |
| Interfaccia | React, Vite, Tailwind, servita dall'API sulla stessa porta |
| Strumenti | uv (Python), npm (interfaccia), pytest |
| Distribuzione su server | Docker, Caddy (HTTPS) |

Nessuna chiamata a un LLM esterno, nessuna telemetria, nessun font o script caricato da Internet.

## Installare in locale (Mac)

Requisiti: un Mac con Apple Silicon e 8 GB di memoria, [uv](https://docs.astral.sh/uv/) e Node.js.

```bash
brew install uv node
```

```bash
scripts/install-mac.sh
```

```bash
scripts/start-mac.sh
```

L'installazione scarica Python 3.12, le dipendenze e il modello GLiNER (circa 1,2 GB). Dopo, Datacool funziona senza Internet.

Apri http://127.0.0.1:8765. La documentazione interattiva dell'API è su http://127.0.0.1:8765/api/v1/docs. Datacool ascolta solo su 127.0.0.1.

Il modello GLiNER (circa 2,6 GB in memoria) viene caricato solo al primo rilevamento e scaricato dopo 15 minuti di inattività; il rilevamento successivo attende allora circa 10 s.

Al primo avvio viene creata una chiave principale nel portachiavi di macOS (servizio `fr.datacool.app`). **Senza di essa, i progetti non si possono leggere.** I dati si trovano in `~/Library/Application Support/Datacool/`.

Dettagli e risoluzione dei problemi: [`docs/INSTALL_MAC.md`](docs/INSTALL_MAC.md). Installazione su server (Linux, Docker): [`docs/INSTALL_SERVER.md`](docs/INSTALL_SERVER.md). Queste guide sono in francese.

### Provarlo con il corpus fittizio

Il repository contiene una serie di documenti inventati (l'azienda Nova Industrie: contratto, verbali di riunione, esportazione CRM, contratto di locazione scansionato…) con trappole volute, descritte in `demo/nova/TRAPS.md`.

```bash
cd backend && uv run datacool demo load ../demo/nova
```

Poi apri il progetto nell'interfaccia, avvia l'elaborazione, controlla l'elenco dei riferimenti ed esporta.

### Sviluppare

```bash
cd backend && uv sync --group demo --extra ner
```

```bash
cd backend && DATACOOL_MODE=mac uv run --extra ner datacool serve
```

Per lavorare sull'interfaccia con il ricaricamento a caldo, avvia Vite in un secondo terminale (http://127.0.0.1:5173, l'API si raggiunge tramite il proxy di Vite). Il server deve allora accettare quell'origine: aggiungi `DATACOOL_ALLOWED_ORIGINS='["http://127.0.0.1:5173"]'` al comando precedente.

```bash
cd frontend && npm ci && npm run dev
```

Test (nessun accesso di rete in uscita):

```bash
cd backend && uv run pytest
```

`uv run datacool --help` elenca il resto: backup, rotazione delle chiavi, account di servizio, modelli, misure di prestazione.

## Limiti

- Il rilevamento è imperfetto: sui nostri set fittizi trova dall'83 al 97% delle menzioni protette a seconda del set (`docs/BENCHMARK.md`). Ciò che nessun motore rileva esce in chiaro: controlla l'elenco dei riferimenti prima di esportare.
- Una qualifica, un luogo o un numero lasciato in chiaro può bastare a riconoscere qualcuno (identificazione indiretta).
- Perdere la chiave principale rende i dati irrecuperabili. Il suo backup e la sua rotazione sono procedure manuali.
- Non ancora verificato in condizioni reali: installazione su un Mac nuovo, immagine amd64, distribuzione su Scaleway.
- Estensione Chrome: protegge solo il testo (un file allegato con il pulsante del sito parte così com'è). Senza il suo modello di rilevamento, un nome assente dal dizionario e senza una forma riconoscibile esce in chiaro.

Elenco completo: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md). Avanzamento per fase: [`ROADMAP.md`](ROADMAP.md).

## Documentazione

I documenti qui sotto sono in francese.

| File | Contenuto |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Moduli, modello dei dati, API |
| [`SECURITY.md`](SECURITY.md), [`THREAT_MODEL.md`](THREAT_MODEL.md) | Misure di sicurezza, modello delle minacce |
| [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md), [`docs/openapi-v1.json`](docs/openapi-v1.json) | Contratti dell'API v1 |
| [`docs/BENCHMARK.md`](docs/BENCHMARK.md) | Misure di rilevamento e di prestazione |
| [`docs/DEPLOY_SCALEWAY.md`](docs/DEPLOY_SCALEWAY.md) | Distribuzione come servizio privato |
| [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md) | Dipendenze e licenze |
| [`docs/adr/`](docs/adr/) | Decisioni di architettura |
| [`extension/README.it.md`](extension/README.it.md) | Estensione Chrome: installazione, uso, test (in italiano) |
| [`lite/README.md`](lite/README.md) | Datacool Lite, il motore TypeScript |
| [`PRODUCT_SPEC.md`](PRODUCT_SPEC.md), [`UX_SPEC.md`](UX_SPEC.md) | Specifica di prodotto, decisioni UX |
| [`TEST_PLAN.md`](TEST_PLAN.md) | Cosa coprono i test |

## Licenza

Apache 2.0, vedi [`LICENSE`](LICENSE) e [`NOTICE`](NOTICE). Il modello GLiNER, scaricato all'installazione, ha una sua licenza (Apache 2.0).
