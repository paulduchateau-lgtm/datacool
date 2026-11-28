# Architecture

Phase 2 (fondations), 28 nov. 2026. Décisions détaillées dans `docs/adr/`.

## Vue d'ensemble

```
Navigateur (frontend, phase 3)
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
| `projects` | Projets, copie de politique par projet, suppression avec effacement cryptographique | fait |
| `documents` | Import, stockage chiffré, doublons (HMAC), suppression | fait |
| `ingestion` | Identification par signature, refus des archives piégées ; interface `Connector` | identification faite, connecteurs phase 3 |
| `vault` | Clé maîtresse (trousseau, fichier), clés de projet, chiffrement des valeurs ; tables `mappings`, `mapping_versions` | clés faites, correspondances phase 3 |
| `storage` | Fichiers chiffrés, noms aléatoires, 0600 | fait |
| `jobs` | Tâches persistantes, annulation, reprise, SSE ; tâche `vault.verify` | fait |
| `audit` | Journal chaîné SHA-256, liste blanche de métadonnées | fait |
| `policies` | Modèles de politique (taxonomie PER…DATE) | modèles faits, édition phase 3 |
| `entity_resolution` | Tables entités, occurrences, alias | schéma fait, logique phase 3 |
| `recognizers` | Interface `Recognizer` | phase 3 |
| `ocr`, `extraction` | — | phase 3 |
| `transformations` | — | phase 3/4 |
| `validation` | Table des résultats de contrôle | schéma fait, contrôles phase 3/5 |
| `exports`, `restoration` | Table des exports | phase 3 |

## Modèle de données

Tables : `projects`, `policies`, `project_keys`, `documents`, `entities`, `entity_occurrences`, `entity_aliases`, `mapping_versions`, `mappings`, `exports`, `validation_results`, `jobs`, `audit_events`.

Colonnes chiffrées (suffixe `_enc` ou préfixe `encrypted_`) : nom et description de projet, nom de fichier, valeur canonique d'entité, alias, nom de feuille, chemin JSON, paramètres de transformation.

Colonnes d'empreinte (HMAC, clé de recherche du projet) : `content_digest`, `canonical_lookup_digest`, `alias_lookup_digest`.

## API (phase 2)

Documentation interactive : `GET /api/docs` (OpenAPI : `/api/openapi.json`).

| Méthode | Chemin | Rôle |
|---|---|---|
| GET | `/api/health` | État |
| GET | `/api/policies/templates` | Modèles de politique |
| POST, GET | `/api/projects` | Créer, lister |
| GET, DELETE | `/api/projects/{id}` | Lire, supprimer (effacement cryptographique) |
| POST, GET | `/api/projects/{id}/documents` | Importer, lister |
| DELETE | `/api/projects/{id}/documents/{doc}` | Supprimer |
| POST | `/api/jobs` | Lancer une tâche (`vault.verify`) |
| GET | `/api/jobs/{id}`, `/api/jobs/{id}/events` | État, flux SSE |
| POST | `/api/jobs/{id}/cancel`, `/resume` | Annuler, reprendre |
| GET | `/api/audit/verify` | Vérifier la chaîne du journal |

## Déploiement

- Mac : `scripts/install-mac.sh`, `scripts/start-mac.sh`. Écoute sur 127.0.0.1:8765.
- Serveur : `deploy/docker-compose.yml` (Cloak sur réseau interne, Caddy en HTTPS). Voir `docs/INSTALL_SERVER.md`.
