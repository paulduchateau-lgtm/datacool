# Plan de tests

Backend : Pytest (`cd backend && uv run pytest`). Parcours utilisateur : Playwright, à écrire (parcours vérifié à la main le 28 nov.).

Tous les tests tournent avec les connexions sortantes et la résolution DNS bloquées (`tests/conftest.py`). Un moteur NER factice (déclaré, ne détecte rien) est injecté par défaut ; les tests marqués `real_ner` utilisent le vrai chemin (modèle dans `DATACOOL_TEST_MODELS_DIR`).

## Couverts — 141 tests (29 nov. 2026)

| Fichier | Couvre |
|---|---|
| `test_crypto_vault.py` | Chiffrement, altération, données associées, empreintes à clé, enveloppe et effacement des clés, mauvaise clé maîtresse |
| `test_projects_documents.py` | Création et liste de projets, absence de clair sur le disque, import chiffré, identification par contenu, archives piégées, doublons, isolement des projets, suppression, limite de taille |
| `test_audit_security.py` | Liste blanche du journal, chaîne et altération, droits des fichiers, DNS rebinding, en-têtes, mode Mac, jeton en mode serveur, télémétrie, réseau bloqué |
| `test_jobs.py` | Tâche `vault.verify` avec flux SSE, fichier altéré détecté, annulation, reprise après interruption, récupération au démarrage, erreurs sans texte |
| `test_pipeline.py` | Dictionnaire alimenté par API, rattachement réutilisé à l'import suivant, même pseudonyme dans plusieurs fichiers, secrets supprimés, tranches de montants, correspondances absentes de l'export, forme partielle distincte avec suggestion, rattachement conservé et ancien export restaurable, jetons inconnus/altérés/d'un autre projet signalés, projets isolés, homonymes séparés |
| `test_nova_corpus.py` | PDF mixte (page native et page scannée), corpus Nova complet avec OCR : PDF scanné traité, formats de phase 4 retenus, métadonnées et images signalées, homonyme « M. Dupont » non fusionné, aucun nom connu dans l'export ; sans OCR, page scannée bloquante et fichiers prêts exportés quand même |
| `test_export_security.py` | Contrôle avant export bloquant, fichier retenu sans bloquer les autres, CSRF, dossier d'export borné, décalage de dates et restauration, restauration DOCX, journal et fichiers sans valeur en clair |
| `test_ner.py` | Mode dégradé bloquant sans modèle, fenêtres avec chevauchement et positions, fusion des doublons, GLiNER réel hors ligne (si installé) |
| `test_ner_process.py` | Processus NER enfant avec un faux moteur (ADR 0019) : déchargement après inactivité et rechargement, requêtes simultanées servies par un seul processus, processus tué en pleine détection (503 sans texte, puis reprise), jamais déchargé avec 0 ni pendant un job, health sans chargement, échec de chargement signalé, isolement (pas de réseau, aucune variable `DATACOOL_*`) |
| `test_ner_process_real.py` | GLiNER réel : mémoire du parent et de l'enfant avant, pendant et après le déchargement, temps de rechargement (mesures dans l'ADR 0019) |
| `test_suggest_index.py` | Suggestions de rapprochement indexées : mêmes candidats, même ordre que la comparaison de toutes les paires |
| `test_term_lookup.py` | Recherche des valeurs connues par dictionnaire : mêmes correspondances qu'une expression par terme (accents, casse, espaces, ponctuation) ; 200 000 termes restent rapides |
| `test_rotation.py` | Registre des champs chiffrés complet ; rotation de la clé maîtresse ; reprise d'une rotation interrompue ; rotation de la clé d'un projet (valeurs, fichiers, restauration) ; refus avec une clé d'environnement |
| `test_hardening.py` | Journaux sans message d'exception ; durée maximale des tâches ; conservation appliquée ; XML hostile (entités externes, expansion) ; fichiers temporaires nettoyés |
| `test_non_disclosure.py` | Corpus Nova complet, GLiNER et OCR réels : aucune des 53 valeurs sensibles connues dans les exports ni leurs noms |
| `test_structured.py` | Jointures préservées sur trois fichiers, reconstruction propre, formule neutralisée, secret supprimé ; homonymes séparés par matricule ; valeurs fictives partagées par un groupe et restaurées ; arrondi et généralisation avec types conservés ; règles invalides refusées ; portée projet ; restauration JSON ; clé JSON bloquante |
| `test_backup.py` | Archive 0600 sans clé maîtresse ni valeur en clair, vérification complète, mauvaise clé détectée, archive altérée refusée, restauration dans un dossier vide puis démarrage |
| `test_undo_audit.py` | Annulation d'un rattachement, d'une suggestion rejetée, d'une exclusion de document, d'une séparation ; journal par API paginé, filtré, sans valeur, chaîné ; portée `audit:read` |
| `test_policy.py` | Changement versionné appliqué aux exports et transmissions, historique, refus motivés, catégorie laissée en clair signalée, étiquettes métier et re-détection, portée `policy:write` |
| `test_external.py` | Entités poussées : idempotence, détection de valeurs et d'alias jamais vus, pseudonyme conservé si déjà connu, homonymes séparés, renommage versionné, conflits, détachement, chiffrement, visibilité par client |
| `test_transmissions.py` | Texte pseudonymisé sans stockage, mêmes jetons entre conversations et documents, restauration par transmission et par version, échec fermé (moteur absent, contrôle bloquant), limites et contexte, idempotence |
| `test_accounts.py` | Portée déclarée pour chaque route, portées appliquées, révocation, jetons non stockés, noms et portées validés, acteur dans le journal (requêtes et tâches), acteur local en mode Mac |
| `test_api_v1.py` | Contrat OpenAPI figé, routes toutes versionnées, enveloppe d'erreur et codes, aucune valeur renvoyée dans les erreurs de validation, idempotence (création, envoi de fichier, export, conflit, clé invalide), réponses conservées chiffrées, restauration jamais conservée |
| `test_migrations.py` | Base neuve au niveau attendu et sans écart avec les modèles, base ancienne adoptée avec ses données, schéma inconnu refusé, sauvegarde 0600 complète, double démarrage sans migration ni sauvegarde |
| `test_demo.py` | Corpus Nova Industrie importable sans rejet, pièges présents (feuille masquée, commentaire, identifiants partagés, formule, scan sans texte) |

## À couvrir (spécification, section 12)

Phase 3 (reporté) : parcours Playwright. Phase 3.1 : terminée. Restent hors 3.1 : parcours Playwright, essai réel sur Scaleway.

Phase 4 : couverte par `test_structured.py` ; pas de jeu réservé de fichiers structurés.

Phase 5 : non-divulgation des valeurs connues, métadonnées retirées, correspondances absentes des archives, fichiers temporaires nettoyés, accès non autorisés, documents malveillants, contenus distants embarqués, benchmark de performance. Mesures de détection : `docs/BENCHMARK.md` (`datacool demo benchmark`).
