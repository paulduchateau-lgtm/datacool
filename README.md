# Cloak

Passerelle locale de pseudonymisation réversible. Cloak prépare des documents confidentiels pour un usage avec des IA externes en remplaçant les informations sensibles par des jetons cohérents, puis restaure localement les vraies valeurs dans les conclusions.

La pseudonymisation réversible n'est pas une anonymisation, et Cloak ne garantit pas la conformité RGPD.

## État

Phase 2 (fondations techniques) livrée le 28 nov. 2026 : API, stockage chiffré, projets, import de documents, tâches persistantes, journal, installation Mac et Docker, corpus de démonstration fictif. L'analyse des documents (extraction, OCR, détection, export, restauration) commence en phase 3. Détails : `ROADMAP.md`, `docs/LIMITATIONS.md`.

## Démarrer

```bash
scripts/install-mac.sh && scripts/start-mac.sh     # Mac, http://127.0.0.1:8765/api/docs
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
| `demo/nova/` | Corpus fictif Nova Industrie et ses pièges (`TRAPS.md`) |
