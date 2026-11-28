# ADR 0012 — Transmissions de texte

Statut : accepté (phase 3.1, étapes 4 et 5, 28 nov. 2026)

## Contexte

Une application cliente (par exemple avant un appel à un LLM externe) doit pouvoir pseudonymiser du texte sans créer de document, puis restaurer la réponse. Le texte d'origine ne doit pas rester dans Datacool, et un défaut de protection doit bloquer l'envoi.

## Décision

- `POST /api/v1/projects/{p}/transmissions` (portée `transmit`) : texte en entrée, texte pseudonymisé en sortie, synchrone, jusqu'à 200 000 caractères (au-delà : 413 `text_too_large`).
- **Même pipeline que les documents** : règles et validateurs, GLiNER, heuristiques, dictionnaire, valeurs déjà connues du projet ; même résolution d'entités (`Resolver`) et mêmes pseudonymes. Une personne a le même jeton dans un document exporté et dans toutes les conversations du projet.
- **Échec fermé, sans contournement** :
  - moteur exigé indisponible → 503 `privacy_engine_unavailable` ;
  - second contrôle bloquant (valeur protégée restante, identifiant validé) → 422 `transmission_blocked`, avec les codes de contrôle ;
  - dans les deux cas, aucun texte n'est renvoyé, ni d'origine ni partiellement transformé.
- **Rien du texte n'est conservé** : la table `transmissions` n'a pas de colonne de texte. Elle garde le statut, les versions de politique et de référentiel, les moteurs utilisés, des codes et des nombres, le contexte de corrélation et l'acteur. Les entités et correspondances, elles, sont conservées (c'est ce qui permet la restauration et la cohérence entre conversations).
- La réponse ne contient que des pseudonymes et leur catégorie, jamais de valeur d'origine.
- Contexte client (`context`) : 8 paires au plus, codes `[A-Za-z0-9_.:-]` seulement, pour corréler (conversation, client), jamais du contenu.
- Chaque transmission réussie fige une version du référentiel (`mapping_version`), comme un export.
- **Restauration** : `POST …/transmissions/{t}/restore` (portée `restore`), ou `POST …/restore` avec `mapping_version` au lieu d'`export_id` (exactement l'un des deux). Une transmission refusée n'est pas restaurable (409).
- Idempotence : une transmission rejouée avec la même clé renvoie la même réponse (texte pseudonymisé seulement, chiffré au repos 24 h).

## Limites

- Pas de transmission asynchrone (job) pour les textes longs : à ajouter si un client en a besoin.
- Les mentions trouvées dans une transmission ne sont pas comptées comme occurrences dans le référentiel (pas de document).
- Chaque transmission crée une version du référentiel : la table `mapping_versions` grossit avec l'usage.
