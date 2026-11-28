# Roadmap

| Phase | Contenu | État |
|---|---|---|
| 1. Product design | Directions, design system, maquettes, revue UX (Paper) | validée le 28 nov. 2026 |
| 2. Fondations techniques | Architecture, modèle de données, projets, stockage chiffré, tâches, installation Mac et Docker, projet de démonstration | livrée le 28 nov. 2026 (voir limites) |
| 3. MVP documentaire | Extraction PDF/DOCX/TXT/Markdown, OCR, détection hybride, résolution d'entités, référentiel, jetons, export Markdown/TXT, restauration, frontend du parcours par lot | à faire |
| 4. Données structurées | Excel, CSV, JSON, règles par colonne, correspondances inter-fichiers, valeurs fictives, transformations numériques et temporelles | à faire |
| 5. Sécurisation avancée | Contrôles d'export, accès multi-utilisateurs, sauvegardes, rotation des clés, tests de non-divulgation, benchmarks, documentation de sécurité | à faire |
| 6. Évolutions | Serveur MCP, extension navigateur, intégration Finder, proxy API LLM, RAG, connecteurs | maquettées, non développées |

## Phase 2 : reste à faire avant de la clore

- Vérifier `scripts/install-mac.sh` et `scripts/start-mac.sh` sur un Mac propre, avec création réelle de la clé dans le trousseau (non testé automatiquement).
- Guide d'installation Scaleway : rédigé, mais aucune ressource Scaleway créée (autorisation requise).

## Phase 3 : premières décisions à prendre

- Moteur OCR par défaut (RapidOCR ou Tesseract), selon un essai sur le scan de démonstration.
- Docling ou extraction directe (pypdf, python-docx) : licences et poids à comparer. PyMuPDF (AGPL) exclu sauf décision contraire.
- Construction d'un corpus annoté à partir du projet Nova Industrie avant tout réglage de seuil.
