# Publier l'extension sur le Chrome Web Store : ce qui reste à faire

Préparé le 29 novembre 2026 pour la version 0.2.3 (celle de `build.mjs` et de la dernière release GitHub, `extension-v0.2.3`). Rien n'a été envoyé, aucun compte n'a été créé.

## État au 30 novembre 2026

Compte développeur créé et payé, déclaré non-commerçant, licence Relieve achetée, case « Authentication information » à cocher, page de confidentialité en ligne. Zip construit : `~/Downloads/datacool-extension-0.2.3-store.zip` (19,8 Mo). Version 0.2.3 soumise à l'examen le 30 novembre 2026. Il reste l'étape 10 après la publication, puis l'ajout du champ `key` aux builds GitHub (voir plus bas).

## À trancher avant de publier (réglé, gardé pour mémoire)

1. **Licence de la police Relieve.** Le mot « datacool » de `static/brand/logo.svg` est dessiné à partir de Relieve, sous licence de démonstration, et les icônes en dépendent aussi. La tuile promo (`promo/small-tile-440x280.png`) reprend ce logo, et il apparaît dans chaque capture d'écran (en-tête du panneau). Une licence de démonstration n'autorise pas une diffusion publique : acheter la licence avant de publier, ou redessiner le mot et les icônes, puis regénérer captures et tuile (`store/tools/`). Le site datacool.ijen.fr affiche déjà ce logo (`assets/datacool-horizontal.svg`) : même question.
2. **Coffre vide après l'installation depuis le store.** Voir la section « Passer de la version GitHub à celle du store » plus bas.
3. **Case « Authentication information »** dans la déclaration des données : à cocher ou non, voir `privacy-practices.md`.
4. **Commerçant ou non (trader / non-trader).** Déclaration imposée par le règlement européen sur les services numériques. Google ne tranche pas à votre place. Si vous déclarez ijen comme commerçant, le nom légal, l'adresse, le téléphone et l'e-mail saisis sont affichés publiquement en bas de la fiche ; la vérification passe par un profil de paiement.

## Étapes, dans l'ordre

1. **Mettre la politique de confidentialité en ligne.** Fichiers locaux dans `~/projects/divers/datacool-brand/site` : `privacy.html` (nouveau), `assets/privacy-i18n.js` (nouveau), et un lien « Confidentialité de l'extension » ajouté au pied de page de `index.html` et à `assets/i18n.js`. Rien n'est commité. Relire, puis commiter et pousser sur `main` : Vercel publie https://datacool.ijen.fr/privacy.html. Vérifier l'adresse dans un navigateur avant de la saisir dans le tableau de bord.
2. **Créer le compte développeur** sur https://chrome.google.com/webstore/devconsole avec le compte Google qui publiera. Accepter le contrat développeur, payer les frais d'inscription uniques (5 USD à ce jour ; le montant exact s'affiche à l'inscription). La validation en deux étapes du compte Google est demandée pour publier. Choisir l'adresse e-mail de contact affichée aux utilisateurs.
3. **Faire la déclaration commerçant / non-commerçant** (paramètres du compte).
4. **Construire le zip** depuis les sources, build normal (pas `--dev`, qui ajoute localhost et le nom « datacool (dev) ») :

   ```bash
   cd ~/projects/datacool/extension && npm run build && rm -f ~/Downloads/datacool-extension-0.2.3-store.zip && cd dist && zip -r -X ~/Downloads/datacool-extension-0.2.3-store.zip . -x '.DS_Store'
   ```

   Le zip, rangé dans `Téléchargements` pour ne pas traîner dans le dépôt, contient `manifest.json` à sa racine. Taille attendue : environ 76 Mo décompressé, dont 59 Mo pour ONNX Runtime (`ort/`).
5. **Envoyer le zip** : « New item » dans le tableau de bord.
6. **Onglet « Store listing »** : textes de `listing/` (une langue par fichier, la description courte vient du manifeste). Langue par défaut : français. Catégorie : Productivité. Captures : `screenshots/fr/` pour le français, `screenshots/en/` pour l'anglais ; les autres langues reprennent celles de la langue par défaut. Tuile promo : `promo/small-tile-440x280.png`. L'icône 128 px est déjà dans le zip.
7. **Onglet « Privacy practices »** : tout est dans `privacy-practices.md`.
8. **Onglet « Distribution »** : gratuit ; public, ou « non répertorié » (accessible seulement par le lien) pour une première période ; tous les pays.
9. **Soumettre pour examen.** Les extensions qui demandent des accès facultatifs larges (`https://*/*`) et téléchargent un modèle passent souvent un examen plus long. Le champ « Test instructions » reçoit la note préparée dans `privacy-practices.md`.
10. **Après la publication** : remplacer sur le site et dans les README de l'extension la mention « pas encore sur le Chrome Web Store » par le lien de la fiche, et ajouter ce lien à la release GitHub.

## Passer de la version GitHub à celle du store

Chrome range le coffre, le dictionnaire et les réglages sous l'identifiant de l'extension. Une extension chargée « non empaquetée » reçoit un identifiant calculé à partir du dossier ; celle du store reçoit l'identifiant de la fiche. Les deux sont différents : installée depuis le store, l'extension démarre avec un coffre vide. Il n'existe pas aujourd'hui d'export du coffre (correspondances code ↔ valeur) ; seul le dictionnaire s'exporte, en JSON lisible en clair (« Dictionnaire et réglages », bouton d'export).

Pour les personnes qui utilisent déjà la version GitHub :

1. Exporter le dictionnaire depuis la version GitHub, l'importer dans la version du store.
2. Les codes déjà envoyés dans d'anciennes conversations ne seront pas retraduits par la version du store. Garder le dossier de la version GitHub et la désactiver dans `chrome://extensions` ; la réactiver le temps de relire une ancienne conversation. Ne jamais laisser les deux actives ensemble : chacune intercepterait l'envoi sur Claude, ChatGPT et Gemini.
3. L'écrire dans les notes de version et dans les README.

Pour éviter la même rupture plus tard :

- Après le premier envoi, le tableau de bord donne la clé publique de l'élément (onglet « Package », « View public key »). Ajoutée au champ `key` du manifeste des builds non empaquetés (GitHub, développement), elle leur donne le même identifiant que la version du store, donc le même stockage. Ne pas mettre ce champ dans le zip envoyé au store. Attention : ajouter `key` change aussi l'identifiant des installations GitHub existantes, qui repartiraient elles aussi d'un coffre vide. À faire dans la même version que le passage au store.
- La vraie solution est un export / import du coffre chiffré (sel, vérificateur, correspondances scellées, dictionnaire). Ce développement n'est pas fait.

## Ce que contient ce dossier

| Fichier | Contenu |
|---|---|
| `listing/{fr,en,es,de,it,pt}.md` | Nom, description courte, description longue par langue |
| `privacy-practices.md` | Finalité unique, justification de chaque permission, code distant, données, certifications, note pour les relecteurs |
| `screenshots/{fr,en}/` | Quatre captures 1280×800 par langue |
| `promo/small-tile-440x280.png` | Petite tuile promotionnelle, sans texte à traduire |
| `tools/` | Scripts et pages qui produisent captures et tuile |

Les captures viennent de l'extension 0.2.3 réelle, chargée dans Chromium par Playwright, modèle GLiNER installé, sur deux pages locales neutres (`tools/chat.html`, une page de conversation ; `tools/crm.html`, un petit outil de suivi clients) avec des données fictives (Claire Martin, Julien Moreau, Nova Industrie, projet Horizon). Dans la copie de l'extension utilisée pour les captures, deux chaînes changent : le libellé que le panneau affiche pour la page de conversation (« Assistant » au lieu de « Banc de test »), et cette page compte parmi les sites gérés d'office, comme Claude, ChatGPT et Gemini. Le code de l'extension n'est pas modifié. Pour les refaire :

```bash
cd ~/projects/datacool/extension && npm run build && DATACOOL_GLINER_FP16=/chemin/vers/model_fp16.onnx node store/tools/make-screenshots.mjs && node store/tools/make-promo.mjs
```

Icône de la fiche (« Store icon », 128×128) : `promo/store-icon-128.png`, le dessin de l'icône en 96×96 avec 16 px de marge transparente, comme le demandent les consignes du store. La refaire : `node store/tools/make-store-icon.mjs`.
