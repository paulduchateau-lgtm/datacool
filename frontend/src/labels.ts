// User-facing wording (French, sentence case, no middle dots).

export const CATEGORY: Record<string, string> = {
  PER: "Personnes", ORG: "Organisations", PRJ: "Projets", MAIL: "E-mails", TEL: "Téléphones",
  REF: "Identifiants", MNT: "Montants", LOC: "Lieux", DATE: "Dates",
};

export const ISSUE: Record<string, string> = {
  page_not_processed: "Page scannée non lue (aucun moteur OCR disponible)",
  ocr_low_confidence: "Zone illisible, exclue de l'export",
  extraction_failed: "Fichier illisible ou endommagé",
  format_not_supported_yet: "Format traité dans une prochaine version (Excel, CSV, JSON)",
  known_value_in_output: "Une valeur protégée est restée en clair",
  residual_identifier: "Un identifiant est resté en clair",
  ner_unavailable: "Détecté sans le moteur de reconnaissance des noms : export bloqué",
  sensitive_json_keys: "Une clé JSON ressemble à un nom ou un identifiant (les clés ne sont pas transformées)",
  rows_not_processed: "Fichier tronqué : des lignes n'ont pas été analysées",
  cells_not_processed: "Fichier tronqué : des cellules n'ont pas été analysées",
};

export const NER_REASON: Record<string, string> = {
  model_not_installed: "le modèle n'est pas installé (datacool models download)",
  ner_dependencies_missing: "les bibliothèques du moteur ne sont pas installées",
  model_load_failed: "le modèle n'a pas pu être chargé",
  ner_disabled: "le moteur est désactivé",
  ner_worker_crashed: "le processus du moteur s'est arrêté pendant l'analyse ; relancez la détection",
  ner_inference_failed: "le moteur n'a pas pu analyser ce texte",
};

export const ACTION: Record<string, string> = {
  exclude_document: "Exclure le fichier",
  accept_without_zone: "Exporter sans cette zone",
  accept_as_is: "Ce n'est pas sensible",
  reprocess: "Relancer la détection",
};

export const NOTE: Record<string, (n: number) => string> = {
  metadata_removed: (n) => `Métadonnées retirées de ${n} fichier${n > 1 ? "s" : ""}`,
  images_excluded: (n) => `Images non analysées, exclues de l'export (${n} fichier${n > 1 ? "s" : ""})`,
  comments_removed: (n) => `Commentaires retirés de ${n} fichier${n > 1 ? "s" : ""}`,
  tracked_changes_removed: (n) => `Suivi des modifications retiré de ${n} fichier${n > 1 ? "s" : ""}`,
  embedded_object_removed: (n) => `Objets intégrés retirés de ${n} fichier${n > 1 ? "s" : ""}`,
  ocr_no_text: (n) => `Aucun texte lu sur ${n} image${n > 1 ? "s" : ""}`,
  hidden_content_removed: (n) => `Feuilles, lignes ou colonnes masquées retirées (${n} fichier${n > 1 ? "s" : ""})`,
  formulas_as_values: (n) => `Formules exportées comme valeurs (${n} fichier${n > 1 ? "s" : ""})`,
  formula_without_value: (n) => `Formules sans valeur calculée, exportées vides (${n} fichier${n > 1 ? "s" : ""})`,
  formula_injection_neutralised: (n) => `Cellules qui seraient exécutées comme formules neutralisées (${n} fichier${n > 1 ? "s" : ""})`,
  external_links_removed: (n) => `Liens externes retirés (${n} fichier${n > 1 ? "s" : ""})`,
  identity_ambiguous: () => "",
  identity_suggestion: () => "",
};

export const RESTORE_ISSUE: Record<string, string> = {
  unknown_token: "Pseudonyme inconnu de ce projet, laissé tel quel",
  altered_token: "Pseudonyme modifié par l'IA, non restauré",
  other_project_token: "Pseudonyme d'un autre projet, non restauré",
  token_after_export: "Pseudonyme créé après cet export, non restauré",
  non_restorable_amount: "Montant en tranche : la valeur exacte ne peut pas être restaurée",
  deleted_value: "Valeur supprimée à l'export : rien à restaurer",
  date_unshifted: "Date recalculée par décalage inverse, à vérifier",
};

export const DOC_STATUS: Record<string, string> = {
  imported: "En attente", processing: "En traitement", detected: "En traitement",
  ready: "Traité automatiquement", exception: "Exception à résoudre", rejected: "Refusé",
};

export const TRANSFORMATION: Record<string, string> = {
  keep: "en clair", token: "jeton", fake: "valeur fictive", range: "tranche", round: "arrondi",
  scale: "facteur", shift: "décalage", generalize: "généralisation", delete: "supprimé",
};

export const STRUCTURED_MIME = ["text/csv", "application/json", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"];
