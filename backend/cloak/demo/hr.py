"""Fictional HR workbook (structured data demo, phase 4). All invented."""

from datetime import date
from pathlib import Path

# (matricule, nom, prénom, service, salaire brut, entrée, responsable)
STAFF = [
    ("NV-0412", "Dupont", "Jean", "Direction", 98400, date(2014, 3, 3), None),
    ("NV-0418", "Dupont", "Marc", "Maintenance", 41200, date(2019, 9, 2), "J. Dupont"),
    ("NV-0431", "Moreau", "Claire", "Finance", 62750, date(2017, 1, 9), "J. Dupont"),
    ("NV-0457", "Benali", "Karim", "Production", 38900, date(2020, 6, 15), "M. Dupont"),
    ("NV-0462", "Rousseau", "Inès", "Qualité", 44100, date(2018, 11, 5), "C. Moreau"),
    ("NV-0478", "Garnier", "Paul", "Production", 36300, date(2022, 2, 1), "M. Dupont"),
    ("NV-0490", "Morel", "Sophie", "RH", 51600, date(2016, 4, 4), "J. Dupont"),
    ("NV-0503", "Faure", "Hugo", "Logistique", 35800, date(2021, 10, 11), "K. Benali"),
    # Homonym: another Jean Dupont, another employee number. Never the same person.
    ("NV-0599", "Dupont", "Jean", "Achats", 39950, date(2023, 5, 22), "C. Moreau"),
]


def staff_xlsx(path: Path) -> None:
    from openpyxl import Workbook

    wb = Workbook()
    wb.properties.creator = "Service RH"  # trap: metadata
    ws = wb.active
    ws.title = "Effectifs"
    ws.append(["Matricule", "Nom", "Prénom", "Email", "Service", "Salaire brut", "Entrée", "Responsable",
               "Notes RH"])
    for m, nom, prenom, service, salaire, entree, resp in STAFF:
        email = f"{prenom[0].lower()}.{nom.lower()}{'2' if m == 'NV-0599' else ''}@nova-ind.example"
        notes = "Rupture conventionnelle en discussion" if m == "NV-0490" else None
        ws.append([m, nom, prenom, email, service, salaire, entree, resp, notes])
    ws.column_dimensions["I"].hidden = True  # trap: hidden column with sensitive notes
    wb.save(path)
