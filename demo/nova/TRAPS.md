# Pièges volontaires du corpus Nova Industrie (fictif)

| Fichier | Pièges |
|---|---|
| 01 Contrat | IBAN et SIREN à clé valide, auteur dans les métadonnées, variante « Aquitaine Industrie SAS » |
| 02 CR comité | « M. Dupont » ambigu (Jean ou Marc), « J. Dupont », « C. Moreau », « opération H » pour Horizon, auteur et commentaire dans les métadonnées |
| 03 CRM | Feuille masquée « Notes_internes », commentaire de cellule, créateur dans les propriétés, `customer_id` partagé avec 04 et 08 |
| 04 Factures | `client_ref` = `customer_id` du CRM, variante sans accent « Metallerie Garonne », charge d'injection de formule `=HYPERLINK(...)` |
| 05 Organigramme | Noms dans une image : texte non natif |
| 06 Scan bail | PDF image sans couche texte, bruit et rotation, signature manuscrite, zone illisible, « C. Moreau » |
| 07 Rapport | « AQUITAINE IND. », information indirectement identifiante (seul site, effectif), montant écrit en lettres |
| 08 Export ERP | « MÉTALLERIE GARONNE SARL », doublon « J. Dupont », clé d'API à supprimer sans trace, `vendor_id` partagé |
| 09 Effectifs | Matricule + Nom + Prénom = une personne ; deux « Jean Dupont » aux matricules différents (homonymes) ; « Responsable » en noms abrégés (« M. Dupont » ambigu) ; salaires ; dates d'entrée ; colonne masquée « Notes RH » ; créateur dans les propriétés |
