# Sécurité

État au 28 nov. 2026 (phase 5). Modèle de menace : `THREAT_MODEL.md`. Chaque mesure indique si elle est vérifiée par un test.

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
| Protection CSRF de l'API locale : en-tête `X-Datacool-Request` obligatoire et origine vérifiée pour toute écriture | `test_cross_site_write_is_refused` |
| Export reconstruit depuis les fragments : métadonnées, commentaires, images, macros jamais recopiés | `test_nova_corpus_end_to_end` |
| Contrôle avant export : valeur protégée ou identifiant validé restant → fichier retenu, les autres partent | `test_control_blocks_known_values_and_validated_identifiers`, `test_blocked_document_goes_to_exception_others_export` |
| Secrets d'authentification supprimés sans correspondance | `test_export_replaces_values_consistently_and_deletes_secrets` |
| Correspondances absentes des archives exportées | `test_mappings_never_in_export` |
| Aucune valeur du document dans le journal ni en clair dans les fichiers de données (base, WAL, fichiers chiffrés) | `test_audit_log_holds_no_document_values` |
| Restauration : aucun jeton inconnu, altéré ou d'un autre projet n'est résolu en silence | `test_restoration_reports_unknown_altered_and_ranges` |
| Export vers un dossier limité à `~/Datacool/Exports` (mode Mac) | `test_export_to_folder_stays_under_export_root` |
| Interface servie localement : polices embarquées, aucune ressource distante | vérifié sur le bundle le 28 nov. |
| Modèle NER : révision épinglée, safetensors uniquement (pickle converti avec `weights_only=True`), hub forcé hors ligne au chargement | `test_real_gliner_detects_unknown_names_offline` (réseau bloqué) ; vérifié dans l'image Docker sans réseau |
| Processus NER isolé (ADR 0019) : `spawn` sans mémoire héritée, aucune variable `DATACOOL_*` (dont la clé maîtresse), connexions sortantes refusées, hub hors ligne ; mort du processus = échec fermé avec code stable | `test_child_is_isolated`, `test_child_killed_mid_detection_fails_closed_then_recovers` |
| Mode dégradé : sans le moteur exigé, documents en exception, aucune action « accepter », export refusé | `test_missing_model_blocks_documents_and_export` |
| Motifs structurels (e-mail, téléphone, clés) prioritaires sur le modèle | benchmark jeu A ; `consolidate.py` |
| Comptes de service à portées, route par route, échec fermé ; jetons stockés en SHA-256 seulement ; révocation | `test_scopes_are_enforced_per_route`, `test_every_route_declares_its_scope`, `test_revoked_token_is_refused_and_tokens_are_not_stored` |
| Acteur inscrit dans le journal, y compris dans les tâches | `test_audit_log_records_the_acting_client_including_jobs` |
| Transmissions : aucun texte conservé ; échec fermé (moteur indisponible, contrôle bloquant), aucun texte renvoyé en cas de refus ; réponse sans valeur d'origine | `test_text_is_pseudonymised_without_storing_it`, `test_engine_unavailable_fails_closed`, `test_blocking_check_refuses_without_returning_text` |
| Identifiants externes chiffrés ; un client ne voit que ses propres identifiants ; homonymes jamais fusionnés ; alias en conflit refusés | `test_conflicts_detach_and_encryption`, `test_clients_only_see_their_own_identifiers`, `test_homonyms_are_never_merged` |
| Politique versionnée avec instantanés ; affaiblissement (catégorie laissée en clair) signalé et journalisé ; modification réservée à `policy:write` | `test_versioned_change_applies_to_exports_and_transmissions`, `test_leaving_a_category_in_clear_is_reported`, `test_changing_the_policy_needs_policy_write` |
| Journal lisible par API avec la portée `audit:read`, sans valeur, chaînage vérifiable par segment | `test_audit_log_by_api_has_no_values_and_a_consistent_chain`, `test_audit_read_scope` |
| Sauvegardes sans la clé maîtresse, empreintes par fichier, vérification (intégrité, chaîne du journal, clé maîtresse), restauration dans un dossier vide seulement | `test_backup.py` |
| Écoute de Caddy limitable au réseau privé (`DATACOOL_BIND_ADDRESS`) | vérifié par `docker compose config` le 28 nov. |
| Données structurées : éléments masqués, commentaires, propriétés jamais exportés ; injection de formules neutralisée (CSV préfixé, XLSX en texte) ; clé JSON suspecte bloquante ; en-têtes chiffrés ; comparaison de jointures par empreintes à clé | `test_structured.py` |
| Rotation de la clé maîtresse (deux temps, reprise après interruption) et de la clé de données d'un projet ; registre des champs chiffrés vérifié | `test_rotation.py` (ADR 0017) |
| Comptes de service limités à des projets (autres projets, tâches et journal invisibles) | `test_account_limited_to_one_project_sees_nothing_else` |
| Journaux applicatifs : exceptions sans message, même déjà formatées ailleurs | `test_logged_exceptions_never_carry_their_message` |
| Durée maximale des tâches ; conservation par projet appliquée ; fichiers temporaires nettoyés | `test_hardening.py` |
| XML hostile (entité externe, expansion d'entités) sans lecture de fichier ni requête réseau | `test_hostile_office_files_do_not_read_files_reach_the_network_or_explode` |
| Non-divulgation : aucune valeur sensible connue du corpus Nova dans les exports (GLiNER et OCR réels) | `test_non_disclosure.py` |
| Audit des dépendances (pip-audit, npm audit) | `scripts/audit-dependencies.sh` ; aucune vulnérabilité connue le 28 nov. 2026 |
| Erreurs d'API sans écho des valeurs envoyées ni texte d'exception | `test_validation_errors_never_echo_submitted_values` |
| Réponses conservées pour l'idempotence chiffrées sous la clé maîtresse, 24 h ; restauration jamais conservée | `test_stored_responses_are_encrypted_and_restore_is_not_stored` |
| Erreurs de tâche réduites à un code, sans texte d'exception en base | `test_job_errors_never_store_exception_text` (le texte reste dans les journaux applicatifs locaux : à filtrer en phase 5) |

## Ce qui reste en clair dans la base

Identifiants techniques, types MIME, tailles, statuts, dates, catégories d'entités (PER, ORG…), positions des occurrences dans le texte, pseudonymes (aléatoires), codes de contrôle, journal d'activité (actions et identifiants). Ces métadonnées révèlent l'activité, pas le contenu.

## Non fait (à ne pas considérer comme acquis)

- Sauvegarde de la clé maîtresse : procédure manuelle, hors de Datacool.
- Pas de comptes utilisateurs nominatifs : les comptes de service identifient des applications, pas des personnes.
- Chiffrement du volume Docker : recommandé (LUKS) mais non fourni.
- Détection mesurée sur de petits jeux fictifs (`docs/BENCHMARK.md`) : le contrôle avant export ne rattrape pas un nom jamais détecté.
- Les valeurs du référentiel sont servies en clair à l'interface locale (écrans Entités et Restauration), avec `Cache-Control: no-store`.
- Le trousseau macOS n'est pas couvert par les tests automatisés (les tests utilisent une clé d'environnement réservée aux tests).

## Limites de principe

La pseudonymisation réversible n'est pas une anonymisation. Les données conservées peuvent rester identifiantes par leur contexte. Datacool ne garantit pas la conformité RGPD : autorisations de traitement, obligations contractuelles et règles de transfert restent applicables.

## Signaler une vulnérabilité

Contacter le mainteneur du dépôt directement, sans ouvrir de ticket public.
