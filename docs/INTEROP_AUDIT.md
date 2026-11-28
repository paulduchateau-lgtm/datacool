# Audit d'interopérabilité (fin de phase 3, 28 nov. 2026)

Objectif : Cloak doit pouvoir devenir la couche de confidentialité d'applications tierces (la première étant Mission OS), consommé comme un **service privé**, avec deux dépôts, deux cycles et deux déploiements distincts. Cloak reste un produit autonome.

Répartition de la vérité :

- **Application cliente** (Mission OS) : source de vérité des entités métier (personnes, clients, missions).
- **Cloak** : source de vérité des pseudonymes, des correspondances, des politiques de confidentialité et du journal.

Aucun développement d'intégration n'est fait à ce stade.

## Exigences et état actuel

| # | Exigence | État | Constat |
|---|---|---|---|
| 1 | Moteur indépendant du frontend | **Oui** | Le frontend est un client de l'API comme un autre. L'API le sert seulement si `frontend/dist` existe ; un déploiement « service » peut s'en passer. |
| 2 | Toutes les fonctions métier par API | **Partiel** | Projets, documents, traitement, référentiel, dictionnaire, export, restauration : oui. Manquent la lecture et la modification de la politique, la lecture du journal, l'annulation d'une décision. |
| 3 | Traiter du texte sans import de fichier | **Non** | Le texte doit être importé comme fichier `.txt`, donc stocké. Il faut une opération « transmission » sur du texte, synchrone, sans conserver le texte d'origine. |
| 4 | Entités liées à des identifiants externes | **Partiel** | Les termes du dictionnaire portent un identifiant externe chiffré et une source. Les entités du référentiel n'en ont pas. |
| 5 | Dictionnaire alimenté par programme | **Oui** | `POST /api/projects/{id}/dictionary` (lot, source, identifiant externe, dédoublonnage) et l'interface `DictionarySource`. |
| 6 | Correspondances réutilisées entre traitements et conversations | **Oui, au niveau projet** | Le référentiel est propre au projet et persistant. Une conversation = des transmissions dans un même projet. |
| 7 | Politiques configurables par projet | **Partiel** | Chaque projet a sa copie de politique (règles et moteur NER), sans API pour la lire ni la modifier. |
| 8 | Restauration programmatique | **Oui, avec réserve** | `POST /restore` et `/restore/file`, mais liés à un `export_id`. Il faut pouvoir restaurer d'après une transmission. |
| 9 | Traitements longs en jobs | **Oui** | Tâches persistantes, reprise, annulation, flux SSE. |
| 10 | Service indépendant sur Scaleway | **Partiel** | Image Docker, réseau sans sortie, HTTPS. Manquent : migrations de schéma, comptes de service, sauvegardes, dimensionnement mémoire (environ 3,3 Go par processus avec GLiNER). |
| 11 | Correspondances jamais exposées aux LLM | **Oui, par construction** | Cloak n'appelle aucun LLM. Les sorties ne contiennent que des jetons. Mais tout jeton d'API peut lire le référentiel en clair : il faut des droits séparés. |
| 12 | Un échec bloque la transmission, sans contournement | **Oui pour les documents** | Mode dégradé NER : document en exception, export refusé, aucune action « accepter ». À étendre aux transmissions de texte (échec fermé). |

## Points de couplage et dette technique

| Point | Gravité | Commentaire |
|---|---|---|
| Pas de migrations de schéma (`create_all`) | Haute | Bloquant pour des déploiements indépendants qui évoluent : Alembic nécessaire avant toute donnée réelle. |
| Un seul jeton d'API, sans droits ni identité de client | Haute | Le journal ne sait pas quelle application a agi. Il faut des comptes de service avec des droits (`transmit`, `restore`, `registry:read`, `registry:write`, `admin`). |
| Pas de version dans les chemins d'API (`/api/...`) | Moyenne | À figer en `/api/v1` avant le premier client externe ; l'interface actuelle peut migrer en même temps. |
| Erreurs en français libre (`detail`) | Moyenne | Un client machine a besoin de codes stables : `{"error": {"code", "message"}}`. |
| Restauration liée à l'objet `Export` (fichiers zip) | Moyenne | Généraliser en « transmission » (fichiers ou texte), qui fige une version du référentiel. |
| Pas d'idempotence sur les POST | Moyenne | Un client qui rejoue une requête crée un doublon (projet, export). En-tête `Idempotency-Key` à prévoir. |
| Résumé (`/summary`) pensé pour l'écran L2 | Faible | Utile tel quel ; ne pas en faire un contrat. |
| SQLite, un seul processus d'écriture | Faible pour un service unique | Suffisant pour une instance. Passer à PostgreSQL seulement si plusieurs instances sont nécessaires. |
| Modèle NER chargé par processus (3,3 Go) | Faible | Dimensionner l'instance (8 Go minimum) ; ONNX et INT8 à étudier (phase 5). |
| Règles déterministes centrées sur le français | Moyenne | Dates, montants en dollars, adresses anglaises non couverts (benchmark jeu D). |

Aucune refonte majeure n'est nécessaire : la séparation en modules (`recognizers`, `entity_resolution`, `vault`, `transformations`, `exports`, `restoration`) permet d'ajouter la transmission de texte comme une nouvelle entrée du même pipeline. La seule modification structurante est le passage à des migrations.

## Proposition : phase 3.1, préparation de l'interopérabilité

À valider avant tout développement. Ordre proposé :

1. **Migrations Alembic** et schéma de base figé (prérequis à tout le reste).
2. **API v1** : préfixe `/api/v1`, erreurs à codes stables, `Idempotency-Key`, OpenAPI publié comme contrat avec tests de contrat.
3. **Comptes de service** : un jeton par application cliente, droits par portée, identité du client dans le journal. Le jeton actuel devient le compte « admin ».
4. **Transmissions de texte** : `POST /transmissions` (texte → texte pseudonymisé), synchrone pour un texte court, job au-delà d'un seuil. Le texte d'origine n'est pas conservé ; les entités et correspondances le sont. Échec fermé (503 `privacy_engine_unavailable`, 422 `transmission_blocked`) : jamais de texte en clair renvoyé.
5. **Restauration par transmission** et par version, en plus de l'export.
6. **Identifiants externes sur les entités** : `external_source` + identifiant externe chiffré, création ou rattachement par l'API (upsert idempotent). L'application cliente pousse ses entités ; Cloak ne la lit jamais.
7. **API de politique** : lecture, modification versionnée (`version` incrémentée, exports et transmissions liés à leur version).
8. **Journal par API** (lecture filtrée par projet) et annulation des décisions.
9. **Déploiement Scaleway documenté** : instance, volume chiffré, réseau privé entre applications, sauvegardes chiffrées, rotation des jetons. Aucune ressource créée sans autorisation.

Hors périmètre de la 3.1 : le connecteur Mission OS lui-même, le proxy LLM, le serveur MCP (phase 6).

Contrats d'API : `docs/API_CONTRACTS.md`.
