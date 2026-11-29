# Extension Chrome Datacool

**Français** · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Avant qu'un message parte vers Claude, ChatGPT ou Gemini, l'extension remplace les noms de votre dictionnaire, les e-mails, téléphones et identifiants par des codes (`[[PER_5A1B2C]]`). Le panneau latéral montre ce qui sera remplacé, puis la réponse avec les vrais noms. Tout reste dans le navigateur. Décision et limites : `../docs/adr/0021-extension-navigateur.md`.

## Installer

1. Télécharger `datacool-extension-0.1.0.zip` depuis la [page des versions](https://github.com/paulduchateau-lgtm/datacool/releases/latest) et le décompresser dans un dossier que vous garderez (Chrome lit l'extension depuis ce dossier).
2. Dans Chrome, ouvrir `chrome://extensions` et activer le mode développeur (en haut à droite).
3. « Charger l'extension non empaquetée », choisir le dossier décompressé (celui qui contient `manifest.json`).
4. Épingler l'icône datacool, puis recharger les onglets Claude, ChatGPT ou Gemini déjà ouverts.

L'empreinte SHA-256 du zip est donnée avec chaque version. Pour une nouvelle version : remplacer le contenu du dossier, cliquer sur le bouton de rechargement de l'extension dans `chrome://extensions`, puis recharger les onglets ouverts. Le coffre et le dictionnaire sont conservés.

Depuis les sources :

```bash
cd extension
npm install
npm run build
```

Puis charger `extension/dist` de la même façon.

## Utiliser

1. Cliquer sur l'icône : le panneau s'ouvre. Choisir une phrase secrète (12 caractères au moins). Elle n'est enregistrée nulle part : l'oublier rend les codes déjà créés illisibles.
2. Dans « Dictionnaire et réglages », lister les personnes, entreprises et projets à toujours remplacer, avec leurs surnoms (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Import possible d'un fichier JSON `[{ "category": "PER", "term": "…" }]`.
3. Écrire sur le site comme d'habitude, panneau ouvert. À l'envoi, le panneau affiche ce qui sera remplacé : « Envoyer la version protégée » ou « Annuler ».
4. La réponse en clair s'affiche dans le panneau, sous « Dernière réponse ».

L'interface suit la langue du navigateur (français, anglais, espagnol, allemand, italien, portugais) ; « Dictionnaire et réglages » permet d'en choisir une autre.

### Sur n'importe quel site

Claude, ChatGPT et Gemini sont protégés d'office : l'envoi est intercepté. Pour un autre site (un CRM, une messagerie, Mission OS…), ouvrez le panneau sur ce site et cliquez sur « Activer sur ce site ». Chrome demande l'accès à ce site seulement ; « Désactiver sur ce site » le rend.

Sur un site activé, un bouton « Protéger » apparaît dans le coin du champ où vous écrivez (zone de texte, champ texte, éditeur riche ; jamais un champ de mot de passe). Il remplace le texte du champ par sa version protégée, après relecture dans le panneau. Vous envoyez ensuite avec le bouton du site : sur un site inconnu, datacool ne devine pas ce qui déclenche un envoi, donc il n'envoie rien lui-même. Raccourci : ⌘⇧E (Ctrl+Maj+E), modifiable dans `chrome://extensions/shortcuts`.

Pour lire une réponse en clair, sélectionnez-la dans la page puis cliquez sur « Lire la sélection » dans le panneau.

Le site enregistre ce qu'il reçoit : les codes. Sur une application qui range vos données (Mission OS, un CRM), ses propres fonctions (recherche, fiches, liens entre personnes) travaillent alors sur des codes, et seule l'extension sait les retraduire.

### Variantes : fautes de frappe, initiales, nom seul

L'extension se souvient des personnes, entreprises et projets déjà vus (dictionnaire et messages précédents, dans le coffre chiffré). Une variante reçoit le même code que le nom complet : « JM » ou « Jean-Michel » pour Jean-Michel Bernard, « Marchetti » pour Hélène Marchetti, « nova industires » pour Nova Industrie. Le modèle voit donc une seule personne, et la réponse revient avec le nom complet. Le panneau affiche chaque rattachement et sa raison ; « séparer » donne à la variante son propre code. Si plusieurs noms connus conviennent, rien n'est rattaché.

### Détection des noms sans dictionnaire

Dans « Dictionnaire et réglages », section « Détection des noms » : « Télécharger depuis Hugging Face (580 Mo) » ou importer le fichier `model_fp16.onnx` de `onnx-community/gliner_multi-v2.1`. Taille et empreinte sont vérifiées, puis la détection s'active. Le modèle repère personnes, entreprises et projets absents du dictionnaire, dans le navigateur, sans rien envoyer. Premier envoi : environ 2 secondes de chargement ; ensuite moins de 100 ms. Il ne trouve pas tout : le dictionnaire reste utile pour les surnoms et les noms isolés. Si le modèle ne peut pas tourner, rien ne part.

À savoir :

- Panneau fermé, coffre verrouillé ou zone de saisie introuvable : rien ne part.
- Sur un site activé, rien n'est intercepté : si vous envoyez sans cliquer sur « Protéger », le texte part tel quel.
- Ce que vous tapez dans la zone du site, le site le voit avant l'envoi. Pour un texte sensible, écrivez dans « Rédiger ici », dans le panneau.
- Les fichiers ne sont pas protégés.
- Sans la détection des noms, un nom absent du dictionnaire et sans forme reconnaissable (« M. Durand », « Sophie Garnier », « Durand SAS ») part tel quel.

## Développement

```bash
npm test          # moteur, coffre IndexedDB, phrase secrète, dictionnaire
npm run e2e       # extension chargée dans Chromium sur un banc local qui imite un site de chat
DATACOOL_GLINER_FP16=/chemin/model_fp16.onnx npm run e2e   # en plus : le vrai modèle, dictionnaire vide
npm run typecheck
```

`npm run build:dev` ajoute `localhost` aux sites couverts, pour le banc de test (`test/e2e/bench.html`). Les sélecteurs de chaque site sont dans `src/content/sites.ts`.
