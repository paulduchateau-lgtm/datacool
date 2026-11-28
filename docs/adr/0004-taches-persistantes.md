# ADR 0004 — Tâches persistantes en base, sans courtier

Statut : accepté (phase 2)

## Décision

- Une tâche est une ligne de la table `jobs` et une liste d'étapes nommées.
- Exécution dans un pool de threads du processus (2 par défaut).
- Les étapes terminées sont enregistrées. Au démarrage, une tâche restée « running » passe à « interrupted » ; sa reprise saute les étapes terminées. Les étapes doivent donc être idempotentes.
- Annulation coopérative : vérifiée entre les étapes et dans les étapes longues.
- Progression diffusée en Server-Sent Events (`GET /api/jobs/{id}/events`).
- Une erreur n'enregistre qu'un code stable (`blob_integrity_failed`), jamais le texte de l'exception, qui pourrait citer un document.

## Conséquences

- Pas de Redis ni de Celery.
- L'OCR et la détection, gourmands en CPU, pourront passer à un pool de processus en phase 3 si le GIL limite le débit. À mesurer, pas à supposer.
