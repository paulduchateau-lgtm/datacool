# Sécurité

État au 28 nov. 2026 (fin de phase 2). Chaque mesure indique si elle est vérifiée par un test.

## Mesures en place

| Mesure | Vérification |
|---|---|
| AES-256-GCM (`cryptography`), données associées liant chaque chiffré à son contexte | `test_crypto_vault.py` |
| Empreintes HMAC-SHA256 à clé de projet, pas de hash simple | `test_lookup_digest_is_keyed`, `test_projects_are_isolated` |
| Clés de projet enveloppées sous la clé maîtresse ; effacement cryptographique à la suppression | `test_project_keys_wrap_and_shred`, `test_delete_project_shreds_files` |
| Noms de projet, descriptions et noms de fichiers absents en clair du disque | `test_project_metadata_not_stored_in_clear`, `test_upload_stores_document_encrypted` |
| Fichiers et base en 0600, dossiers en 0700 | `test_data_files_are_owner_only` |
| Format identifié par le contenu ; archives piégées et faux Office refusés ; taille plafonnée | `test_mime_comes_from_content_not_client`, `test_fake_office_and_zip_bomb_are_rejected`, `test_upload_size_limit` |
| Journal sans texte libre (liste blanche), chaîné et vérifiable | `test_audit_refuses_free_text`, `test_audit_never_contains_filenames`, `test_audit_chain_detects_tampering` |
| Mode Mac limité à localhost ; protection contre le DNS rebinding | `test_mac_mode_refuses_public_bind`, `test_dns_rebinding_host_is_refused` |
| Mode serveur : jeton obligatoire, comparé en temps constant | `test_server_mode_requires_token` ; vérifié aussi via Caddy le 28 nov. |
| En-têtes : CSP stricte, no-store, nosniff, no-referrer | `test_security_headers` |
| Télémétrie FastAPI désactivée | `test_fastapi_telemetry_disabled_even_if_env_requests_it` |
| Fonctionnement hors ligne : tous les tests tournent sans réseau sortant ni DNS | fixture `no_outbound_network` |
| Conteneur sans route sortante, lecture seule, sans capacités | vérifié manuellement le 28 nov. (pile Compose de test) |
| Erreurs de tâche réduites à un code, sans texte d'exception en base | `test_job_errors_never_store_exception_text` (le texte reste dans les journaux applicatifs locaux : à filtrer en phase 5) |

## Ce qui reste en clair dans la base

Identifiants techniques, types MIME, tailles, statuts, dates, catégories d'entités (PER, ORG…), nombres d'occurrences, journal d'activité (actions et identifiants). Ces métadonnées révèlent l'activité, pas le contenu.

## Non fait (à ne pas considérer comme acquis)

- Rotation des clés et sauvegarde chiffrée de la clé maîtresse (phase 5).
- Gestion des utilisateurs et des rôles en mode serveur : un seul jeton partagé pour l'instant.
- Chiffrement du volume Docker : recommandé (LUKS) mais non fourni.
- Extraction, OCR, détection, transformations, contrôle avant export, restauration : phase 3. Aucune garantie de détection n'existe tant qu'aucun benchmark n'a été mené.
- Le trousseau macOS n'est pas couvert par les tests automatisés (les tests utilisent une clé d'environnement réservée aux tests).

## Limites de principe

La pseudonymisation réversible n'est pas une anonymisation. Les données conservées peuvent rester identifiantes par leur contexte. Cloak ne garantit pas la conformité RGPD : autorisations de traitement, obligations contractuelles et règles de transfert restent applicables.

## Signaler une vulnérabilité

Contacter le mainteneur du dépôt directement, sans ouvrir de ticket public.
