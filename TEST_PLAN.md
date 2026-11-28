# Plan de tests

Backend : Pytest (`cd backend && uv run pytest`). Parcours utilisateur : Playwright, dès que le frontend existe (phase 3).

Tous les tests tournent avec les connexions sortantes et la résolution DNS bloquées (`tests/conftest.py`).

## Couverts (phase 2) — 34 tests

| Fichier | Couvre |
|---|---|
| `test_crypto_vault.py` | Chiffrement, altération, données associées, empreintes à clé, enveloppe et effacement des clés, mauvaise clé maîtresse |
| `test_projects_documents.py` | Création et liste de projets, absence de clair sur le disque, import chiffré, identification par contenu, archives piégées, doublons, isolement des projets, suppression, limite de taille |
| `test_audit_security.py` | Liste blanche du journal, chaîne et altération, droits des fichiers, DNS rebinding, en-têtes, mode Mac, jeton en mode serveur, télémétrie, réseau bloqué |
| `test_jobs.py` | Tâche `vault.verify` avec flux SSE, fichier altéré détecté, annulation, reprise après interruption, récupération au démarrage, erreurs sans texte |
| `test_demo.py` | Corpus Nova Industrie importable sans rejet, pièges présents (feuille masquée, commentaire, identifiants partagés, formule, scan sans texte) |

## À couvrir (spécification, section 12)

Phase 3 : même pseudonyme dans plusieurs fichiers, homonymes distingués, corrections conservées, PDF scanné traité, documents mixtes, restauration, codes inconnus signalés, ancien export restaurable, fichiers non traités identifiés, export bloqué sur erreur critique.

Phase 4 : relations entre tables, injection de formules neutralisée.

Phase 5 : non-divulgation des valeurs connues, métadonnées retirées, correspondances absentes des archives, fichiers temporaires nettoyés, accès non autorisés, documents malveillants, contenus distants embarqués, benchmarks NLP (précision, rappel, F1 par catégorie) et de performance. Aucun résultat de benchmark ne sera publié avant d'avoir été mesuré.
