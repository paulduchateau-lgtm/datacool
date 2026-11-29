# ADR 0018 — Durcissement (phase 5)

Statut : accepté (28 nov. 2026)

## Décisions

- **Comptes limités à des projets** (`project_ids`) : hors de sa liste, un projet répond « introuvable » (son existence n'est pas révélée) ; tâches et journal filtrés de même. Un compte limité ne peut pas avoir la portée `admin`.
- **Journaux applicatifs sans contenu** : une exception est journalisée avec son type et sa pile (fichiers, lignes, fonctions), jamais son message, même si un autre gestionnaire l'a déjà formatée. `DATACOOL_LOG_EXCEPTION_DETAILS=true` rétablit les messages pour un diagnostic, explicitement.
- **Durée maximale d'une tâche** (`DATACOOL_MAX_JOB_SECONDS`, 3 600 s par défaut), vérifiée entre deux documents : `time_limit_exceeded`.
- **Conservation** : la durée déclarée par projet est appliquée au démarrage puis chaque jour (et par `retention.apply`). Documents et archives d'export plus anciens sont supprimés avec leurs fichiers ; le référentiel est conservé jusqu'à la suppression du projet, parce qu'il permet de restaurer les réponses aux exports passés.
- **XML hostile** : `defusedxml` installé (openpyxl l'utilise automatiquement) ; python-docx n'interprète pas les entités. Testé : entité externe vers un fichier local et une URL (DOCX), expansion exponentielle d'entités (XLSX).
- **Audit des dépendances** : `scripts/audit-dependencies.sh` (pip-audit, npm audit). Premier passage le 28 nov. 2026 : aucune vulnérabilité connue.
- **Non-divulgation** : test sur tout le corpus Nova, avec GLiNER et l'OCR réels : aucune des 53 valeurs sensibles connues dans les fichiers exportés ni dans leurs noms.
