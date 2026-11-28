# Datacool

Passerelle locale de pseudonymisation réversible. Datacool prépare des documents confidentiels pour un usage avec des IA externes en remplaçant les informations sensibles par des jetons cohérents, puis restaure localement les vraies valeurs dans les conclusions.

La pseudonymisation réversible n'est pas une anonymisation, et Datacool ne garantit pas la conformité RGPD.

## État

Phase 3 terminée le 28 nov. 2026, sous réserves : parcours complet (import, OCR, détection avec GLiNER, référentiel, export contrôlé, restauration, interface). Mesures sur des jeux fictifs : `docs/BENCHMARK.md`. Phase 3.1 (interopérabilité) terminée : API v1, comptes de service, transmissions de texte, identifiants externes, politique et journal par API (`docs/INTEROP_AUDIT.md`). Détails : `ROADMAP.md`, `docs/LIMITATIONS.md`.

## Démarrer

```bash
scripts/install-mac.sh && scripts/start-mac.sh     # Mac, interface sur http://127.0.0.1:8765
```

Serveur : `docs/INSTALL_SERVER.md`.

## Tests

```bash
cd backend && uv run pytest
```

Les tests s'exécutent sans accès réseau sortant.

## Documents

| Fichier | Contenu |
|---|---|
| `PRODUCT_SPEC.md` | Spécification produit d'origine |
| `UX_SPEC.md` | Décisions UX, renvoi vers les maquettes Paper |
| `ARCHITECTURE.md` | Modules, modèle de données, API |
| `SECURITY.md` | Mesures et leur vérification |
| `THREAT_MODEL.md` | Modèle de menace |
| `ROADMAP.md` | Phases |
| `TEST_PLAN.md` | Tests couverts et à venir |
| `docs/adr/` | Décisions d'architecture |
| `docs/INSTALL_MAC.md`, `docs/INSTALL_SERVER.md` | Installation |
| `docs/DEPENDENCIES.md` | Dépendances et licences |
| `docs/LIMITATIONS.md` | Limitations connues |
| `docs/BENCHMARK.md` | Mesures de détection |
| `docs/INTEROP_AUDIT.md`, `docs/API_CONTRACTS.md` | Audit d'interopérabilité, contrats d'API |
| `docs/openapi-v1.json` | Contrat OpenAPI de l'API v1 |
| `docs/DEPLOY_SCALEWAY.md` | Déploiement comme service privé sur Scaleway |
| `frontend/` | Interface (React, Vite, Tailwind) |
| `demo/nova/` | Corpus fictif Nova Industrie et ses pièges (`TRAPS.md`) |
