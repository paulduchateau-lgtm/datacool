# ADR 0011 — Comptes de service et portées

Statut : accepté (phase 3.1, étape 3, 28 nov. 2026)

## Contexte

En mode serveur, un seul jeton donnait tous les droits, et le journal ne savait pas quelle application avait agi. Une application cliente (Mission OS en premier) doit pouvoir pseudonymiser et restaurer sans pouvoir, par exemple, lire tout le référentiel en clair ou supprimer un projet.

## Décision

- **Compte de service** par application cliente : nom stable (`mission-os`), portées, jeton `datacool_…` généré par Datacool, affiché une seule fois. Seule l'empreinte SHA-256 du jeton est stockée (jeton de 256 bits aléatoires : un hachage simple suffit). Révocation immédiate.
- **Portées** : `admin`, `documents`, `transmit`, `restore`, `registry:read`, `registry:write`, `policy:write`. `admin` les inclut toutes.
- **Une table unique** (`datacool/accounts/scopes.py`) associe chaque route à sa portée. Une route absente de la table est réservée à `admin` (échec fermé), et un test vérifie que chaque route de l'OpenAPI y figure.
- Lire le référentiel en clair (`registry:read`) et restaurer (`restore`) sont des droits distincts de l'import de documents (`documents`).
- **Jeton existant** (`DATACOOL_API_TOKEN_SHA256`) : conservé comme administrateur d'amorçage (`bootstrap-admin`), pour créer les comptes et administrer. Les installations existantes continuent de fonctionner.
- **Mode Mac** : utilisateur local unique, acteur `local`, sans jeton (protégé par l'écoute locale, le contrôle d'hôte et l'en-tête anti-CSRF).
- **Journal** : chaque évènement porte l'identifiant de l'acteur, y compris ceux enregistrés dans une tâche de fond (l'acteur est transmis dans la tâche).
- Gestion : `POST/GET/DELETE /api/v1/service-accounts` (admin) et `datacool accounts create|list|revoke`.

## Conséquences et limites

- Les comptes ne sont pas encore limités à certains projets : un compte `registry:read` lit le référentiel de tous les projets. Restriction par projet à prévoir si plusieurs applications clientes partagent une instance.
- Pas d'expiration automatique des jetons : rotation manuelle (créer, basculer, révoquer).
- La portée `transmit` existe déjà pour les transmissions de texte (étape 4).
