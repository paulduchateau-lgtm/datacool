# Datacool Chrome extension

[Français](README.md) · **English** · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Before a message leaves for Claude, ChatGPT or Gemini, the extension replaces the names in your dictionary, e-mails, phone numbers and identifiers with codes (`[[PER_5A1B2C]]`). The side panel shows what will be replaced, then the answer with the real names. Everything stays in the browser.

## Install

1. Download the zip from the [releases page](https://github.com/paulduchateau-lgtm/datacool/releases/latest) and unzip it into a folder you will keep (Chrome reads the extension from that folder).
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
2. In "Dictionary and settings", list the people, companies and projects to always replace, with their nicknames (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). You can also import a JSON file `[{ "category": "PER", "term": "…" }]`.
3. Write on the site as usual, with the panel open. When you send, the panel shows what will be replaced: "Send the protected version" or "Cancel".
4. The answer in clear text appears in the panel, under "Last answer, in clear".

The interface follows the browser's language (French, English, Spanish, German, Italian, Portuguese); "Dictionary and settings" lets you pick another one.

### On any site

Claude, ChatGPT and Gemini are protected out of the box: the send is intercepted. For another site (a CRM, a webmail, Mission OS…), open the panel on that site and click "Turn on for this site". Chrome asks for access to that site only; "Turn off for this site" gives it back.

On a site you turned on, a "Protect" button appears in the corner of the field you are typing in (text area, text field, rich editor; never a password field). It replaces the field's text with its protected version, after review in the panel. You then send with the site's own button: on an unknown site, datacool does not guess what triggers a send, so it never sends anything itself. Shortcut: ⌘⇧E (Ctrl+Shift+E), which you can change in `chrome://extensions/shortcuts`.

To read an answer in clear, select it in the page, then click "Read the selection" in the panel.

The site stores what it receives: the codes. On an application that keeps your data (Mission OS, a CRM), its own features (search, records, links between people) then work on codes, and only the extension can read them back.

### Variants: typos, initials, a name alone

The extension remembers the people, companies and projects it has already seen (dictionary and earlier messages, in the encrypted vault). A variant gets the same code as the full name: "JM" or "Jean-Michel" for Jean-Michel Bernard, "Marchetti" for Hélène Marchetti, "nova industires" for Nova Industrie. The AI therefore sees one person, and the answer comes back with the full name. The panel shows each link and its reason; "separate" gives the variant its own code. If several known names fit, nothing is linked.

### Name detection without a dictionary

In "Dictionary and settings", section "Name detection": download from Hugging Face (580 MB) or import the `model_fp16.onnx` file from `onnx-community/gliner_multi-v2.1`. Size and fingerprint are checked, then detection turns on. The model finds people, companies and projects missing from the dictionary, in the browser, without sending anything. First send: about 2 seconds of loading; after that, under 100 ms. It does not find everything: the dictionary is still useful for nicknames and lone names. If the model cannot run, nothing is sent.

Good to know:

- Panel closed, vault locked or input box not found: nothing is sent.
- On a site you turned on, nothing is intercepted: if you send without clicking "Protect", the text goes as is.
- Whatever you type in the site's input box, the site sees before sending. For sensitive text, write it in "Write here", in the panel.
- Files are not protected.
- Without name detection, a name missing from the dictionary and with no recognisable form ("Mr Durand", "Sophie Garnier", "Durand SAS") goes out as is.
- After each update of the extension, reload the tabs that were already open.

Decisions and limitations (in French): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Development

```bash
npm test          # engine, IndexedDB vault, passphrase, dictionary, languages
npm run e2e       # extension loaded in Chromium: a page that mimics a chat site, and an ordinary page (any-site mode)
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # also: the real model, empty dictionary
npm run typecheck
```

`npm run build:dev` adds `localhost` and `127.0.0.1` to the covered sites, for the test pages (`test/e2e/bench.html` on 127.0.0.1, `test/e2e/generic.html` on localhost). Each known site's selectors are in `src/content/sites.ts`; interface texts are in `src/i18n.ts`.
