# Déployer Datacool sur Scaleway, comme service privé

Rédigé le 28 nov. 2026 (phase 3.1, étape 9). **Ce dépôt ne crée aucune ressource et n'engage aucun coût** : chaque création ci-dessous est une décision manuelle, faite dans la console ou la CLI Scaleway par la personne responsable. Les offres et leurs caractéristiques citées viennent de la documentation Scaleway consultée à cette date (sources en fin de page) ; les prix ne sont pas repris ici, ils changent : voir la grille tarifaire.

Rien de ce guide n'a encore été exécuté sur Scaleway : c'est une procédure, pas un compte rendu.

## 1. Architecture cible

```
            Internet
               │  (aucun accès direct à Datacool)
     ┌─────────┴──────────┐
     │  Public Gateway     │  NAT sortant (mises à jour), bastion SSH (IP autorisées)
     └─────────┬──────────┘
   Réseau privé (VPC Private Network)
     ├── Instance Datacool   : Caddy écoute sur l'IP privée seulement ; conteneur Datacool sans sortie
     └── Instance Mission OS (dépôt et déploiement séparés) : appelle Datacool en HTTPS privé
```

- Datacool n'a pas d'IP publique exposée (ou un groupe de sécurité qui refuse toute entrée publique). L'administration passe par le bastion SSH de la Public Gateway, restreint à des IP autorisées.
- Le conteneur Datacool est déjà isolé sans route sortante (réseau Docker `internal`, ADR 0005) ; seul Caddy est publié, sur l'IP privée (`DATACOOL_BIND_ADDRESS`).
- Mission OS (ou toute autre application) consomme Datacool comme un service : jamais de code Datacool embarqué ailleurs.

## 2. Instance

GLiNER demande environ 3,7 Go de mémoire dans le conteneur (mesuré le 28 nov. 2026), plus le système et Caddy : **8 Gio de mémoire au minimum**.

| Type (doc. Scaleway) | Mémoire | Usage conseillé |
|---|---|---|
| POP2-2C-8G | 8 Gio, vCPU dédiés | Production : temps de traitement réguliers |
| PRO2-XXS | 8 Gio, vCPU partagés | Production légère |
| DEV1-L | 8 Gio, vCPU partagés | Essais seulement |

Certains types demandent une validation d'identité ou de paiement du compte avant usage (quotas d'organisation). Architecture : l'image Datacool a été construite et testée en arm64 seulement ; vérifier la construction amd64 sur le type choisi avant toute donnée réelle.

Système : une distribution Linux à jour avec Docker et le plugin Compose.

## 3. Disque de données chiffré

Les valeurs sensibles et les fichiers sont déjà chiffrés par Datacool (AES-256-GCM). Restent en clair dans la base des métadonnées (identifiants, tailles, dates, statuts, catégories : `SECURITY.md`). Pour les protéger aussi :

1. Créer un volume Block Storage séparé pour les données.
2. Le chiffrer au niveau du système avec **LUKS** : la documentation Scaleway est contradictoire sur un chiffrement géré du Block Storage ; LUKS fonctionne dans tous les cas. Les instantanés d'un volume LUKS restent chiffrés.
3. Y placer le volume Docker `datacool-data` (par exemple en montant le volume LUKS sur le dossier des volumes Docker, ou en remplaçant le volume nommé par un montage de ce dossier).
4. Choisir le mode de déverrouillage : saisie manuelle au démarrage (le plus sûr, demande une intervention après chaque redémarrage) ou fichier de clé sur le disque système (redémarrage automatique, protection plus faible). C'est une décision à prendre et à consigner.

## 4. Secrets

- `scripts/generate-server-secrets.sh` crée la clé maîtresse (`deploy/secrets/master_key`, droits 0600) et le jeton d'administration d'amorçage (seule son empreinte va dans `deploy/.env`).
- **Sauvegarder la clé maîtresse hors de Scaleway**, chiffrée (par exemple avec `age` ou GPG, sur un support hors ligne). Sans elle, toutes les sauvegardes sont illisibles ; avec elle seule, rien n'est lisible non plus : clé et sauvegardes doivent rester séparées.
- Scaleway Secret Manager peut conserver une copie de la clé, mais elle serait alors chez le même fournisseur que les données : à n'envisager qu'en connaissance de cause.
- Rotation (ADR 0017), service arrêté. Le secret Docker étant monté en lecture seule, la rotation monte le dossier des secrets en écriture, le temps de l'opération (la nouvelle clé est d'abord écrite dans `master_key.next`, à côté) :

```bash
docker compose -f deploy/docker-compose.yml stop datacool
docker compose -f deploy/docker-compose.yml run --rm \
  -v "$PWD/deploy/secrets:/keys" -e DATACOOL_MASTER_KEY_FILE=/keys/master_key \
  datacool /app/.venv/bin/datacool keys rotate-master
docker compose -f deploy/docker-compose.yml start datacool
```

  Puis sauvegarder immédiatement la nouvelle `deploy/secrets/master_key` hors de Scaleway. La rotation elle-même est testée ; cette procédure Docker ne l'a pas encore été.

## 5. Configuration et démarrage

Dans `deploy/.env`, en plus de ce que génère le script :

```bash
DATACOOL_DOMAIN=datacool.interne            # nom privé, résolu dans le réseau privé
DATACOOL_BIND_ADDRESS=10.0.0.5           # IP de l'Instance sur le réseau privé
```

```bash
docker compose -f deploy/docker-compose.yml up -d --build
# depuis une machine du réseau privé, en faisant confiance à l'autorité de Caddy (voir TLS privé)
curl --cacert root.crt https://datacool.interne/api/v1/health
```

`/api/v1/health` doit indiquer `"ner": {"available": true}`. Sinon Datacool est en mode dégradé et refuse toute transmission et tout export qui en dépendent (ADR 0008, 0012).

**TLS privé.** Caddy émet un certificat de sa propre autorité (`tls internal`). L'application cliente doit faire confiance à cette autorité : exporter son certificat racine (`/data/caddy/pki/authorities/local/root.crt` dans le volume `caddy-data`) et l'ajouter au magasin de confiance de Mission OS. Ne jamais désactiver la vérification TLS côté client.

## 6. Comptes des applications clientes

Un compte par application, avec les seules portées nécessaires (ADR 0011). Pour Mission OS, au plus :

```bash
docker compose -f deploy/docker-compose.yml exec datacool /app/.venv/bin/datacool accounts create mission-os \
  --scope transmit --scope restore --scope registry:write \
  --project <id du projet>   # facultatif, répétable : limite le compte à ces projets
```

- `transmit` : pseudonymiser avant un appel à un LLM externe ;
- `restore` : réidentifier la réponse, côté Mission OS ;
- `registry:write` : pousser ses entités (identifiants externes, ADR 0013).

Ne donner `registry:read` (valeurs en clair du référentiel) ou `audit:read` qu'à un compte qui en a besoin. Un service qui ne fait qu'appeler le LLM n'a besoin que de `transmit`.

**Rotation d'un jeton** : créer un nouveau compte (`mission-os-2026-12`), déployer son jeton côté client, vérifier dans le journal (`GET /api/v1/audit/events?actor=…`) que l'ancien n'est plus utilisé, puis le révoquer (`datacool accounts revoke`). La révocation est immédiate.

## 7. Sauvegardes

```bash
# Archive cohérente, même en fonctionnement ; jamais la clé maîtresse dedans.
docker compose -f deploy/docker-compose.yml exec datacool /app/.venv/bin/datacool backup create /data/backups
docker compose -f deploy/docker-compose.yml exec datacool /app/.venv/bin/datacool backup verify /data/backups/<archive>.tar
```

- `verify` contrôle les empreintes de l'archive, l'intégrité de la base, la chaîne du journal et que la clé maîtresse configurée ouvre les clés de chaque projet.
- Copier les archives hors de l'Instance, par exemple dans un bucket Object Storage avec chiffrement côté serveur (SSE-C, SSE-ONE ou SSE-KMS selon le choix de gestion des clés ; activer le chiffrement **avant** le premier envoi, les objets déjà présents ne sont pas chiffrés rétroactivement).
- Fréquence et durée de conservation : à décider (par exemple quotidienne, 30 jours). Les sauvegardes s'accumulent aussi dans `/data/backups` et à chaque migration (`*.avant-*`) : prévoir leur purge.
- **Tester la restauration** régulièrement sur une Instance jetable : `datacool backup restore <archive>` dans un dossier de données vide, avec la clé maîtresse, puis vérifier `/api/v1/health` et un projet.

## 8. Mises à jour

1. Sauvegarder (section 7) et vérifier.
2. Récupérer la nouvelle version du dépôt, puis `docker compose … up -d --build`.
3. Les migrations s'appliquent au démarrage, avec une copie de la base avant migration (ADR 0009).
4. Retour arrière : image précédente et restauration de la sauvegarde (pas de migration descendante automatique).

Le contrat d'API (`docs/openapi-v1.json`) indique ce qui change pour les clients ; une rupture ouvre `/api/v2`.

## 9. Surveillance

- `GET /api/v1/health` : état du service et du moteur NER, sans authentification, à interroger depuis le réseau privé.
- Mémoire de l'Instance (le modèle occupe environ 3,7 Go).
- Journal : `GET /api/v1/audit/events` avec un compte `audit:read` ; `GET /api/v1/audit/verify` pour l'intégrité de la chaîne.
- Les journaux applicatifs du conteneur peuvent contenir du texte d'exception (`docs/LIMITATIONS.md`) : ne pas les envoyer vers un service externe de collecte de logs sans filtrage.

## 10. Avant toute donnée réelle

- [ ] Clé maîtresse sauvegardée hors de Scaleway, procédure de récupération écrite.
- [ ] Volume de données chiffré (LUKS), mode de déverrouillage décidé.
- [ ] Aucune exposition publique : vérifier depuis Internet que le port 443 de l'Instance ne répond pas.
- [ ] Bastion limité à des IP connues.
- [ ] Image construite et testée sur l'architecture de l'Instance.
- [ ] Comptes de service créés avec le minimum de portées ; jeton d'amorçage gardé hors ligne.
- [ ] Sauvegarde, copie hors Instance et restauration testées.
- [ ] Benchmark de détection relu (`docs/BENCHMARK.md`) et limites acceptées (`docs/LIMITATIONS.md`).
- [ ] Cadre juridique vérifié : Datacool pseudonymise, il n'anonymise pas et ne garantit pas la conformité RGPD.

## Sources (documentation Scaleway consultée le 28 nov. 2026)

- [Instances datasheet](https://www.scaleway.com/en/docs/instances/reference-content/instances-datasheet/)
- [The right Instance for production purposes](https://www.scaleway.com/en/docs/instances/reference-content/general-purpose/)
- [Organization quotas](https://scaleway.com/en/docs/organizations-and-projects/additional-content/organization-quotas)
- [Virtual Instances pricing](https://www.scaleway.com/en/pricing/virtual-instances/)
- [Public Gateways, concepts](https://www.scaleway.com/en/docs/public-gateways/concepts/)
- [Deploying Instances in a Private Network with a Public Gateway](https://www.scaleway.com/en/docs/tutorials/vpc-public-gateway-autoconfiguration/)
- [SSH after attaching a Private Network with a Public Gateway](https://www.scaleway.com/en/docs/public-gateways/troubleshooting/cant-connect-to-instance-with-pn-gateway/)
- [Security baseline for Scaleway infrastructure](https://www.scaleway.com/en/docs/use-cases/security/security-baseline/)
- [Backup strategies for Scaleway resources](https://www.scaleway.com/en/docs/tutorials/backup-strategies/)
- [Object Storage SSE-C](https://www.scaleway.com/en/docs/object-storage/api-cli/enable-sse-c/), [SSE-KMS](https://www.scaleway.com/en/docs/object-storage/how-to/enable-sse-kms/)
