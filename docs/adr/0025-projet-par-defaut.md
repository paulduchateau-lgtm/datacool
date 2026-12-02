# ADR 0025 — Projet par défaut « Mes documents »

Statut : accepté (1er déc. 2026), choix de Paul.

## Contexte

Il fallait créer un projet avant de déposer le moindre fichier. Paul veut que ce soit facultatif. Le projet reste l'unité de cloisonnement : il porte sa clé et son référentiel, et deux projets ne partagent jamais de pseudonymes.

## Décision

- Un projet par défaut, marqué `is_default` (colonne unique, migration 0009), créé au premier dépôt depuis l'accueil, au nom donné par l'interface dans sa langue (« Mes documents »). Route `POST /api/v1/projects/default` : 201 à la création, 200 ensuite, nom ignoré une fois le projet créé.
- L'accueil commence par une zone de dépôt qui envoie les fichiers dans ce projet, les traite et ouvre le lot. La création d'un autre projet reste possible, présentée comme facultative, pour tenir un dossier à part.
- Une même personne garde le même jeton d'un dépôt à l'autre dans « Mes documents ». C'est voulu ; qui veut l'éviter crée un projet à part.
- Le projet par défaut peut être supprimé ; le dépôt suivant en crée un nouveau, avec une nouvelle clé.

## Alternative écartée

Un projet daté par dépôt : chaque dépôt aurait été cloisonné, mais la même personne aurait reçu un jeton différent à chaque fois et la liste des projets se serait allongée sans fin.
