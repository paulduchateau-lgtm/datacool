# Installation serveur (Linux, Docker Compose)

Compatible linux/arm64 et linux/amd64 (image de base `python:3.12-slim`). Vérifié le 28 nov. 2026 sur Docker Desktop (arm64) : démarrage, HTTPS, refus sans jeton, création de projet avec jeton, absence de route sortante, absence de clair dans le volume.

Ce guide ne crée aucune ressource chez un hébergeur. Pour Scaleway (réseau privé, volume chiffré, comptes, sauvegardes) : `docs/DEPLOY_SCALEWAY.md`.

## 1. Secrets

```bash
scripts/generate-server-secrets.sh
sudo chown 10001 deploy/secrets/master_key   # utilisateur du conteneur
```

Le script crée `deploy/secrets/master_key` (0600) et `deploy/.env` (empreinte du jeton d'API), et affiche le jeton une seule fois. Sauvegardez la clé maîtresse hors du serveur, chiffrée.

## 2. Démarrage

```bash
DATACOOL_DOMAIN=datacool.mondomaine.fr docker compose -f deploy/docker-compose.yml up -d --build
```

Sans `DATACOOL_DOMAIN`, Caddy sert `localhost` avec un certificat auto-signé.

## 3. Appels

```bash
curl https://datacool.mondomaine.fr/api/v1/projects -H "Authorization: Bearer <jeton>"
```

## Comptes de service

Le jeton affiché par `generate-server-secrets.sh` est l'administrateur d'amorçage. Chaque application cliente reçoit son propre compte, avec les seules portées nécessaires :

```bash
docker compose -f deploy/docker-compose.yml exec datacool /app/.venv/bin/datacool accounts create mission-os --scope transmit --scope restore --scope registry:write
```

Le jeton n'est affiché qu'une fois. Révocation : `datacool accounts revoke mission-os`. Portées disponibles : `admin`, `documents`, `transmit`, `restore`, `registry:read`, `registry:write`, `policy:write` (ADR 0011).

## Ressources

L'image contient le modèle GLiNER (téléchargé à la construction, révision épinglée) : environ 5,3 Go. Prévoir au moins 8 Go de mémoire (environ 3,7 Go mesurés pour le seul moteur NER) et environ 10 s de chargement à la première détection, puis après chaque déchargement : le modèle tourne dans un processus arrêté après `DATACOOL_NER_IDLE_SECONDS` secondes sans usage (900 par défaut, 0 pour le garder chargé, ADR 0019). Si le modèle ne se charge pas, Datacool démarre en mode dégradé et refuse d'exporter (`GET /api/v1/health` → `ner.available: false`).

## Isolement

- Le conteneur Datacool n'a accès qu'au réseau `backend` (interne, sans sortie). Seul Caddy publie le port 443.
- Système de fichiers en lecture seule, capacités retirées, `no-new-privileges`.

## Recommandations (non fournies par le dépôt)

- Disque ou volume chiffré (LUKS) pour `datacool-data`.
- Accès par VPN ou liste d'adresses autorisées : ne pas exposer Datacool publiquement.
- Sauvegardes : `datacool backup create|verify|restore` (sans la clé maîtresse), copiées hors de la machine ; clé maîtresse sauvegardée séparément, chiffrée.
- Écoute limitée au réseau privé : `DATACOOL_BIND_ADDRESS`.

## Limites actuelles

Comptes de service non limités à certains projets.
