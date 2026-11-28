"""Fictional identities for the Nova Industrie demo project.

Everything here is invented. IBANs and SIRENs have valid checksums so the
deterministic validators can be tested, but correspond to no real account
or company. Email domains use the reserved ``.example`` TLD.
"""

PEOPLE = {
    "jean_dupont": {"name": "Jean Dupont", "role": "directeur industriel", "matricule": "NV-0412",
                    "email": "jean.dupont@aquitaine-industrie.example", "tel": "+33 5 56 00 41 12"},
    "marc_dupont": {"name": "Marc Dupont", "role": "responsable maintenance", "matricule": "NV-0418",
                    "email": "marc.dupont@aquitaine-industrie.example", "tel": "+33 5 56 00 41 18"},
    "claire_moreau": {"name": "Claire Moreau", "role": "directrice financière", "matricule": "NV-0431",
                      "email": "c.moreau@aquitaine-industrie.example", "tel": "+33 5 56 00 43 10"},
    "karim_benali": {"name": "Karim Benali", "role": "associé, Arcole Conseil", "matricule": None,
                     "email": "k.benali@arcole-conseil.example", "tel": "+33 6 00 00 27 14"},
    "ines_rousseau": {"name": "Inès Rousseau", "role": "responsable qualité", "matricule": "NV-0462",
                      "email": "i.rousseau@aquitaine-industrie.example", "tel": "+33 5 56 00 46 20"},
}

ORGS = {
    "aquitaine": {"name": "Aquitaine Industrie", "variants": ["Aquitaine Industrie SAS", "AQUITAINE IND.", "la Société"],
                  "siren": "732829320", "iban": "FR7630006000011234567890189"},
    "garonne": {"name": "Métallerie Garonne", "variants": ["Metallerie Garonne", "MÉTALLERIE GARONNE SARL"],
                "siren": "552103848", "iban": "FR8710096000501234567890123"},
    "arcole": {"name": "Arcole Conseil", "variants": ["Arcole Partners", "cabinet Arcole"]},
}

PROJECT = {"name": "Projet Horizon", "variants": ["Horizon", "opération H"]}
SITE = "site de Bègles, ligne 3"
CONTRACT_REF = "AQI-2025-0147"

# Customer ids shared between the CRM export and the supplier invoices,
# to test cross-file join preservation.
CUSTOMERS = [
    ("CLI-1001", "Aquitaine Industrie", "Jean Dupont"),
    ("CLI-1002", "Métallerie Garonne", "Paul Garnier"),
    ("CLI-1003", "Transports Lestrac", "Sophie Morel"),
    ("CLI-1004", "Atelier Berthier", "Hugo Faure"),
]
