# Installation sur Mac

Prérequis : macOS sur Apple Silicon, [uv](https://docs.astral.sh/uv/) (`brew install uv`). Une connexion Internet est nécessaire pour l'installation seulement.

```bash
scripts/install-mac.sh
scripts/start-mac.sh
```

L'API écoute sur `http://127.0.0.1:8765` (documentation : `/api/docs`). Elle refuse toute autre adresse.

## Clé maîtresse

Au premier démarrage, Cloak crée une clé de 256 bits dans le trousseau macOS (service `fr.cloak.app`, compte `master-key`). Elle ne quitte pas le trousseau.

Sans cette clé, les projets sont illisibles. La procédure de sauvegarde chiffrée de la clé arrive en phase 5 ; d'ici là, ne stockez pas de données de travail réelles dans Cloak.

## Données

`~/Library/Application Support/Cloak/` : base SQLite (valeurs chiffrées), fichiers chiffrés, temporaires. Droits réservés à l'utilisateur.

## Projet de démonstration

```bash
cd backend
uv run cloak demo generate ../demo/nova
uv run cloak demo load ../demo/nova
```

En phase 2, les fichiers sont importés et chiffrés ; ils ne sont pas encore analysés.

## Vérifié / non vérifié

Les tests automatisés couvrent l'API avec une clé de test. Le passage par le trousseau et les deux scripts n'ont pas encore été vérifiés sur un Mac vierge.
