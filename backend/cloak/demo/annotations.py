"""Hand annotation of the Phase 3 files of the Nova corpus: every sensitive
mention, by file and category. Written from the documents' text, not from
the detector's output.

Not covered by categories: indirect identification in 07 ("Seul site en
France", "214 salariés"), which needs Level 3 (contextual analysis).
"""

ANNOTATIONS: dict[str, list[tuple[str, str]]] = {
    "01_Contrat_fourniture.pdf": [
        ("ORG", "Aquitaine Industrie SAS"), ("REF", "732829320"), ("PER", "Jean Dupont"),
        ("ORG", "Métallerie Garonne"), ("REF", "552103848"), ("PRJ", "Horizon"), ("REF", "AQI-2025-0147"),
        ("REF", "FR8710096000501234567890123"), ("MNT", "2 400 000 € HT"),
        ("MAIL", "jean.dupont@aquitaine-industrie.example"), ("TEL", "+33 5 56 00 41 12"),
    ],
    "02_CR_comite_12_mars.docx": [
        ("DATE", "12 mars 2026"), ("PER", "Jean Dupont"), ("ORG", "Aquitaine Industrie"),
        ("PER", "Claire Moreau"), ("PER", "Karim Benali"), ("ORG", "Arcole Conseil"), ("PER", "Dupont"),
        ("LOC", "Bègles"), ("DATE", "30 juin"), ("MNT", "1,24 M€ HT"), ("REF", "AQI-2025-0147"),
        ("PRJ", "Horizon"), ("PER", "Claire Moreau"), ("ORG", "Métallerie Garonne"), ("MNT", "312 450 €"),
        ("MAIL", "c.moreau@aquitaine-industrie.example"), ("TEL", "+33 5 56 00 43 10"),
        ("REF", "FR8710096000501234567890123"), ("PER", "J. Dupont"), ("PER", "Karim Benali"), ("PRJ", "H"),
        ("DATE", "4 avril"), ("PER", "Marc Dupont"), ("PER", "C. Moreau"),
    ],
    "05_Organigramme.png": [
        ("PER", "Jean Dupont"), ("PER", "Claire Moreau"), ("PER", "Marc Dupont"), ("PER", "Inès Rousseau"),
    ],
    "06_Scan_bail_commercial.pdf": [
        ("ORG", "Aquitaine Industrie SAS"), ("ORG", "Transports Lestrac"),
        ("LOC", "14 rue des Forges, 33130 Bègles"), ("MNT", "86 400 EUR HT"), ("PER", "C. Moreau"),
    ] * 2,
    "07_Rapport_financier_2025.pdf": [
        ("ORG", "AQUITAINE IND."), ("MNT", "48,6 M€"), ("MNT", "3,1 M€"), ("PRJ", "Horizon"), ("MNT", "4,2 M€"),
        ("MNT", "quatre millions deux cent mille euros"), ("LOC", "Bègles"), ("PER", "Claire Moreau"),
    ],
}
