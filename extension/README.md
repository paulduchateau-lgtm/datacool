# Extension Chrome Datacool

**Français** · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Avant qu'un message parte vers Claude, ChatGPT ou Gemini, l'extension remplace les noms de votre dictionnaire, les e-mails, téléphones et identifiants par des codes (`[[PER_5A1B2C]]`). Le panneau latéral montre ce qui sera remplacé, puis la réponse avec les vrais noms. Tout reste dans le navigateur. Décision et limites : `../docs/adr/0021-extension-navigateur.md`.

## Installer

Comptez cinq minutes, plus le téléchargement du modèle de détection (580 Mo).

### 1. L'ajouter à Chrome

1. Ouvrez la [fiche datacool sur le Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) et cliquez sur « Ajouter à Chrome », puis sur « Ajouter l'extension ».
2. Si la protection renforcée de la navigation sécurisée est activée dans Chrome, une fenêtre « Soyez prudent » s'affiche. Chrome la montre pour toute extension d'un compte développeur récent ; elle ne signale pas un problème dans datacool. Cliquez sur « Poursuivre l'installation ».
3. Pour garder son icône en vue, cliquez sur la pièce de puzzle à droite de la barre d'adresse, puis sur l'épingle à côté de datacool.
4. Rechargez les onglets Claude, ChatGPT ou Gemini déjà ouverts.

### 2. Le préparer

1. Cliquez sur l'icône datacool : le panneau s'ouvre à droite de la page.
2. Choisissez une phrase secrète de 12 caractères au moins, puis cliquez sur « Créer le coffre ». Elle n'est enregistrée nulle part : si vous l'oubliez, les codes déjà créés ne pourront plus être retraduits.
3. Les réglages s'ouvrent sur « Détection des noms ». Cliquez sur « Télécharger depuis Hugging Face (580 Mo) » et acceptez l'accès à huggingface.co que Chrome demande pour ce téléchargement. **Sans ce modèle, seuls les noms de votre dictionnaire, les e-mails, les téléphones et les identifiants sont remplacés** : un prénom comme « Paul » part en clair. Tant que le modèle manque, le panneau le signale en haut.
4. Facultatif : dans le même onglet, listez les personnes, entreprises et projets à toujours remplacer, avec leurs surnoms (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Import possible d'un fichier JSON `[{ "category": "PER", "term": "…" }]`.

### Mettre à jour

Chrome met à jour seul les extensions du Chrome Web Store. Le coffre et le dictionnaire sont conservés.

### Version GitHub (mode développeur)

Pour essayer une version pas encore publiée sur le Chrome Web Store. Elle porte un autre identifiant que celle du store, donc elle a son propre coffre, vide au départ : exportez le dictionnaire de l'une pour l'importer dans l'autre. Ne gardez jamais les deux actives en même temps, chacune intercepterait l'envoi.

#### 1. Récupérer le dossier de l'extension

1. Ouvrez la [dernière version](https://github.com/paulduchateau-lgtm/datacool/releases/latest). Sous « Assets », cliquez sur `datacool-extension-<version>.zip`.
2. Décompressez le zip (double-clic sur Mac, clic droit puis « Extraire tout » sur Windows). Vous obtenez un dossier qui contient `manifest.json`.
3. Rangez ce dossier là où il restera, par exemple dans `Documents`. Chrome lit l'extension depuis ce dossier à chaque démarrage : s'il est déplacé ou supprimé, l'extension disparaît.

#### 2. L'ajouter à Chrome

1. Tapez `chrome://extensions` dans la barre d'adresse.
2. En haut à droite, activez « Mode développeur ».
3. Cliquez sur « Charger l'extension non empaquetée » et choisissez le dossier de l'étape 1.
4. datacool apparaît dans la liste. Pour garder son icône en vue, cliquez sur la pièce de puzzle à droite de la barre d'adresse, puis sur l'épingle à côté de datacool.
5. Rechargez les onglets Claude, ChatGPT ou Gemini déjà ouverts.

#### Mettre à jour la version GitHub

Téléchargez le nouveau zip et remplacez le contenu du **même dossier**. Dans `chrome://extensions`, cliquez sur le bouton de rechargement de datacool, puis rechargez les onglets ouverts. Le coffre et le dictionnaire sont conservés. Charger l'extension depuis un autre dossier en crée une nouvelle, avec un coffre vide. L'empreinte SHA-256 du zip est donnée avec chaque version.

### Depuis les sources

```bash
cd extension
npm install
npm run build
```

Puis chargez `extension/dist` de la même façon.

## Utiliser

1. Écrivez sur Claude, ChatGPT ou Gemini comme d'habitude, panneau ouvert.
2. À l'envoi, le panneau montre ce qui sera remplacé : « Envoyer la version protégée » ou « Annuler ».
3. La réponse s'affiche en clair dans le panneau, sous « Dernière réponse, en clair ».

Au premier message d'une conversation qui contient des codes, datacool ajoute une phrase qui explique à l'IA qu'il s'agit de pseudonymes à reprendre tels quels. Sans elle, l'IA commence souvent par s'en étonner. Elle se désactive dans « Dictionnaire et réglages ».

L'interface suit la langue du navigateur (français, anglais, espagnol, allemand, italien, portugais) ; « Dictionnaire et réglages » permet d'en choisir une autre.

### Sur n'importe quel site

Claude, ChatGPT et Gemini sont protégés d'office : l'envoi est intercepté. Pour un autre site (un CRM, une messagerie, Mission OS…), cliquez sur l'icône datacool dans la barre d'outils de Chrome, sur ce site : le panneau s'ouvre avec le bouton « Activer sur ce site ». Cliquez dessus. Chrome demande l'accès à ce site seulement ; « Désactiver sur ce site » le rend.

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
