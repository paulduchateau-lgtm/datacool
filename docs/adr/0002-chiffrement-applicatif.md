# ADR 0002 — Chiffrement applicatif plutôt que SQLCipher

Statut : accepté (phase 2), à réévaluer en phase 5

## Contexte

La spécification demande une base compatible SQLCipher « ou un mécanisme de chiffrement éprouvé », et rappelle que chiffrer la seule base ne suffit pas : documents, fichiers temporaires et résultats d'OCR doivent aussi être protégés.

SQLCipher en Python passe par des liaisons (`sqlcipher3`, `pysqlcipher3`) à compiler contre libsqlcipher, ce qui complique l'installation Mac et l'image multi-architecture.

## Décision

- SQLite standard. Toute valeur sensible est stockée chiffrée par l'application : AES-256-GCM (`cryptography`), avec des données associées qui lient chaque chiffré à son projet, son objet et son champ.
- Les fichiers (originaux, extractions, temporaires) passent par `storage/blobs.py`, chiffrés avec la même clé de projet et nommés par un identifiant aléatoire.
- Les recherches d'égalité utilisent un HMAC-SHA256 avec une clé de recherche propre au projet, jamais un hash simple.
- `PRAGMA secure_delete=ON`, fichiers créés en 0600 (umask 077).

## Conséquences

- Restent en clair dans la base : identifiants techniques, types MIME, tailles, statuts, dates, catégories d'entités, nombres. Ces métadonnées sont listées dans `SECURITY.md`.
- Un attaquant qui copie la base sans la clé maîtresse ne lit ni noms, ni valeurs, ni noms de fichiers.
- SQLCipher reste envisageable en plus (défense en profondeur) si son installation est fiabilisée.
