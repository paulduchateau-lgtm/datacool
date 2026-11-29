# Installation sur Mac

Prérequis : macOS sur Apple Silicon, [uv](https://docs.astral.sh/uv/) et Node.js (`brew install uv node`). Une connexion Internet est nécessaire pour l'installation seulement (dont le modèle GLiNER, environ 1,2 Go). Prévoir 8 Go de mémoire.

```bash
scripts/install-mac.sh
scripts/start-mac.sh
```

L'interface et l'API sont sur `http://127.0.0.1:8765` (documentation de l'API : `/api/v1/docs`). Datacool refuse toute autre adresse. L'OCR utilise le moteur Apple Vision du système : le premier document scanné prend environ 30 s (chargement du modèle).

## Mémoire

Le modèle GLiNER occupe environ 2,6 Go quand il est chargé. Il ne l'est qu'à la première détection, dans un processus à part, et s'arrête après 15 minutes sans usage : la mémoire est alors rendue au système. La détection suivante attend environ 10 s le temps du rechargement. Réglage : `DATACOOL_NER_IDLE_SECONDS` (en secondes, `0` pour le garder chargé en permanence). Détails : ADR 0019.

## Clé maîtresse

Au premier démarrage, Datacool crée une clé de 256 bits dans le trousseau macOS (service `fr.datacool.app`, compte `master-key`). Elle ne quitte pas le trousseau.

Sans cette clé, les projets sont illisibles. La procédure de sauvegarde chiffrée de la clé arrive en phase 5 ; d'ici là, ne stockez pas de données de travail réelles dans Datacool.

## Données

`~/Library/Application Support/Datacool/` : base SQLite (valeurs chiffrées), fichiers chiffrés, temporaires. Droits réservés à l'utilisateur.

## Projet de démonstration

```bash
cd backend
uv run datacool demo generate ../demo/nova
uv run datacool demo load ../demo/nova
```

Puis ouvrir le projet dans l'interface et lancer le traitement. Exports : `~/Datacool/Exports/`.

## Vérifié / non vérifié

Les tests automatisés couvrent l'API avec une clé de test. Le passage par le trousseau et les deux scripts n'ont pas encore été vérifiés sur un Mac vierge.
