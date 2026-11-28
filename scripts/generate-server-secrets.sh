#!/usr/bin/env bash
# Génère, pour le mode serveur :
#  - deploy/secrets/master_key : clé maîtresse 256 bits (chmod 600) ;
#  - deploy/.env : empreinte SHA-256 du jeton d'API.
# Le jeton d'API est affiché une seule fois et n'est stocké nulle part.
set -euo pipefail
cd "$(dirname "$0")/../deploy"
umask 077
mkdir -p secrets

if [[ -e secrets/master_key ]]; then
  echo "secrets/master_key existe déjà : refus de l'écraser (les projets deviendraient illisibles)." >&2
  exit 1
fi

openssl rand -hex 32 > secrets/master_key
chmod 600 secrets/master_key

token="$(openssl rand -base64 36 | tr -d '\n/+=')"
digest="$(printf '%s' "$token" | shasum -a 256 | cut -d' ' -f1)"
printf 'DATACOOL_API_TOKEN_SHA256=%s\n' "$digest" > .env

echo "Clé maîtresse : deploy/secrets/master_key (à sauvegarder hors du serveur, chiffrée)."
echo "Sous Linux, donnez-la à l'utilisateur du conteneur : sudo chown 10001 deploy/secrets/master_key"
echo
echo "Jeton d'API (affiché une seule fois) :"
echo "  $token"
