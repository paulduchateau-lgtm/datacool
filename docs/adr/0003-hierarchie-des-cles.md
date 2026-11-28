# ADR 0003 — Hiérarchie des clés et effacement cryptographique

Statut : accepté (phase 2)

## Décision

```
clé maîtresse (256 bits)
├── chiffre les métadonnées de projet (nom, description)
└── enveloppe, pour chaque projet :
    ├── clé de données  → valeurs et fichiers du projet
    └── clé de recherche → empreintes HMAC
```

- Mac : clé maîtresse dans le trousseau macOS (service `fr.datacool.app`), créée au premier démarrage.
- Serveur : fichier monté comme secret Docker, droits 0600 exigés au démarrage.
- Les clés de projet sont enveloppées en AES-GCM sous la clé maîtresse, avec un numéro de version (préparation de la rotation).
- Supprimer un projet supprime ses clés enveloppées : les copies résiduelles de ses chiffrés deviennent illisibles.
- Deux projets ont des clés différentes : pas de pseudonymes ni d'empreintes partagés.

## Reste à faire

- Rotation des clés (le format le prévoit, pas encore la procédure) : phase 5.
- Sauvegarde chiffrée de la clé maîtresse et procédure de restauration : phase 5. Sans la clé, les données sont perdues.
