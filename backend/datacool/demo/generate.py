"""Generates the fictional Nova Industrie corpus.

Also writes ``TRAPS.md`` (what each file deliberately contains) and an AI
response *template*: valid pseudonyms only exist once a mapping has been
created (Phase 3), so the template references entities by key and is turned
into a real response with valid, altered and unknown pseudonyms at that point.
"""

from pathlib import Path

from datacool.demo import hr, office, visual

FILES = [
    ("01_Contrat_fourniture.pdf", visual.contract_pdf),
    ("02_CR_comite_12_mars.docx", office.meeting_docx),
    ("03_Export_CRM.xlsx", office.crm_xlsx),
    ("04_Factures_fournisseurs.csv", office.invoices_csv),
    ("05_Organigramme.png", visual.org_chart_png),
    ("06_Scan_bail_commercial.pdf", visual.scanned_lease_pdf),
    ("07_Rapport_financier_2025.pdf", visual.financial_report_pdf),
    ("08_Export_ERP_fournisseurs.json", office.erp_json),
    ("09_Effectifs_site.xlsx", hr.staff_xlsx),
]

TRAPS = """# Pièges volontaires du corpus Nova Industrie (fictif)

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
"""

AI_RESPONSE_TEMPLATE = """# Réponse d'IA fictive (gabarit)

Les marqueurs {{ref:...}} deviennent des jetons valides une fois le référentiel créé (Phase 3).

{{ref:aquitaine}} devrait prioriser le déploiement du {{ref:horizon}} sous la responsabilité de {{ref:jean_dupont}}.
Le fournisseur {{ref:garonne}} présente un risque de dépendance.
{{altered:claire_moreau}} doit valider le budget.   <- jeton altéré par le LLM (casse, troncature)
{{unknown:PER}} pourrait reprendre le suivi.          <- jeton inconnu, inventé par le LLM
Les engagements restent dans la tranche {{range:MNT}}. <- non restaurable
"""


def generate(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, writer in FILES:
        path = out / name
        writer(path)
        written.append(path)
    for name, content in (("TRAPS.md", TRAPS), ("reponse_ia.template.md", AI_RESPONSE_TEMPLATE)):
        (out / name).write_text(content, encoding="utf-8")
        written.append(out / name)
    return written
