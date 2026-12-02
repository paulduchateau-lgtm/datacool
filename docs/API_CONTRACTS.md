# Contrats d'API pour les applications clientes (projet, phase 3.1)

Statut : principes et routes marqués « existe » implémentés (ADR 0010) ; le reste est une **proposition** à valider. À valider avant développement. Datacool est consommé comme un service privé (réseau privé ou VPN, HTTPS), jamais embarqué dans le code d'un client.

## Principes

État au 28 nov. 2026 : préfixe `/api/v1`, enveloppe d'erreur, `Idempotency-Key`, comptes de service et portées **existent** (ADR 0010, 0011). Les portées de chaque route sont dans `backend/datacool/accounts/scopes.py`. Restriction d'un compte à certains projets : à faire.


- Préfixe `/api/v1`. Toute évolution incompatible ouvre `/api/v2`.
- Authentification : `Authorization: Bearer <jeton de compte de service>`. Chaque compte a des portées : `transmit`, `restore`, `registry:read`, `registry:write`, `policy:write`, `audit:read`, `documents`, `admin`.
- Écritures : `Idempotency-Key: <uuid>` accepté sur tous les POST ; une requête rejouée renvoie la même réponse.
- Erreurs : `{"error": {"code": "transmission_blocked", "message": "…", "details": {…}}}`. Les codes sont stables ; le message est en français et peut changer.
- **Échec fermé** : si la confidentialité ne peut pas être assurée (moteur NER indisponible, contrôle avant transmission bloquant), la réponse est une erreur. Aucune option ne permet de recevoir le texte d'origine à la place.
- Les réponses de transmission ne contiennent jamais de valeur d'origine ni de correspondance. Seules les routes `restore` et `registry:read` renvoient des valeurs d'origine, à des comptes qui en ont le droit.
- Identifiants : UUID hexadécimaux de 32 caractères. Pseudonymes : `[[CAT_XXXXXX]]`.

## Comptes de service (existe, admin)

```json
POST /service-accounts
{"name": "mission-os", "scopes": ["transmit", "restore", "registry:write"], "project_ids": ["…"]}   // project_ids facultatif
→ 201 {"id": "…", "name": "mission-os", "scopes": [...], "token": "datacool_…"}   // jeton affiché une seule fois
```

`GET /service-accounts` (sans jetons), `DELETE /service-accounts/{id}` (révocation immédiate). Refus : 401 `unauthorized` / `invalid_token`, 403 `forbidden_scope` (`details.required` donne la portée attendue).

## Projets et politique

| Méthode | Chemin | Portée | État |
|---|---|---|---|
| POST | `/projects` | admin | existe |
| POST | `/projects/default` | admin | existe : projet « Mes documents », créé au premier appel (201) puis renvoyé (200) ; `is_default` dans chaque projet |
| GET | `/projects/{p}` | registry:read | existe |
| GET | `/projects/{p}/policy` | registry:read | existe |
| PUT | `/projects/{p}/policy` | policy:write | existe |
| GET | `/projects/{p}/policy/versions` | registry:read | existe |

```json
PUT /projects/{p}/policy
{
  "rules": {"PER": {"detect": true, "transformation": "token"}, "MNT": {"detect": true, "transformation": "range"}},
  "ner": {"model": "gliner_multi-v2.1", "threshold": 0.5,
          "labels": {"person": "PER", "organization": "ORG", "project": "PRJ", "site industriel": "LOC"}}
}
→ 200 {"version": 4, "redetection_needed": true, "categories_left_in_clear": []}
→ 422 {"error": {"code": "invalid_policy", "details": {"problems": [{"field": "rules.PER.transformation", "code": "transformation_not_allowed"}]}}}
```

Chaque modification incrémente `version` et garde un instantané (ADR 0014). Transmissions et exports enregistrent la version utilisée. Après un changement de détection : `POST /projects/{p}/process?redetect=true`.

## Transmissions de texte (existe, ADR 0012)

Implémenté tel que décrit, sauf le mode asynchrone (`"async": true`), pas encore fait. Réponse : `transmission_id`, `text`, `mapping_version`, `policy_version`, `engines` (liste), `checks`, `entities` (`pseudonym`, `category`, `external_refs`). Un client ne voit dans `external_refs` que ses propres identifiants, sauf portée `registry:read`.

```json
POST /projects/{p}/transmissions                          portée : transmit
{
  "text": "Jean Dupont valide le budget du Projet Horizon.",
  "format": "text",                     // text | markdown
  "language": "fr",
  "context": {"client": "mission-os", "conversation_id": "c-981"}   // codes, jamais de contenu
}
→ 201
{
  "transmission_id": "8f2c…",
  "text": "[[PER_7F2A91]] valide le budget du Projet [[PRJ_23D178]].",
  "mapping_version": 12,
  "policy_version": 4,
  "detection": {"engines": ["rules", "dictionary", "gliner_multi-v2.1"]},
  "checks": [{"code": "residual_possible_name", "severity": "warning", "count": 1}],
  "entities": [{"pseudonym": "[[PER_7F2A91]]", "category": "PER", "external_ref": {"source": "mission-os", "id": "per-104"}}]
}
```

Erreurs :

| HTTP | Code | Sens |
|---|---|---|
| 503 | `privacy_engine_unavailable` | Moteur requis par la politique indisponible. Rien n'est transmis. |
| 422 | `transmission_blocked` | Contrôle bloquant (valeur protégée restante, identifiant validé). `details.checks` donne les codes. |
| 413 | `text_too_large` | Au-delà du seuil synchrone : utiliser `"async": true`, qui renvoie `202 {"job_id"}`. |

Le texte d'origine n'est pas conservé. Les entités et correspondances le sont (c'est ce qui permet la restauration et la cohérence entre conversations).

## Restauration

| Méthode | Chemin | Portée | État |
|---|---|---|---|
| POST | `/projects/{p}/restore` avec `export_id` | restore | existe |
| POST | `/projects/{p}/transmissions/{t}/restore` | restore | existe |
| POST | `/projects/{p}/restore` avec `mapping_version` | restore | existe |

```json
POST /projects/{p}/transmissions/{t}/restore
{"text": "Selon [[PER_7F2A91]], le budget… [PER_7F2A91] …", "accept_altered": false}
→ 200
{"text": "Selon Jean Dupont, le budget… [PER_7F2A91] …", "replaced": 1,
 "issues": [{"code": "altered_token", "start": 30, "end": 42, "token": "[PER_7F2A91]", "suggestion": "[[PER_7F2A91]]"}]}
```

Codes d'anomalie (existent) : `unknown_token`, `altered_token`, `other_project_token`, `token_after_export`, `non_restorable_amount`, `deleted_value`, `date_unshifted`. Aucune correspondance n'est inventée.

## Référentiel et identifiants externes (existe, ADR 0013)

L'application cliente est la source de vérité de ses entités ; elle les pousse, Datacool ne la lit jamais.

```json
PUT /projects/{p}/entities/external/{source}/{external_id}     portée : registry:write
{"category": "PER", "value": "Jean Dupont", "aliases": ["J. Dupont", "Monsieur Dupont"]}
→ 200 {"entity_id": "…", "pseudonym": "[[PER_7F2A91]]", "created": false, "renamed": false,
       "homonym_of": null, "aliases_added": 2, "alias_conflicts": 0}
```

- Idempotent : la même paire (`source`, `external_id`) désigne toujours la même entité et le même pseudonyme.
- Les alias poussés sont des alias **validés** (l'application cliente en répond). Les rapprochements que Datacool propose lui-même restent des suggestions.
- `external_id` est chiffré au repos, comme les valeurs.
- Suppression côté client : `DELETE` détache l'identifiant externe ; le pseudonyme reste restaurable pour les transmissions passées.

| Méthode | Chemin | Portée | État |
|---|---|---|---|
| GET | `/projects/{p}/entities` | registry:read | existe (avec `external_refs`) |
| POST | `.../entities/{e}/merge`, `/keep`, `.../occurrences/{o}/split` | registry:write | existe |
| GET | `/projects/{p}/entities?external_source=…` | registry:read | existe |
| GET, DELETE | `/projects/{p}/entities/external/{source}/{id}` | registry:read, registry:write | existe |

## Dictionnaire (existe)

```json
POST /projects/{p}/dictionary                                 portée : registry:write
{"source": "mission-os", "terms": [{"category": "ORG", "value": "Logidis", "external_id": "org-42"}]}
→ 201 {"added": 1, "skipped": 0}
```

## Journal (existe, ADR 0015)

`GET /audit/events` et `GET /projects/{p}/audit/events` (portée `audit:read`) : filtres `action_prefix`, `actor`, pagination `after_seq` / `limit` (≤ 500) / `next_after_seq`. Chaque évènement : `seq`, `timestamp`, `action`, `object_type`, `object_id`, `actor`, `metadata` (codes et nombres), `prev_hash`, `hash`. `GET /audit/verify` : intégrité de toute la chaîne.

## Annulation (existe, ADR 0015)

`POST …/entities/{e}/unmerge`, `POST …/suggestions/{s}/reopen` (portée `registry:write`), `POST …/issues/{i}/reopen` (portée `documents`). 409 `nothing_to_undo` si rien à annuler. Séparation d'homonymes : la réponse donne `split_from`, à rattacher pour annuler.

## Données structurées (existe, ADR 0016)

`GET …/documents/{d}/columns` (portée `registry:read` : les exemples montrent des valeurs d'origine), `GET …/documents/{d}/preview`, `PUT …/documents/{d}/columns/{c}` (portée `documents`) avec `category`, `role`, `transformation`, `params` (`step`, `factor`, `offset`, `granularity`), `scope` (`column`, `document`, `project`) → `{"documents_to_process": n}` puis `POST /process`. `GET …/column-groups/suggestions`, `POST …/column-groups` (`members`, `category`, `transformation`). Refus : 422 `invalid_column_rule` (`details.reason`).

## Documents et jobs (existent)

`POST /projects/{p}/documents`, `POST /projects/{p}/process` → `{"job_id"}`, `GET /jobs/{id}`, `GET /jobs/{id}/events` (SSE), `POST /jobs/{id}/cancel|resume`, `POST /projects/{p}/exports`, `GET .../exports/{e}/download`.

## Santé

`GET /health` (existe) : `{"status", "version", "mode", "ner": {"model", "available", "reason", "loaded"}}`. `loaded` dit si le processus du modèle tourne (ADR 0019) ; un appel à health ne le démarre jamais. Un client doit refuser d'envoyer quoi que ce soit à un LLM tant que `ner.available` est faux pour une politique qui l'exige ; la transmission le refusera de toute façon (503).

## Modèle de l'application Mac (existe, ADR 0024)

Portée `admin`, mode Mac seulement (`422 model_install_mac_only` en mode serveur). `GET /models/{name}` → `{"name", "state", "received", "total", "error", "source_host"}`, `state` parmi `absent`, `downloading`, `importing`, `verifying`, `installed`, `failed`. `POST /models/{name}/download` (202) lance le seul téléchargement de Datacool ; `POST /models/{name}/cancel` l'interrompt ; `POST /models/{name}/import` reçoit l'archive elle-même (`application/octet-stream`). Codes d'échec dans `error` : `download_failed`, `download_host_refused`, `archive_size_mismatch`, `archive_hash_mismatch`, `archive_invalid`, `install_failed`, `import_interrupted`. Refus immédiats : `404 model_not_found`, `409 model_install_busy`, `422 archive_size_mismatch` (taille déclarée différente).
