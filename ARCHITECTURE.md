# Architecture

Phase 5, 29 nov. 2026. Évolutions prévues : `docs/INTEROP_AUDIT.md`. Décisions détaillées dans `docs/adr/`.

## Principe

Datacool est un service autonome. Le moteur (API FastAPI) ne dépend pas de son interface : le frontend React n'est qu'un client de l'API, servi par elle s'il est construit. Une application tierce (Mission OS, plus tard) consomme Datacool comme un service privé sur le réseau, sans en embarquer le code. Datacool reste la source de vérité des pseudonymes, des correspondances, des politiques et du journal.

## Vue d'ensemble

```
Navigateur (frontend React servi par l'API)
      │ HTTP localhost (Mac) / HTTPS via Caddy (serveur)
      ▼
FastAPI ── api/ ── projects · documents · jobs · audit
      │
      ├── vault/      clé maîtresse → clés de projet (données, recherche)
      ├── storage/    fichiers chiffrés (AES-256-GCM)
      ├── jobs/       tâches persistantes, reprise, SSE
      ├── audit/      journal chaîné, métadonnées filtrées
      ├── ingestion/  identification des formats par le contenu
      └── SQLite      valeurs sensibles chiffrées par l'application
```

## Modules

| Module | Rôle | État |
|---|---|---|
| `projects` | Projets, copie de politique par projet, effacement cryptographique | fait |
| `documents` | Import, stockage chiffré, doublons (HMAC), extraction chiffrée | fait |
| `ingestion` | Identification par contenu ; représentation normalisée (fragments, éléments non traités) | fait |
| `extraction` | Connecteurs PDF (texte et scan), DOCX, TXT, Markdown, images, CSV, XLSX, JSON | fait |
| `structured` | Profil et règles de colonnes, identité composée, jointures entre fichiers, aperçu (ADR 0016) | fait |
| `ocr` | Apple Vision (Mac), Tesseract (Docker) | fait |
| `recognizers` | Interface `EntityRecognizer` ; règles et validateurs, GLiNER (fenêtres avec chevauchement), heuristiques, dictionnaire, consolidation | fait ; LLM local à faire |
| `ner` | Catalogue des modèles (révisions épinglées), téléchargement à l'installation, processus enfant hors ligne démarré à la demande et arrêté après inactivité (ADR 0019), mode dégradé | fait |
| `processing` | Tâche `project.process` : extraction, détection, propagation, résolution, contrôles ; bilan | fait |
| `entity_resolution` | Entités, occurrences, alias, suggestions ; rattacher, séparer, laisser en clair ; dictionnaire alimenté par API (`DictionarySource`) ; entités poussées par un client sous ses identifiants (ADR 0013) | fait |
| `vault` | Clés, chiffrement, pseudonymes et correspondances versionnées | fait |
| `transformations` | Jeton, valeur fictive, tranche, arrondi, facteur, décalage, généralisation, suppression, conservation | fait |
| `validation` | Problèmes par document, bloquants ou signalés, résolutions | fait |
| `exports` | Rendu, Markdown/TXT, contrôle avant export, archive | fait |
| `restoration` | Texte, Markdown, DOCX, CSV, JSON, valeurs fictives, par version du référentiel | fait |
| `policies` | Modèles, politique par projet, validation, versions et instantanés (ADR 0014) | fait |
| `transmissions` | Texte → texte pseudonymisé, sans conserver le texte, échec fermé ; restauration par transmission | fait (synchrone) |
| `accounts` | Comptes de service, portées par route, acteur courant, restriction à une liste de projets (ADR 0018) | fait |
| `jobs`, `audit`, `storage` | Tâches persistantes avec durée maximale, journal chaîné, fichiers chiffrés | fait |
| `vault/rotation`, `vault/keys_cli` | Rotation de la clé maîtresse en deux temps, rotation de la clé de données d'un projet, registre des champs chiffrés (ADR 0017) | fait |
| `retention` | Suppression quotidienne des documents et exports au-delà de la durée de conservation du projet | fait |
| `security/logs` | Journaux applicatifs sans message d'exception (ADR 0018) | fait |
| `demo/perf` | Mesure de performance aux tailles de la spécification, sur données fictives | fait |

## Modèle de données

Schéma géré par migrations Alembic (`backend/datacool/migrations/`, ADR 0009), appliquées au démarrage avec sauvegarde préalable.

Tables : `projects`, `policies`, `project_keys`, `documents`, `entities`, `entity_occurrences`, `entity_aliases`, `entity_suggestions`, `dictionary_terms`, `entity_external_refs`, `mapping_versions`, `mappings`, `exports`, `transmissions`, `policy_versions`, `validation_results`, `jobs`, `audit_events`, `service_accounts`, `idempotency_records`, `column_rules`, `column_groups`.

Colonnes chiffrées (suffixe `_enc` ou préfixe `encrypted_`) : nom et description de projet, nom de fichier, valeur canonique d'entité, alias, nom de feuille, chemin JSON, paramètres de transformation.

Colonnes d'empreinte (HMAC, clé de recherche du projet) : `content_digest`, `canonical_lookup_digest`, `alias_lookup_digest`.

## API v1

Toutes les routes sont sous `/api/v1` ; une évolution incompatible ouvrira `/api/v2`. Le document OpenAPI est un contrat versionné dans le dépôt (`docs/openapi-v1.json`, ADR 0010) : un test échoue si l'API s'en écarte.

- Erreurs : `{"error": {"code", "message", "details"}}`, codes stables listés dans `backend/datacool/api/errors.py`. Aucune erreur ne renvoie le contenu envoyé.
- Authentification : en mode serveur, comptes de service à portées (ADR 0011) et administrateur d'amorçage ; en mode Mac, utilisateur local. L'acteur est inscrit dans chaque évènement du journal.
- `Idempotency-Key` sur les écritures : la première réponse est rejouée pendant 24 h (chiffrée en base), une autre requête avec la même clé est refusée. Les routes de restauration l'ignorent.

Documentation interactive : `GET /api/v1/docs` (OpenAPI : `/api/v1/openapi.json`).

| Méthode | Chemin | Rôle |
|---|---|---|
| GET | `/api/v1/health` | État |
| GET | `/api/v1/policies/templates` | Modèles de politique |
| POST, GET | `/api/v1/projects` | Créer, lister |
| GET, DELETE | `/api/v1/projects/{id}` | Lire, supprimer (effacement cryptographique) |
| POST, GET | `/api/v1/projects/{id}/documents` | Importer, lister |
| DELETE | `/api/v1/projects/{id}/documents/{doc}` | Supprimer |
| POST | `/api/v1/jobs` | Lancer une tâche (`vault.verify`) |
| GET | `/api/v1/jobs/{id}`, `/api/v1/jobs/{id}/events` | État, flux SSE |
| POST | `/api/v1/jobs/{id}/cancel`, `/resume` | Annuler, reprendre |
| GET | `/api/v1/audit/verify` | Vérifier la chaîne du journal |
| POST | `/api/v1/projects/{id}/process` | Traiter le lot (tâche) ; `?redetect=true` après un changement de politique |
| GET | `/api/v1/projects/{id}/summary`, `/issues` | Bilan, problèmes |
| POST | `/api/v1/projects/{id}/issues/{issue}/resolve` | Résoudre un problème |
| GET | `/api/v1/projects/{id}/entities` | Référentiel |
| POST | `.../entities/{e}/merge`, `/keep`, `.../suggestions/{s}/reject`, `.../occurrences/{o}/decision`, `/split` | Décisions |
| GET, POST | `/api/v1/projects/{id}/dictionary` | Dictionnaire métier (lot, source, identifiant externe) |
| POST, GET | `/api/v1/projects/{id}/exports`, `.../exports/{e}/download` | Exporter, télécharger |
| POST | `/api/v1/projects/{id}/restore`, `/restore/file` | Restaurer (par export ou par version) |
| POST, GET | `/api/v1/projects/{id}/transmissions`, `/{t}` | Transmettre du texte, lire ses métadonnées |
| POST | `/api/v1/projects/{id}/transmissions/{t}/restore` | Restaurer une réponse |
| GET, PUT | `/api/v1/projects/{id}/policy`, `/policy/versions` | Politique du projet, versionnée |
| GET | `/api/v1/audit/events`, `/api/v1/projects/{id}/audit/events` | Journal, paginé (portée `audit:read`) |
| GET, PUT | `/api/v1/projects/{id}/documents/{d}/columns`, `/columns/{c}`, `/preview` | Colonnes d'un fichier structuré, règle, aperçu |
| GET, POST | `/api/v1/projects/{id}/column-groups/suggestions`, `/column-groups` | Jointures entre fichiers |
| POST | `…/entities/{e}/unmerge`, `…/suggestions/{s}/reopen`, `…/issues/{i}/reopen` | Annuler une décision |
| POST, GET, DELETE | `/api/v1/service-accounts` | Comptes de service (admin) |
| PUT, GET, DELETE | `/api/v1/projects/{id}/entities/external/{source}/{external_id}` | Entité poussée par un client |

Toute requête d'écriture porte l'en-tête `X-Datacool-Request: 1` (protection CSRF). `GET /api/v1/health` indique l'état du moteur NER.

Contrats prévus pour les applications clientes (`/api/v1`, transmissions de texte, identifiants externes, comptes de service) : `docs/API_CONTRACTS.md`.

## Détection (ordre de priorité)

1. Motifs structurels et identifiants validés (e-mail, téléphone, IP, URL, clés, IBAN, SIREN…), toujours prioritaires.
2. Dictionnaire du projet.
3. GLiNER, valeurs déjà connues du projet, heuristiques : par confiance puis longueur.

Le modèle et ses étiquettes sont propres à chaque projet (`policy.ner`). Si la politique exige le modèle et qu'il manque : mode dégradé, aucun export des documents concernés.

## Déploiement

- Mac : `scripts/install-mac.sh`, `scripts/start-mac.sh`. Écoute sur 127.0.0.1:8765.
- Serveur : `deploy/docker-compose.yml` (Datacool sur réseau interne, Caddy en HTTPS). Voir `docs/INSTALL_SERVER.md`.
