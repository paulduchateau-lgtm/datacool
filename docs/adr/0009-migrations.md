# ADR 0009 — Migrations de schéma (Alembic)

Statut : accepté (phase 3.1, étape 1, 28 nov. 2026)

## Contexte

Jusqu'à la phase 3, le schéma était créé par `create_all`, qui ne modifie jamais une table existante. Datacool doit pouvoir évoluer indépendamment des applications qui le consomment, avec des données conservées d'une version à l'autre : une migration explicite est nécessaire avant toute donnée réelle.

## Décision

- Alembic (MIT), migrations dans `backend/datacool/migrations/versions/`, numérotées `0001`, `0002`… Révision initiale `0001` = schéma de fin de phase 3.
- Appliquées automatiquement au démarrage (`init_engine`), dans la connexion de l'application (mêmes pragmas). Mode batch SQLite pour les modifications de tables.
- Avant d'appliquer une migration sur une base existante : copie de sauvegarde par l'API de sauvegarde en ligne de SQLite, à côté de la base (`datacool.sqlite3.avant-<révision>-<date>`), droits 0600. Les valeurs y restent chiffrées comme dans la base.
- Base créée avant les migrations : adoptée (marquée `0001`) seulement si son schéma est identique à celui de `0001` ; sinon Datacool refuse de démarrer plutôt que de deviner.
- `create_all` n'est plus utilisé, sauf dans un test qui simule une base ancienne.
- Un test compare les modèles et le schéma migré : toute modification de modèle sans migration fait échouer la suite.
- Commandes : `datacool db status`, `datacool db upgrade`, `datacool db revision -m "…"` (développement).

## Conséquences

- Pas de retour arrière automatique : la sauvegarde avant migration sert de point de restauration.
- Les sauvegardes s'accumulent dans le dossier de données : leur purge relève de la politique de sauvegarde (phase 5).
- Le cycle de clés étrangères `projects` ↔ `policies` est accepté par SQLite ; un passage à PostgreSQL demandera de créer l'une des deux clés après les tables.
