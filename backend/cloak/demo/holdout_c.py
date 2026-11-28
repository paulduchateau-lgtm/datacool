"""Second held-out set (C), written on 28 Nov. 2026 before the first run of
the NER engine, never used to tune it. All values are invented.

Configuration fixed before this set was run: model gliner_multi-v2.1,
labels person / organization / project, threshold 0.5.
"""

HOLDOUT_C: list[tuple[str, list[tuple[str, str]]]] = [
    ("Comme convenu avec Aurore Lemaire-Dubreuil, le cabinet Fidal Ouest reprendra le dossier en janvier.",
     [("PER", "Aurore Lemaire-Dubreuil"), ("ORG", "Fidal Ouest"), ("DATE", "janvier")]),
    ("Thibault a relancé Groupama Atlantique au sujet du sinistre ; la réponse de Mme Kerjean est attendue.",
     [("PER", "Thibault"), ("ORG", "Groupama Atlantique"), ("PER", "Kerjean")]),
    ("Le programme Nautilus est piloté par Svetlana Ivanova pour le compte de Marinor Shipping.",
     [("PRJ", "Nautilus"), ("PER", "Svetlana Ivanova"), ("ORG", "Marinor Shipping")]),
    ("D'après Yusuf, la banque Crédit Rhodanien a refusé le prêt relais.",
     [("PER", "Yusuf"), ("ORG", "Crédit Rhodanien")]),
    ("Réunion lundi avec les équipes d'Altimea et de la mairie de Pessac au sujet du chantier Cassiopée.",
     [("ORG", "Altimea"), ("ORG", "mairie de Pessac"), ("PRJ", "Cassiopée")]),
    ("Le salarié, M. Grégoire Vasseur, conteste son licenciement devant le conseil de prud'hommes de Nantes.",
     [("PER", "Grégoire Vasseur"), ("ORG", "conseil de prud'hommes de Nantes")]),
    ("Pour l'opération Bluebird, contacter Hannah Becker chez Lindqvist & Partners à Stockholm.",
     [("PRJ", "Bluebird"), ("PER", "Hannah Becker"), ("ORG", "Lindqvist & Partners"), ("LOC", "Stockholm")]),
    ("La facture de Transalp Logistique a été validée par Noémie et transmise à Bpifrance.",
     [("ORG", "Transalp Logistique"), ("PER", "Noémie"), ("ORG", "Bpifrance")]),
    ("Le Dr Ibrahima Sow a reçu Mme Lefèvre à l'hôpital Pellegrin le 2 mai 2026.",
     [("PER", "Ibrahima Sow"), ("PER", "Lefèvre"), ("ORG", "hôpital Pellegrin"), ("DATE", "2 mai 2026")]),
    ("Les données du projet Hélios restent hébergées chez OVHcloud, selon Rémi Castagné.",
     [("PRJ", "Hélios"), ("ORG", "OVHcloud"), ("PER", "Rémi Castagné")]),
    ("Merci à Chen Wei et à l'équipe de Sopra Steria pour la revue du code.",
     [("PER", "Chen Wei"), ("ORG", "Sopra Steria")]),
    ("Le compte-rendu sera envoyé à Marguerite Delacroix et à Olivier, du syndicat CFDT Métallurgie.",
     [("PER", "Marguerite Delacroix"), ("PER", "Olivier"), ("ORG", "CFDT Métallurgie")]),
]
