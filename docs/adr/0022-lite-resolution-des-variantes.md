# ADR 0022 — Lite : rattacher les variantes à une entité connue

Statut : accepté (29 nov. 2026). Complète les ADR 0020 (Lite) et 0021 (extension).

## Contexte

Avec les seules clés de résolution (ADR 0007, `keys.py`), « Nova Industires », « JM » ou « Marchetti » recevaient un jeton différent de « Nova Industrie », « Jean-Michel Bernard » ou « Hélène Marchetti ». Le modèle voyait trois personnes là où il n'y en a qu'une, et « JM » n'était même pas détecté. Paul demande que l'extension rattache ces variantes.

Studio traite ces formes (initiales, nom seul, abréviations) comme des suggestions à valider dans le référentiel, jamais comme des fusions automatiques.

## Décision

1. **`EntityResolver` dans Lite** (`lite/src/resolve.ts`), branché dans le moteur par l'option `resolver`. Il ne travaille que sur les personnes, organisations et projets.
2. **Formes reconnues**, toujours par rapport à des entités connues : faute de frappe (Damerau-Levenshtein sur la clé de résolution : rien sous 5 lettres, 1 écart jusqu'à 8, 2 au-delà, même première lettre, même nombre de mots) ; initiales (« JM », « J.-M. », « JMB », « NI » pour une organisation de deux mots ou plus) ; prénom seul, nom seul, initiale et nom, nom puis prénom ; abréviation (« Aquitaine Ind »).
3. **Un seul candidat, sinon rien.** Une variante n'est rattachée que si exactement une entité connue convient ; elle reçoit alors le jeton de cette entité. Plusieurs candidats : jeton distinct. Les sigles courants (RH, DSI, PDF, TVA…) ne sont jamais lus comme des initiales ; un mot isolé en minuscules de moins de 7 lettres n'est jamais une faute de frappe (« matin » n'est pas « Martin »).
4. **Rattachement visible et réversible.** Chaque détection rattachée porte `link: { canonical, reason }`. L'extension l'affiche dans la relecture (« JM → Jean-Michel Bernard · initiales · séparer ») ; « séparer » refait la pseudonymisation en gardant cette valeur à part (`pseudonymize(text, { separate })`). C'est la transposition, dans un flux de messages, de la validation des suggestions de Studio.
5. **Prénom composé et même message** (complément du 29 nov.) : un prénom composé seul (« Pierre-Antoine ») est une cible pour ses initiales (« PA »). Les noms trouvés dans le message en cours comptent aussitôt pour ses variantes, sauf ceux qui sont eux-mêmes la variante d'un autre nom du message (« PA » n'est pas appris comme une personne à part).
6. **Nom d'un seul mot et catégorie déjà connue** (complément du 29 nov.) : pour une organisation ou un projet, les capitales internes comptent comme des débuts de mot (« FD » pour « FairDeal ») ; à défaut, des initiales peuvent désigner un nom d'un seul mot de 5 lettres ou plus qui commence par la première et contient les autres dans l'ordre (« FD » pour « fairdeal »). Règle plus lâche, donc seulement si aucune initiale de mots ne convient, et toujours avec un seul candidat. Une valeur déjà connue sous une seule catégorie garde cette catégorie et son jeton, même si le modèle la classe autrement (raison `known_category`) ; connue sous deux catégories, une valeur qui commence par un prénom connu reste une personne. Une variante rattachée prend toujours la catégorie de l'entité visée (« PA » classé organisation par le modèle reste Pierre-Antoine, une personne).
7. **Mémoire des entités dans l'extension** : les entités connues sont le dictionnaire plus toutes les valeurs déjà pseudonymisées dans le coffre, déchiffrées en mémoire au déverrouillage, jamais écrites en clair. Un nom repéré une fois (par le modèle ou le dictionnaire) rend ses variantes reconnaissables ensuite. Cette mémoire sert aussi à la détection : un nom déjà protégé est cherché à nouveau comme un terme du dictionnaire, même si le modèle le manque la fois suivante (un mot seul doit alors commencer par une capitale, pour qu'un mot courant signalé à tort une fois ne revienne pas partout). Une valeur déjà connue seule (« FD ») peut encore être rattachée à un nom plus complet (« FairDeal ») par initiales, prénom, nom ou abréviation ; jamais par faute de frappe, pour que deux noms connus et proches restent deux entités.

## Conséquences

- Une erreur de rattachement ne fait rien fuir : la variante est remplacée de toute façon. Elle peut faire nommer la mauvaise personne dans la réponse restaurée ; d'où l'affichage de la raison et le bouton « séparer ».
- La restauration rend la forme complète (« JM » revient « Jean-Michel Bernard »).
- Mission OS consomme Lite 0.1.0 : il n'a pas encore cette résolution. La brancher sur son référentiel (qui a déjà ses alias) est un chantier à part.
- Tests : `lite/test/resolve.test.ts` (formes, faux positifs, moteur), `extension/test/unit/core.test.ts` (mémoire après redémarrage, séparation), `extension/test/e2e/extension.test.ts` (relecture, mêmes codes, séparer).
