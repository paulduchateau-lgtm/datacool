# ADR 0019 — GLiNER dans un processus enfant, déchargé après inactivité

Statut : accepté (phase 5, 28 nov. 2026). Complète l'ADR 0008.

## Contexte

Datacool doit pouvoir tourner en mode serveur sur un Mac personnel, derrière un tunnel, pour servir Mission OS. Jusqu'ici GLiNER était chargé dans le processus de l'API au premier besoin, puis gardé jusqu'à l'arrêt : environ 2,6 Go immobilisés en permanence, même quand personne ne s'en sert.

## Décision

- L'inférence GLiNER tourne dans un **processus enfant local** (`multiprocessing`, méthode `spawn`). Le processus principal lui envoie les textes et les libellés par un tube et reçoit les entités. Aucun port n'est ouvert, aucun réseau n'est utilisé. Le processus principal n'importe ni `gliner` ni `torch`.
- L'enfant démarre à la **première détection qui en a besoin**, et non plus au démarrage du service. Il s'arrête après `DATACOOL_NER_IDLE_SECONDS` secondes sans usage (900 par défaut). Avec `0`, il n'est jamais déchargé et il est préchargé au démarrage, comme avant.
- Il n'est jamais arrêté pendant une détection (verrou tenu par l'inférence), ni pendant un job de traitement de documents (`project.process` tient le moteur du début à la fin du job).
- Une seule instance par modèle. Pendant un chargement, les requêtes attendent sur le verrou au lieu d'échouer.
- **Échec fermé inchangé** : modèle absent, chargement en erreur ou processus mort donnent `NerUnavailable` avec un code stable (`model_not_installed`, `ner_dependencies_missing`, `model_load_failed`, `ner_worker_crashed`, `ner_inference_failed`). Une transmission répond 503 `privacy_engine_unavailable` sans aucun texte ; un document passe en exception `ner_unavailable`, ainsi que les suivants du même job. La détection suivante relance un processus neuf.
- `GET /api/v1/health` ajoute `ner.loaded` (processus en cours d'exécution) et ne déclenche jamais de chargement. `available` garde son sens : modèle installé, dépendances présentes, aucun échec de chargement enregistré.
- Le chemin ONNX (`<modèle>-onnx`, `<modèle>-onnx-int8`) passe par le même processus.

## Isolement de l'enfant

- `spawn` démarre un interpréteur neuf, qui n'hérite pas de la mémoire du parent : ni clé maîtresse, ni clé de projet, ni rien du coffre.
- `spawn` transmet en revanche l'environnement. Le parent masque donc toutes les variables `DATACOOL_*` (dont `DATACOOL_MASTER_KEY_HEX`) le temps du démarrage de l'enfant, qui n'en a besoin d'aucune.
- Dans l'enfant, le hub est forcé hors ligne et toute connexion sortante est refusée (`socket.connect`, `create_connection`, `getaddrinfo`), quelle que soit la bibliothèque qui essaie.
- En cas d'échec, seul un code traverse le tube, jamais le texte d'une exception. L'enfant ne journalise rien.

## Alternatives écartées

- **Tout garder en mémoire** (comportement précédent) : 2,6 Go immobilisés sur un poste personnel, même la nuit.
- **Supprimer le modèle (`del`) dans le même processus** : Python et l'allocateur ne rendent pas la mémoire au système de façon fiable. Seule la fin d'un processus le garantit.
- **Lancer Datacool entier à la demande** : la première requête paierait le démarrage complet (migrations, clés, tâches à reprendre), et les tâches persistantes ou la rétention quotidienne perdraient leur processus hôte.

## Coût

La première détection après une pause attend le chargement : environ 10 s avec le modèle PyTorch (mesures ci-dessous). Une fois le modèle chargé, 8 phrases courtes sont analysées en 0,1 s, tube compris. Le coût du tube seul (copie des textes et des entités) n'a pas été mesuré à part ; les scénarios de `docs/BENCHMARK.md` le comprennent.

`spawn` démarre aussi le traqueur de ressources de `multiprocessing`, un petit processus d'environ 20 Mo qui reste actif.

## Mesures (Mac Apple Silicon, 28 nov. 2026)

`tests/test_ner_process_real.py` lancé dans pytest : mémoire résidente (RSS) du processus principal et de l'enfant, 8 phrases analysées. Quatre exécutions pour le modèle PyTorch, une par variante ONNX.

| Modèle | Parent avant | Parent chargé | Enfant chargé | Après déchargement | Chargement (1er / rechargement) |
|---|---|---|---|---|---|
| `gliner_multi-v2.1` (PyTorch) | 125–128 Mo | 125–129 Mo | 2 636–2 641 Mo | enfant terminé, parent inchangé | 9,7–10,2 s / 9,5–10,1 s |
| `gliner_multi-v2.1-onnx` (fp32) | 125 Mo | 125 Mo | 3 607 Mo | enfant terminé | 6,1 s / 5,2 s |
| `gliner_multi-v2.1-onnx-int8` | 125 Mo | 125 Mo | 1 693 Mo | enfant terminé | 5,2 s / 5,1 s |

Vérification de bout en bout avec `datacool serve` (`DATACOOL_NER_IDLE_SECONDS=5`) :

- au démarrage, serveur à 194 Mo et aucun enfant GLiNER ;
- la première transmission prend 9,5 s et protège les trois noms ; l'enfant occupe alors 2 591 Mo ;
- 9 s plus tard, l'enfant est terminé et `ner.loaded` vaut `false` ;
- la transmission suivante prend 9,5 s et redonne le même pseudonyme ;
- le serveur reste à 194 Mo tout du long.

Pendant un traitement de documents, l'enfant monte plus haut qu'au repos : environ 3,8 Go sur tous les scénarios de `docs/BENCHMARK.md` (section Volumes), pendant que le processus principal reste entre 223 et 781 Mo, sauf sur le CSV de 100 000 lignes (3,7 Go).

ONNX fp32 donne les mêmes scores que PyTorch sur la phrase de test, charge plus vite mais occupe plus de mémoire. INT8 effondre les scores (0,98 → 0,26 sur un nom complet) et ne trouve aucune personne au seuil 0,5 : il n'est pas utilisable en l'état (`docs/BENCHMARK.md`).

## Réglage

- `DATACOOL_NER_IDLE_SECONDS=900` (défaut) convient à un poste qui sert de temps en temps.
- Une valeur plus haute évite des rechargements de 10 s pour un usage par rafales espacées.
- `0` garde le comportement précédent, pour un serveur dédié qui a la mémoire.
