# Onglet « Pratiques de confidentialité » du tableau de bord

Textes à coller dans le tableau de bord développeur du Chrome Web Store, onglet « Privacy practices ». Ils décrivent la version 0.2.3 (`build.mjs`, `src/`). Les relecteurs de Google lisent l'anglais : les blocs à coller sont en anglais, les explications en français.

Si une future version change le manifeste (permission ajoutée ou retirée), le tableau de bord demande une justification pour chaque nouvelle permission. Reprendre alors ce fichier.

## Finalité unique (Single purpose)

```text
datacool pseudonymises the text a user sends to an AI chat (Claude, ChatGPT, Gemini, or another site the user turns it on for): before the message leaves, names, e-mail addresses, phone numbers and identifiers are replaced by codes such as [[PER_5A1B2C]], after review in the side panel; the answer is then shown with the real values in the panel. The table linking codes to values stays encrypted in the browser.
```

## Justification des permissions

Le manifeste demande `storage`, `sidePanel`, `offscreen`, `unlimitedStorage`, `scripting`, `activeTab`, l'accès à trois sites, et quatre accès facultatifs. La commande clavier (`commands`) ne demande pas de permission.

### storage

```text
Stores the encrypted vault metadata (random salt and passphrase verifier), the user's settings and the list of sites the user turned datacool on for (chrome.storage.local). While the vault is unlocked, the derived key is kept in chrome.storage.session, which is memory only, cleared when the browser closes and not readable by content scripts. Nothing is synced.
```

### unlimitedStorage

```text
The optional name detection model (GLiNER, ONNX, 580 MB) is stored in the extension's private file system (OPFS) when the user installs it, next to the encrypted IndexedDB vault of code-to-value mappings. This is far above the default quota, so the extension needs unlimited storage.
```

### sidePanel

```text
The review step happens in the side panel, next to the conversation: before a message is sent, the panel lists what will be replaced and shows the text the site will receive, with "Send the protected version" and "Cancel". The panel also shows the AI's answer with the real names, so real values are never written into the site's page by default.
```

### offscreen

```text
The optional name detection model runs in a Web Worker hosted by an offscreen document (reason WORKERS). The service worker cannot use WebGPU or keep the model (1.5 to 3 GB of memory) loaded between wake-ups. The offscreen document has no UI and only answers messages from the extension's own service worker.
```

### scripting

```text
Used only for sites the user turns datacool on for from the side panel ("Turn on for this site"): after Chrome grants access to that one site, the extension registers its content script for it (chrome.scripting.registerContentScripts) and injects it into the open tab, so a "Protect" button appears on input fields. "Turn off for this site" unregisters the script and gives the access back.
```

### activeTab

```text
When the user clicks the datacool toolbar icon, activeTab lets the side panel read the current tab's address, to show whether datacool is on for this site and to offer "Turn on for this site". Without that click, the extension does not see the address of sites it has no access to.
```

### Accès aux sites (host permissions)

Accès permanent : `https://claude.ai/*`, `https://chatgpt.com/*`, `https://gemini.google.com/*`.

```text
claude.ai, chatgpt.com, gemini.google.com: the content script runs on these three AI chat sites to catch the send (Enter key, send button, form submit) before the site's own handlers, replace the input box text with its protected version after review, and read the latest answer so the side panel can show it with the real names. The extension does nothing else on these sites and sends nothing to any other server.
```

Accès facultatifs, demandés au clic puis rendus : `https://huggingface.co/*`, `https://*.hf.co/*`, `https://*/*`, `http://*/*`.

```text
Optional host permissions, never granted at install time:
- https://huggingface.co/* and https://*.hf.co/*: requested only when the user clicks "Download from Hugging Face (580 MB)" in the settings, to download the pinned name detection model (onnx-community/gliner_multi-v2.1, fixed revision, SHA-256 checked before use). The permission is removed as soon as the download ends. The user can import the file from disk instead.
- https://*/* and http://*/*: requested for one site at a time (that site's origin only), when the user clicks "Turn on for this site" in the side panel, so the "Protect" button can work on that site's input fields. Removed when the user clicks "Turn off for this site". The extension never asks for all sites at once.
```

## Code distant (Remote code)

Réponse à cocher : **« No, I am not using remote code »**.

Pourquoi c'est exact :

- Tout le JavaScript et tout le WebAssembly sont dans le paquet : `background.js`, `content.js`, `panel.js`, `options.js`, `offscreen.js`, `ner-worker.js`, et ONNX Runtime Web 1.31.1 dans `ort/` (fichiers `.wasm` et `.mjs` copiés depuis `node_modules` à la construction).
- La politique de sécurité des pages de l'extension est `script-src 'self' 'wasm-unsafe-eval'; object-src 'self'` : aucun script distant ne peut se charger. `'wasm-unsafe-eval'` sert uniquement à compiler le WebAssembly d'ONNX Runtime, joint au paquet.
- Les fichiers du tokenizer (16 Mo) sont téléchargés à la construction, vérifiés par SHA-256 (`build.mjs`) et joints au paquet dans `models/gliner/`.
- Le seul fichier récupéré après l'installation est le poids du modèle, `onnx/model_fp16.onnx` de `onnx-community/gliner_multi-v2.1` (licence Apache-2.0), à la révision `6ddaeb9413b0e71ad8457da1aab378a165b24058`, 579 717 643 octets, SHA-256 `9cec3c771bfa7e886e029cd013326b13ad7d18f58fac33824f43c106fbdfe920`. Ce sont des données (un graphe de calcul et des poids) exécutées par le moteur joint au paquet, pas du code JavaScript ni du WebAssembly. Le téléchargement n'a lieu qu'au clic de l'utilisateur ; taille et empreinte sont vérifiées avant tout chargement, et un fichier non conforme est supprimé (`src/ner/model.ts`). `transformers.js` a l'interdiction de charger quoi que ce soit à distance (`env.allowRemoteModels = false`, `src/ner/worker.ts`).

Si un relecteur pose la question, ou dans le champ « Test instructions » (onglet distinct du tableau de bord), coller :

```text
Note for reviewers. All JavaScript and WebAssembly ship in the package (ONNX Runtime Web 1.31.1 is in ort/). The only file fetched after install is the optional name detection model weights (onnx-community/gliner_multi-v2.1, onnx/model_fp16.onnx, Apache-2.0), downloaded from Hugging Face only when the user clicks "Download" in the settings, from a pinned revision (6ddaeb9413b0e71ad8457da1aab378a165b24058), and checked against a pinned size and SHA-256 (9cec3c771bfa7e886e029cd013326b13ad7d18f58fac33824f43c106fbdfe920) before it is loaded. It is model data run by the bundled ONNX Runtime, not code. The user can also import the file from disk. Source code: https://github.com/paulduchateau-lgtm/datacool (extension/).

How to test: open the side panel with the toolbar icon, choose a passphrase (12 characters or more) and create the vault. In the settings, add "PER: Claire Martin" to the dictionary. On claude.ai, chatgpt.com or gemini.google.com, type "Draft a note for Claire Martin" and press Enter: the panel shows the review, and "Send the protected version" sends "Draft a note for [[PER_xxxxxx]]".
```

## Utilisation des données (Data usage)

### Quelles cases cocher

La FAQ du Chrome Web Store sur les données utilisateur demande de déclarer les données que l'extension manipule, même quand elles restent sur l'appareil et ne sont envoyées à aucun serveur. L'extension lit et transforme le texte des messages, qui contient par nature des noms et des coordonnées, et elle garde les valeurs remplacées dans son coffre chiffré. Recommandation : cocher les trois catégories suivantes.

| Catégorie du tableau de bord | À cocher | Pourquoi |
|---|---|---|
| Personally identifiable information | Oui | Noms, adresses e-mail, numéros de téléphone repérés dans les messages et gardés chiffrés dans le coffre local. |
| Personal communications | Oui | Le texte des messages envoyés aux sites d'IA, lu au moment de l'envoi pour être pseudonymisé ; les réponses lues pour être affichées en clair dans le panneau. |
| Website content | Oui | Le texte des champs de saisie et des réponses lus sur les sites où l'extension est active. |
| Authentication information | Oui (décidé le 30 nov. 2026) | La phrase secrète du coffre est saisie dans le panneau, sert à dériver la clé et n'est jamais enregistrée. Ce n'est pas un identifiant de connexion à un site, mais cocher est le choix le plus prudent face à un relecteur. |
| Health, Financial and payment, Location, Web history, User activity | Non | Rien de tel n'est lu ni gardé. Un montant présent dans un message n'est pas une donnée de paiement ; l'adresse de l'onglet est lue sans être gardée. |

Conséquence visible : la fiche affichera que l'extension « gère » ces catégories. La politique de confidentialité (https://datacool.ijen.fr/privacy.html) explique qu'elles restent dans le navigateur.

### Les trois certifications

Les trois sont exactes pour la version 0.2.3 et se cochent toutes :

- I do not sell or transfer user data to third parties, outside of the approved use cases.
- I do not use or transfer user data for purposes that are unrelated to my item's single purpose.
- I do not use or transfer user data to determine creditworthiness or for lending purposes.

La seule donnée qui quitte le navigateur est le texte protégé, vers le site que l'utilisateur a choisi, à sa demande : c'est la finalité de l'extension.

## Politique de confidentialité (Privacy policy URL)

```text
https://datacool.ijen.fr/privacy.html
```

La page existe localement dans `~/projects/divers/datacool-brand/site/privacy.html` mais n'est pas encore en ligne : voir `CHECKLIST.md`.
