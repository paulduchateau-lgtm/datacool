# ADR 0017 — Rotation des clés

Statut : accepté (phase 5, 28 nov. 2026)

## Décision

- **Clé maîtresse** (`datacool keys rotate-master`) : copie de la base, nouvelle clé enregistrée *à côté* de l'ancienne (fichier `master_key.next` ou compte `master-key-next` du trousseau), re-chiffrement en une transaction (clés de projet ré-enveloppées, noms et descriptions de projet, réponses d'idempotence), puis la nouvelle clé remplace l'ancienne. Si le processus s'arrête après la transaction et avant le remplacement, le démarrage suivant constate que seule la clé « suivante » ouvre la base et la promeut : aucune perte.
- **Clé de données d'un projet** (`datacool keys rotate-project <id>`) : chaque champ chiffré et chaque fichier du projet est re-chiffré sous une nouvelle version de clé ; les fichiers sont écrits sous de nouveaux noms avant la transaction, les anciens supprimés après. L'ancienne version de clé est supprimée dans la même transaction.
- **Registre des champs chiffrés** (`datacool/vault/rotation.py`) : un test échoue si une colonne chiffrée du schéma n'y figure pas, pour qu'une évolution ne laisse jamais un champ hors rotation.
- **La clé de recherche (HMAC) n'est pas tournée** : empreintes, décalage des dates, facteurs et graines des valeurs fictives en dérivent ; la changer modifierait les sorties et casserait la restauration des exports passés. Seule, elle ne permet de lire aucune valeur.
- Rotations par la ligne de commande, **service arrêté** : une tâche en cours pourrait sinon écrire avec une clé supprimée entre-temps.
- Clé fournie par variable d'environnement (tests) : rotation refusée.

## Conséquences

Pas de rotation planifiée automatique : la fréquence est une décision d'exploitation (par exemple annuelle, et immédiatement en cas de soupçon de fuite).
