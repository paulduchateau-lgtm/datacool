# Cloak — CLAUDE.md

Passerelle locale de pseudonymisation réversible de documents. Spécification : `PRODUCT_SPEC.md`. Décisions UX : `UX_SPEC.md` (maquettes Paper validées le 28 nov. 2026).

## Règles impératives

- Données fictives uniquement (projet Nova Industrie). Aucune donnée réelle dans le dépôt, les tests ou un outil externe.
- Aucun appel réseau sortant à l'exécution, aucune télémétrie, aucune police ou ressource distante.
- Jamais de cryptographie maison : `cryptography` (AES-GCM, HMAC). Toute nouvelle valeur sensible passe par `Vault.seal` ; tout nouveau fichier par `BlobStore`.
- Le journal (`audit.record`) n'accepte que des identifiants, nombres et codes. Ne pas contourner la liste blanche.
- Les erreurs de tâche portent un code stable, jamais le texte d'une exception.
- Ne pas déclarer une fonctionnalité terminée si elle repose sur un mock ou des données simulées. Ne pas inventer de résultat de benchmark.
- Ne jamais présenter Cloak comme garantissant la conformité RGPD ; ne jamais afficher « Document 100 % sécurisé ».
- Ne pas créer de ressources Scaleway ni engager de coûts sans autorisation.
- Ne pas développer les intégrations (MCP, navigateur, Finder) avant la phase prévue.

## Commandes

```bash
cd backend && uv sync --all-groups      # installation
uv run pytest                           # tests (réseau sortant bloqué)
uv run cloak demo generate ../demo/out  # corpus fictif
```

## Structure

`backend/cloak/<module>/` : un module par responsabilité (voir `ARCHITECTURE.md`). Fichiers courts, commentaires en anglais pour la technique, en français pour le domaine. Textes destinés à l'utilisateur en français.

## Avant de modifier

Lire l'ADR concerné dans `docs/adr/`. Toute décision structurante ajoute un ADR.
