# ADR 0021 — Extension Chrome sur Datacool Lite

Statut : accepté (29 nov. 2026). S'appuie sur l'ADR 0020 (Lite). Avance une partie de la phase 6 (« extension navigateur ») à la demande de Paul, pour le texte seulement.

## Contexte

Datacool Lite protège ce que Mission OS envoie aux modèles. Ce que l'utilisateur écrit directement dans Claude, ChatGPT ou Gemini part en clair. Les maquettes B1 et B2 (fichier Paper, page 07) placent la relecture avant envoi dans un panneau latéral, à côté de la conversation.

## Décision

1. **Une extension Manifest V3** dans `extension/`, qui consomme `@datacool/lite` comme dépendance. Aucun serveur. Le seul accès réseau possible est le téléchargement du modèle de détection des noms (point 9) : la politique de sécurité du contenu limite `connect-src` à l'extension et à Hugging Face, et l'accès à Hugging Face n'est demandé qu'au clic, puis rendu.
2. **Le moteur et le coffre vivent dans le service worker**, dans l'origine de l'extension. Le stockage IndexedDB d'un script de page appartient au site, qui pourrait le lire : il n'est jamais utilisé. Les correspondances suivent le format de Lite (index aveugle, jeton, valeur scellée) ; le dictionnaire est scellé avec la même clé.
3. **Clé maîtresse dérivée d'une phrase secrète** (PBKDF2-SHA256, 600 000 itérations, sel aléatoire). Sur disque : le sel et un vérificateur, jamais la clé. Une fois déverrouillée, la clé reste dans `chrome.storage.session` (mémoire, effacée à la fermeture du navigateur, inaccessible aux scripts de page). Phrase oubliée : les jetons déjà créés ne se retraduisent plus.
4. **Interception de l'envoi** (Entrée, clic sur le bouton, envoi du formulaire), en phase de capture, avant les gestionnaires du site. Le texte protégé est inséré par un collage synthétique, traité par l'éditeur du site lui-même, puis relu : s'il diffère, rien ne part. Une zone de saisie introuvable, un coffre verrouillé ou une donnée restée visible bloquent l'envoi. Jamais d'envoi en clair par repli.
5. **Relecture dans le panneau latéral** (réglage par défaut) : détections, aperçu de ce que le site recevra, « Envoyer la version protégée » ou « Annuler ». Panneau fermé, l'envoi est bloqué. Sans relecture (réglage), la version protégée part directement.
6. **Le script de page ne reçoit pas de valeur réelle.** Les réponses en clair s'affichent dans le panneau. Le réglage « Afficher les vrais noms dans la page » (désactivé par défaut) les écrit dans la page du site, qui peut alors les lire.
7. **Générateur 5** pour les jetons de l'extension (Mission OS serveur : 3). L'extension a son propre coffre : ses jetons ne sont pas ceux de Mission OS.
8. **Montants conservés** par défaut, comme dans Mission OS ; tranche en option.

9. **Détection des noms inconnus (complément du 29 nov. 2026)**, à la demande de Paul : le dictionnaire seul laissait passer tout nom absent de la liste.
   - Modèle `gliner_multi-v2.1` en ONNX FP16 (`onnx-community`, révision `6ddaeb94…`, SHA-256 `9cec3c77…`, 580 Mo), étiquettes et seuil de Studio (`person`, `organization`, `project`, 0,5). INT8 exclu : il ne détecte rien.
   - Installation explicite depuis les réglages : téléchargement depuis Hugging Face ou import du fichier. Taille et empreinte vérifiées avant usage ; un fichier non conforme est supprimé. Stockage dans le système de fichiers privé de l'extension. Les fichiers du tokenizer (16 Mo) sont joints à l'extension à la construction, eux aussi vérifiés.
   - Exécution dans un worker d'un document hors écran (le service worker ne garde pas 2 Go de modèle entre deux réveils), WebGPU si l'appareil l'a, WASM sinon. ONNX Runtime 1.31 remplace la version 1.19.2 imposée par GLiNER.js, qui bloque au démarrage ; le découpage en mots de GLiNER.js est remplacé par un découpage Unicode (le sien coupait « Hélène »).
   - Détection activée, la politique passe en `ner: "required"` : un modèle absent ou en échec bloque l'envoi (`ner_unavailable`), jamais de repli silencieux sur le dictionnaire.
   - Mesuré dans Chromium sur Mac (banc local, vrai modèle, dictionnaire vide) : « Siobhan », « Wojciech Kowalczyk », « Brasserie des Trois Lacs », « Ngozi Adeyemi », « Harmonia Prévoyance » remplacés ; premier envoi 1,8 s chargement compris, suivant 81 ms, WebGPU. Sur les jeux réservés de Studio, le même modèle trouvait 33 personnes sur 34 et 30 organisations sur 31 (`BENCHMARK.md`) : il ne trouve pas tout.

10. **N'importe quel site, à la demande (v0.2, 29 nov. 2026)**, à la demande de Paul (« tous les champs de saisie », Mission OS compris).
   - Pas d'accès à tous les sites dans le manifeste : `optional_host_permissions` (`https://*/*`, `http://*/*`) et permission `scripting`. Le panneau propose « Activer sur ce site » ; Chrome demande l'accès à ce seul site, au clic. Le script de page est alors enregistré pour ce site (`chrome.scripting.registerContentScripts`) et injecté dans l'onglet. « Désactiver » désenregistre le script et rend l'accès.
   - Sur ces sites, pas d'interception de l'envoi : ce qui déclenche un envoi ne se devine pas de façon fiable sur un site inconnu. Un bouton « Protéger » suit le champ en cours (zone de texte, champ texte, éditeur riche ; jamais un mot de passe) et remplace son texte par la version protégée après relecture ; raccourci ⌘⇧E. L'utilisateur envoie avec le bouton du site. Conséquence assumée : un envoi sans clic sur « Protéger » part en clair.
   - Lecture d'une réponse : « Lire la sélection » dans le panneau restaure le texte sélectionné dans la page.
   - Sur une application qui stocke les données (Mission OS, un CRM), ce sont les codes qui sont enregistrés ; ses fonctions travaillent alors sur des codes.
11. **Interface en six langues (v0.2)** : français, anglais, espagnol, allemand, italien, portugais, selon la langue du navigateur ou le choix fait dans les réglages (`src/i18n.ts`, typé sur le français : une clé manquante casse la construction).

12. **Consigne pour l'IA (v0.2.3, 29 nov. 2026)**, à la demande de Paul : face aux codes, les modèles commençaient souvent par s'étonner. Au premier message d'une conversation qui contient des codes, sur Claude, ChatGPT et Gemini, une phrase est ajoutée à la fin (dans la langue de l'interface) : ce sont des pseudonymes, à reprendre tels quels, sans commentaire. « Premier message » : aucun code n'est visible dans la page et l'adresse de la conversation n'a pas déjà reçu la consigne (`sessionStorage`). Réglage « Expliquer les codes à l'IA », activé par défaut. La phrase ne contient aucune donnée et ne figure pas dans l'aperçu de relecture.
13. **Modèle de détection mis en avant (v0.2.3)** : tant qu'il n'est pas installé et activé, le panneau l'annonce en tête, avec un bouton qui ouvre les réglages sur la section « Détection des noms » ; la création du coffre y mène aussi. Le message « Rien à remplacer » précise alors que seuls les noms du dictionnaire sont reconnus.

## Limites connues (v0.1)

- Ce que l'on tape dans la zone de saisie du site, le site le voit avant l'envoi et pourrait le transmettre (brouillons, saisie semi-automatique). Le panneau propose une zone « Rédiger ici » pour ce cas.
- Les fichiers ne sont pas protégés. Un fichier collé ou déposé est retenu ; un fichier choisi par le bouton du site ne peut pas l'être, l'utilisateur est prévenu.
- Les sélecteurs suivent le balisage actuel des sites et casseront quand il changera. Le 29 nov. 2026, ChatGPT connecté avait changé le sien (éditeur sans `#prompt-textarea`, bouton d'envoi sans `data-testid`) : l'Entrée n'était plus interceptée et le message partait en clair. Depuis la v0.2.3, quand la zone de saisie est introuvable, l'Entrée dans un champ modifiable est retenue et signalée ; un clic sur un bouton d'envoi qu'aucun sélecteur ne reconnaît ne peut pas l'être. Vérifiés connecté le 29 nov. 2026 : ChatGPT, Claude, Gemini.
- Sans le modèle installé et activé, un nom absent du dictionnaire et sans forme reconnaissable part tel quel. Avec, des noms peuvent encore être manqués (un prénom isolé, un nom sans contexte).
- Modèle : 580 Mo sur disque, 1,5 à 3 Go de mémoire pendant l'usage. Ordinateur seulement.
- Dictionnaire saisi ou importé à la main ; pas de synchronisation avec Mission OS.

## Alternatives écartées

- **Intercepter les requêtes réseau du site** (`fetch` dans la page) : formats propres à chaque site et changeants, flux de réponse à réécrire, et le code qui patche `fetch` tourne dans le monde de la page.
- **Relecture dans la page** : elle afficherait les vraies valeurs là où le site peut les lire.
- **Clé stockée en clair ou CryptoKey persistée à côté des données** : contraire à la règle « clé jamais à côté des données ».
