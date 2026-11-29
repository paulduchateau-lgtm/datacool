# Datacool Chrome extension

[Français](README.md) · **English** · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Before a message leaves for Claude, ChatGPT or Gemini, the extension replaces the names in your dictionary, e-mails, phone numbers and identifiers with codes (`[[PER_5A1B2C]]`). The side panel shows what will be replaced, then the answer with the real names. Everything stays in the browser.

The extension's interface is in French for now. The labels below are quoted in French, with a translation.

## Install

1. Download `datacool-extension-0.1.0.zip` from the [releases page](https://github.com/paulduchateau-lgtm/datacool/releases/latest) and unzip it into a folder you will keep (Chrome reads the extension from that folder).
2. In Chrome, open `chrome://extensions` and turn on developer mode (top right).
3. Click "Load unpacked" and choose the unzipped folder (the one that contains `manifest.json`).
4. Pin the datacool icon, then reload any Claude, ChatGPT or Gemini tabs that were already open.

Each release gives the zip's SHA-256 fingerprint. To update: replace the contents of the same folder, click the extension's reload button in `chrome://extensions`, then reload the open tabs. Your vault and dictionary are kept. Loading it from another folder gives a new extension, with an empty vault.

From source:

```bash
cd extension
npm install
npm run build
```

Then load `extension/dist` the same way.

## Use

1. Click the icon: the panel opens. Choose a passphrase (at least 12 characters). It is not stored anywhere: if you forget it, the codes already created can no longer be read back.
2. In « Dictionnaire et réglages » (dictionary and settings), list the people, companies and projects to always replace, with their nicknames (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). You can also import a JSON file `[{ "category": "PER", "term": "…" }]`.
3. Write on the site as usual, with the panel open. When you send, the panel shows what will be replaced: « Envoyer la version protégée » (send the protected version) or « Annuler » (cancel).
4. The answer in clear text appears in the panel, under « Dernière réponse » (last answer).

### Variants: typos, initials, a name alone

The extension remembers the people, companies and projects it has already seen (dictionary and earlier messages, in the encrypted vault). A variant gets the same code as the full name: "JM" or "Jean-Michel" for Jean-Michel Bernard, "Marchetti" for Hélène Marchetti, "nova industires" for Nova Industrie. The AI therefore sees one person, and the answer comes back with the full name. The panel shows each link and its reason; « séparer » (separate) gives the variant its own code. If several known names fit, nothing is linked.

### Name detection without a dictionary

In « Dictionnaire et réglages », section « Détection des noms » (name detection): download from Hugging Face (580 MB) or import the `model_fp16.onnx` file from `onnx-community/gliner_multi-v2.1`. Size and fingerprint are checked, then detection turns on. The model finds people, companies and projects missing from the dictionary, in the browser, without sending anything. First send: about 2 seconds of loading; after that, under 100 ms. It does not find everything: the dictionary is still useful for nicknames and lone names. If the model cannot run, nothing is sent.

Good to know:

- Panel closed, vault locked or input box not found: nothing is sent.
- Whatever you type in the site's input box, the site sees before sending. For sensitive text, write it in « Rédiger ici » (write here), in the panel.
- Files are not protected.
- Without name detection, a name missing from the dictionary and with no recognisable form ("M. Durand", "Sophie Garnier", "Durand SAS") goes out as is.
- After each update of the extension, reload the tabs that were already open.

Decisions and limitations (in French): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Development

```bash
npm test          # engine, IndexedDB vault, passphrase, dictionary
npm run e2e       # extension loaded in Chromium on a local page that mimics a chat site
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # also: the real model, empty dictionary
npm run typecheck
```

`npm run build:dev` adds `localhost` to the covered sites, for the test page (`test/e2e/bench.html`). Each site's selectors are in `src/content/sites.ts`.
