# ADR 0015 — Journal par API et annulation des décisions

Statut : accepté (phase 3.1, étape 8, 28 nov. 2026)

## Journal

- `GET /api/v1/audit/events` et `GET /api/v1/projects/{p}/audit/events`, portée **`audit:read`** (nouvelle, distincte d'`admin` : on peut auditer sans pouvoir administrer). `GET /api/v1/audit/verify` passe aussi en `audit:read`.
- Filtres : projet, préfixe d'action (`entity.`), acteur. Pagination par numéro de séquence (`after_seq`, `limit` ≤ 500, `next_after_seq`).
- Chaque évènement est renvoyé avec `prev_hash` et `hash` : un client peut vérifier lui-même la continuité d'un segment.
- Le journal ne contient que des identifiants, nombres et codes (liste blanche à l'écriture, ADR 0004) : l'exposer ne révèle aucune valeur de document.

## Annulation

Règle UX : pas de confirmation avant une action courante réversible, « Annuler » après coup. Chaque décision courante a son inverse, lui-même journalisé :

| Décision | Annulation |
|---|---|
| Rattacher une forme à une entité (`merge`) | `POST …/entities/{e}/unmerge` : alias de rattachement retiré, suggestions rouvertes. Les deux pseudonymes restent restaurables. |
| Ne plus proposer (`suggestions/{s}/reject`) | `POST …/suggestions/{s}/reopen` |
| Résoudre un problème (`issues/{i}/resolve`) | `POST …/issues/{i}/reopen` ; un document exclu revient. Une « relance de la détection » n'est pas annulable (le problème réapparaît seul si le moteur manque toujours). |
| Séparer des homonymes (`occurrences/{o}/split`) | Rattacher la nouvelle entité à `split_from`, renvoyé par la séparation. |
| Laisser en clair (`entities/{e}/keep`), décision sur une mention | Déjà réversibles : remettre la valeur précédente. |

Annuler une décision déjà annulée renvoie 409 `nothing_to_undo`. L'interface affiche une barre « Annuler » pendant 10 s après une décision (problèmes, identités incertaines, entités laissées en clair).

## Limites

- Pas d'annulation d'une modification de politique : remettre la version précédente par `PUT` (l'historique la donne).
- Les exports et transmissions déjà faits ne sont pas « annulés » : ce qui est sorti est sorti.
