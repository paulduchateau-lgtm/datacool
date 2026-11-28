"""English held-out set (D), written on 28 Nov. 2026 before the first run of
the NER engine, never used to tune it. All values are invented."""

HOLDOUT_EN: list[tuple[str, list[tuple[str, str]]]] = [
    ("Please forward the draft to Margaret O'Connell at Halberd Capital before Friday.",
     [("PER", "Margaret O'Connell"), ("ORG", "Halberd Capital")]),
    ("Project Kestrel was approved by the board of Norbridge Energy on March 4, 2026.",
     [("PRJ", "Kestrel"), ("ORG", "Norbridge Energy"), ("DATE", "March 4, 2026")]),
    ("Dev Patel and Amara Okafor will meet the auditors from Whitcombe & Reed in Leeds.",
     [("PER", "Dev Patel"), ("PER", "Amara Okafor"), ("ORG", "Whitcombe & Reed"), ("LOC", "Leeds")]),
    ("According to Tomasz, the vendor Brightwell Systems missed the deadline again.",
     [("PER", "Tomasz"), ("ORG", "Brightwell Systems")]),
    ("Contact jlee@corvana.example or call +44 20 7946 0958 about the Orchid migration.",
     [("MAIL", "jlee@corvana.example"), ("TEL", "+44 20 7946 0958"), ("PRJ", "Orchid")]),
    ("Dr. Hiroshi Tanaka reviewed the claim filed by Mrs. Gutierrez with Pinecrest Mutual.",
     [("PER", "Hiroshi Tanaka"), ("PER", "Gutierrez"), ("ORG", "Pinecrest Mutual")]),
    ("The settlement of $1,250,000 was signed by Elena Petrov on behalf of Vantor Holdings.",
     [("MNT", "$1,250,000"), ("PER", "Elena Petrov"), ("ORG", "Vantor Holdings")]),
    ("Codename Driftwood remains confidential; only Sam and the legal team at Arklow LLP know about it.",
     [("PRJ", "Driftwood"), ("PER", "Sam"), ("ORG", "Arklow LLP")]),
    ("Shipments go to 1420 Harbor Street, Oakland, CA 94607, attention Luis Moreno.",
     [("LOC", "1420 Harbor Street, Oakland, CA 94607"), ("PER", "Luis Moreno")]),
    ("Priya and Benjamin Hartley from Quillon Bank flagged the transfer to account GB82WEST12345698765432.",
     [("PER", "Priya"), ("PER", "Benjamin Hartley"), ("ORG", "Quillon Bank"), ("REF", "GB82WEST12345698765432")]),
]
