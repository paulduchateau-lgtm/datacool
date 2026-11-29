# Roadmap

| Phase | Contenu | État |
|---|---|---|
| 1. Product design | Directions, design system, maquettes, revue UX (Paper) | validée le 28 nov. 2026 |
| 2. Fondations techniques | Architecture, modèle de données, projets, stockage chiffré, tâches, installation Mac et Docker, projet de démonstration | livrée le 28 nov. 2026 (voir limites) |
| 3. MVP documentaire | Extraction PDF/DOCX/TXT/Markdown, OCR, détection hybride, résolution d'entités, référentiel, jetons, export Markdown/TXT, restauration, frontend du parcours par lot | terminée le 28 nov. 2026, sous réserves (voir ci-dessous) |
| 4. Données structurées | Excel, CSV, JSON, règles par colonne, correspondances inter-fichiers, valeurs fictives, transformations numériques et temporelles | terminée le 28 nov. 2026 (ADR 0016), sous réserves |
| 5. Sécurisation avancée | Contrôles d'export, accès multi-utilisateurs, sauvegardes, rotation des clés, tests de non-divulgation, benchmarks, documentation de sécurité | en cours (28 nov. 2026) |
| 5 bis. Datacool Lite | Moteur TypeScript déterministe compatible Studio (navigateur et Node), pour Mission OS sans nouvelle machine (ADR 0020) | v0.1 le 29 nov. 2026 : moteur, conformité, chiffrement ; NER navigateur et échange avec Studio à faire |
| 5 ter. Extension Chrome | Pseudonymisation des messages envoyés à Claude, ChatGPT et Gemini, relecture et réponses en clair dans un panneau latéral, sur Lite (ADR 0021) | v0.1 le 29 nov. 2026 : texte seulement, détection des noms par GLiNER dans le navigateur (option, 580 Mo), rattachement des variantes (ADR 0022) ; sélecteurs de ChatGPT connecté à vérifier ; fichiers non protégés |
| 6. Évolutions | Serveur MCP, fichiers dans l'extension navigateur, intégration Finder, proxy API LLM, RAG, connecteurs | maquettées, non développées |

## Phase 2 : reste à faire avant de la clore

- Vérifier `scripts/install-mac.sh` et `scripts/start-mac.sh` sur un Mac propre, avec création réelle de la clé dans le trousseau (non testé automatiquement).
- Guide d'installation Scaleway : rédigé, mais aucune ressource Scaleway créée (autorisation requise).

## Phase 3 : bilan au 28 nov. 2026

Fait et testé (59 tests) : extraction PDF natif, scanné et mixte, DOCX, TXT, Markdown, images ; OCR local (Apple Vision, Tesseract) ; détection hybride (règles et validateurs, GLiNER `gliner_multi-v2.1`, heuristiques, dictionnaire alimentable par API, propagation) ; mode dégradé bloquant si GLiNER manque ; référentiel avec suggestions et décisions humaines conservées ; jetons, tranches, suppression des secrets, décalage de dates ; export Markdown/TXT avec contrôle avant export ; restauration texte, Markdown et DOCX versionnée ; interface du parcours par lot. Décisions : ADR 0006, 0007, 0008. Mesures : `docs/BENCHMARK.md`.

Réserves (reportées, pas oubliées) :

- Relecture document par document, comparaison avant/après, édition de la politique et journal à l'écran (« Annuler » fait en 3.1, politique et journal disponibles par API).
- Tests Playwright du parcours (vérifié à la main dans le navigateur).
- Scripts Mac sur un Mac vierge avec la clé dans le trousseau.
- Corpus réservé plus large ; règles anglaises (dates, montants, adresses).

## Phase 3.1 : préparation de l'interopérabilité (terminée le 28 nov. 2026)

Objectif : que Datacool puisse être consommé comme service privé par des applications tierces (Mission OS en premier), sans les intégrer. Audit et justification : `docs/INTEROP_AUDIT.md`. Contrats : `docs/API_CONTRACTS.md`.

1. Migrations Alembic : **fait le 28 nov. 2026** (ADR 0009).
2. API `/api/v1` : erreurs à codes stables, `Idempotency-Key`, OpenAPI comme contrat, tests de contrat : **fait le 28 nov. 2026** (ADR 0010).
3. Comptes de service avec portées et identité du client dans le journal : **fait le 28 nov. 2026** (ADR 0011).
4. Transmissions de texte (sans import de fichier, texte d'origine non conservé, échec fermé) : **fait le 28 nov. 2026** (ADR 0012).
5. Restauration par transmission ou par version : **fait le 28 nov. 2026** (ADR 0012).
6. Identifiants externes sur les entités (upsert idempotent poussé par le client) : **fait le 28 nov. 2026** (ADR 0013).
7. API de politique versionnée : **fait le 28 nov. 2026** (ADR 0014).
8. Journal par API, annulation des décisions : **fait le 28 nov. 2026** (ADR 0015).
9. Déploiement Scaleway documenté (aucune ressource créée sans autorisation) : **fait le 28 nov. 2026** (`docs/DEPLOY_SCALEWAY.md`, commandes `datacool backup`).

L'intégration Mission OS elle-même ne commence qu'après validation, dans le dépôt de Mission OS.

## Phase 4 : bilan au 28 nov. 2026

Fait et testé : connecteurs CSV, XLSX, JSON ; éléments masqués exclus et signalés ; profil et règle par colonne (portée feuille, fichier, projet) ; identité composée Prénom + Nom avec matricule pour les homonymes ; jointures entre fichiers détectées, jointures cassées signalées, groupes ; valeurs fictives cohérentes entre fichiers ; arrondi, facteur, décalage, généralisation ; reconstruction CSV, XLSX propre, JSON ; injection de formules neutralisée ; restauration CSV et JSON ; écran « Données » (grille, règle, jointures). Classeur d'effectifs ajouté au corpus Nova.

Réserves : pas de mesure chiffrée de la détection sur des fichiers structurés réservés (seulement les tests sur le corpus Nova) ; limites listées dans l'ADR 0016.

## Phase 5 : bilan au 29 nov. 2026

Fait et testé :

- rotation de la clé maîtresse et des clés de projet (ADR 0017) ;
- comptes limités à des projets, journaux applicatifs sans contenu, durée maximale d'une tâche, conservation appliquée chaque jour, XML hostile neutralisé, audit des dépendances, non-divulgation vérifiée sur tout le corpus Nova (ADR 0018) ;
- GLiNER dans un processus enfant isolé, chargé à la première détection et arrêté après 15 min sans usage (ADR 0019) ;
- export ONNX et quantification INT8 mesurés par le benchmark : ONNX fp32 donne les mêmes résultats que PyTorch, INT8 est écarté, PyTorch reste le défaut ;
- volumes mesurés (`datacool demo perf`, `docs/BENCHMARK.md`) ; deux coûts quadratiques corrigés sur les gros tableaux, et les identités composées des tableaux propagées au texte libre ;
- licence Apache 2.0.

Réserves :

- Un CSV de 100 000 lignes prend 18 min et 3,3 Go dans le processus principal.
- Le moteur de noms occupe environ 3,8 Go pendant un traitement.
