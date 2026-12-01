# Datacool — CLAUDE.md

Passerelle locale de pseudonymisation réversible de documents. Spécification : `PRODUCT_SPEC.md`. Décisions UX : `UX_SPEC.md` (maquettes Paper validées le 28 nov. 2026).

## Règles impératives

- Données fictives uniquement (projet Nova Industrie). Aucune donnée réelle dans le dépôt, les tests ou un outil externe.
- Aucun appel réseau sortant à l'exécution, aucune télémétrie, aucune police ou ressource distante. Seule exception : le téléchargement du modèle de détection au clic de l'utilisateur, empreinte vérifiée (extension : ADR 0021 ; application Mac : ADR 0024).
- Jamais de cryptographie maison : `cryptography` (AES-GCM, HMAC). Toute nouvelle valeur sensible passe par `Vault.seal` ; tout nouveau fichier par `BlobStore`.
- Le journal (`audit.record`) n'accepte que des identifiants, nombres et codes. Ne pas contourner la liste blanche.
- Les erreurs de tâche portent un code stable, jamais le texte d'une exception.
- Ne pas déclarer une fonctionnalité terminée si elle repose sur un mock ou des données simulées. Ne pas inventer de résultat de benchmark.
- Ne jamais présenter Datacool comme garantissant la conformité RGPD ; ne jamais afficher « Document 100 % sécurisé ».
- Ne pas créer de ressources Scaleway ni engager de coûts sans autorisation.
- Ne pas développer les intégrations (MCP, Finder, fichiers dans le navigateur) avant la phase prévue. Exception : l'extension Chrome texte, avancée à la demande de Paul (`extension/`, ADR 0021).

## Commandes

```bash
cd backend && uv sync --all-groups --extra ner      # installation (GLiNER compris)
uv run pytest                           # tests (réseau sortant bloqué)
uv run datacool demo generate ../demo/out  # corpus fictif
uv run datacool backup create|verify|restore  # sauvegardes (jamais la clé maîtresse)
uv run datacool accounts create|list|revoke   # comptes de service
```

## Structure

`backend/datacool/<module>/` : un module par responsabilité (voir `ARCHITECTURE.md`). Fichiers courts, commentaires en anglais pour la technique, en français pour le domaine. Textes destinés à l'utilisateur en français.

## Positionnement

Datacool est un produit autonome. Il pourra être consommé comme **service privé** par d'autres applications (Mission OS en premier) : dépôts, cycles et déploiements séparés, jamais de code Datacool embarqué ailleurs. L'application cliente est la source de vérité des entités métier ; Datacool, celle des pseudonymes, correspondances, politiques et du journal. Toute fonction métier doit être accessible par l'API, le frontend n'étant qu'un client. Ne pas commencer d'intégration ni de refonte majeure sans validation : voir `docs/INTEROP_AUDIT.md`, `docs/API_CONTRACTS.md`.

## Détection

- Niveau 2 : GLiNER `gliner_multi-v2.1` (ADR 0008), téléchargé à l'installation (`datacool models download`), hub forcé hors ligne. Safetensors uniquement. Application Mac (ADR 0023) : archive du modèle obtenue au premier lancement, au clic, ou importée (ADR 0024).
- GLiNER tourne dans un processus enfant (`datacool/ner/process.py`, ADR 0019), démarré à la première détection et arrêté après `DATACOOL_NER_IDLE_SECONDS` (900 ; 0 = jamais). Le processus principal n'importe ni `gliner` ni `torch`. L'enfant ne reçoit aucune variable `DATACOOL_*` et n'a pas de réseau. Tests : `tests/fake_ner_worker.py` et le marqueur `ner_process`.
- Jamais de bascule silencieuse : si la politique exige GLiNER et qu'il manque, documents en exception et export refusé.
- Les motifs structurels et validés gardent la priorité sur le modèle (`consolidate.py`).
- Tests : un moteur NER factice est injecté par défaut (`conftest.py`) ; `@pytest.mark.real_ner` pour le vrai chemin. `DATACOOL_TEST_MODELS_DIR` pointe vers les modèles installés.

## Interface

`frontend/` (React, Vite, Tailwind) : `npm run build`, servi par l'API. Développement : `npm run dev` avec `DATACOOL_ALLOWED_ORIGINS='["http://127.0.0.1:5173"]'` côté API. Jetons de couleur repris du fichier Paper.

## Benchmark

`uv run datacool demo benchmark ../demo/nova --model gliner_multi-v2.1`. Les jeux réservés B, C et D (`datacool/demo/holdout*.py`) ont déjà servi à une mesure : ne jamais régler les détecteurs dessus, écrire un nouveau jeu.

## API

Toutes les routes sous `/api/v1`. Toute nouvelle route déclare sa portée dans `datacool/accounts/scopes.py` (sinon réservée à admin, et `test_accounts.py` échoue). Erreurs uniquement par `ApiError("code")` (catalogue `datacool/api/errors.py`), jamais `HTTPException` ni texte d'exception. Toute modification de l'API : `uv run datacool api openapi`, puis relire la différence de `docs/openapi-v1.json` (`test_api_v1.py` échoue sinon). Une évolution incompatible ouvre `/api/v2` (ADR 0010).

## Clés

Toute nouvelle colonne chiffrée s'ajoute au registre de rotation (`datacool/vault/rotation.py`), sinon `test_rotation.py` échoue. Rotations : `datacool keys rotate-master`, `datacool keys rotate-project <id>`, service arrêté (ADR 0017).

## Base de données

Toute modification d'un modèle SQLAlchemy s'accompagne d'une migration : `uv run datacool db revision -m "…"`, puis relire le fichier généré dans `datacool/migrations/versions/`. `test_migrations.py` échoue sinon. Jamais de `create_all` sur une vraie base (ADR 0009).

## Avant de modifier

Lire l'ADR concerné dans `docs/adr/`. Toute décision structurante ajoute un ADR.
