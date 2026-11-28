# ADR 0014 — Politique de confidentialité par API, versionnée

Statut : accepté (phase 3.1, étape 7, 28 nov. 2026)

## Décision

- `GET /api/v1/projects/{p}/policy` (portée `registry:read`), `PUT` (portée `policy:write`), `GET …/policy/versions` (historique).
- Chaque modification incrémente `version` et enregistre un instantané immuable (règles, moteur NER, relecture humaine, acteur). Exports et transmissions enregistrent la version utilisée : on peut toujours relire les règles appliquées. Les projets antérieurs reçoivent l'instantané de leur version courante avant leur première modification.
- Validation stricte, refus global avec la liste des problèmes (`invalid_policy`, `details.problems`) :
  - les 9 catégories, chacune avec une transformation connue ;
  - tranche (`range`) réservée aux montants, décalage (`shift`) aux dates ;
  - une catégorie non détectée est forcément laissée en clair (`keep`) ;
  - modèle NER présent dans le catalogue, seuil entre 0,3 et 0,95, au plus 12 étiquettes associées à la taxonomie (catégories métier libres, par exemple `"site industriel": "LOC"`).
- La réponse signale `redetection_needed` (ce qui est cherché a changé) et `categories_left_in_clear` (catégories auparavant protégées désormais laissées en clair, aussi comptées dans le journal). Aucun blocage : la politique appartient au responsable du projet, mais l'affaiblissement est visible.
- Re-détection explicite : `POST /process?redetect=true` repasse les documents analysés en détection, en réutilisant leur extraction (OCR compris). Les rattachements sont conservés, les décisions au niveau d'une mention sont perdues.

## Limites

- Pas d'édition de la politique dans l'interface web (API seulement).
- Les étiquettes métier sont stockées en clair : elles ne doivent pas contenir de valeur confidentielle.
