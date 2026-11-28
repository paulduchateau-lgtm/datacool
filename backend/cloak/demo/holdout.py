"""Held-out fictional texts, annotated before the first run and never used
to tune the detectors. All names, companies and numbers are invented.

Written on 28 Nov. 2026. Do not edit the recognizers to make this set pass:
add a new held-out set instead, or the measure loses its meaning.
"""

HOLDOUT: list[tuple[str, list[tuple[str, str]]]] = [
    ("Bonjour Siobhan, je te transfère la réponse de Wojciech Kowalczyk sur le litige Delmont.",
     [("PER", "Siobhan"), ("PER", "Wojciech Kowalczyk"), ("ORG", "Delmont")]),
    ("La société Brasserie des Trois Lacs a résilié son bail auprès de Foncière Vauban le 3 février 2025.",
     [("ORG", "Brasserie des Trois Lacs"), ("ORG", "Foncière Vauban"), ("DATE", "3 février 2025")]),
    ("Me Hélène Garcia-Lorca représentera Mme Ngozi Adeyemi lors de l'audience.",
     [("PER", "Hélène Garcia-Lorca"), ("PER", "Ngozi Adeyemi")]),
    ("Écrire à support@lumen-medical.example ou appeler le 06 12 34 56 78 avant vendredi.",
     [("MAIL", "support@lumen-medical.example"), ("TEL", "06 12 34 56 78")]),
    ("Le patient, né le 14/07/1983, est suivi par le docteur Abdelkader Haddad à la clinique Saint-Roch.",
     [("DATE", "14/07/1983"), ("PER", "Abdelkader Haddad"), ("ORG", "clinique Saint-Roch")]),
    ("Numéro de sécurité sociale : 1 83 07 75 116 001 92. Mutuelle : Harmonia Prévoyance.",
     [("REF", "1 83 07 75 116 001 92"), ("ORG", "Harmonia Prévoyance")]),
    ("Le dossier Pelican a été validé par Bertrand et par le comité d'audit de Kerval Énergies.",
     [("PRJ", "Pelican"), ("PER", "Bertrand"), ("ORG", "Kerval Énergies")]),
    ("Virement de 18 750,00 € reçu de VELTIS SARL (TVA FR40303265045) sur le compte FR1420041010050500013M02606.",
     [("MNT", "18 750,00 €"), ("ORG", "VELTIS SARL"), ("REF", "FR40303265045"),
      ("REF", "FR1420041010050500013M02606")]),
    ("Livraison au 27 avenue Jean Jaurès, 69007 Lyon, à l'attention de M. Tran Van Minh.",
     [("LOC", "27 avenue Jean Jaurès, 69007 Lyon"), ("PER", "Tran Van Minh")]),
    ("Le serveur 10.24.3.17 expose la clé AKIAQ3EXAMPLE7KEY2PL ; prévenir Lucie Fontaine.",
     [("REF", "10.24.3.17"), ("REF", "AKIAQ3EXAMPLE7KEY2PL"), ("PER", "Lucie Fontaine")]),
    ("La SCI Les Tilleuls, SIRET 40483304800022, loue l'entrepôt de Saint-Priest à Logidis.",
     [("ORG", "SCI Les Tilleuls"), ("REF", "40483304800022"), ("LOC", "Saint-Priest"), ("ORG", "Logidis")]),
    ("Selon Dr. Okonkwo, l'essai ORION-3 doit reprendre en septembre 2026.",
     [("PER", "Okonkwo"), ("PRJ", "ORION-3"), ("DATE", "septembre 2026")]),
]
