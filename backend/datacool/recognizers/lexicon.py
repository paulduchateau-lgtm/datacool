"""Small built-in lexicons for the heuristic recognizers. They are generic
(common first names, organisation nouns), never project data."""

FIRST_NAMES = frozenset("""
Adam Adèle Adrien Agathe Agnès Ahmed Aicha Alain Albert Alexandra Alexandre Alexis Alice Aline Amandine Amélie Anaïs
André Andrée Ange Angélique Anne Annie Antoine Arnaud Arthur Audrey Aurélie Aurélien Axel Baptiste Benjamin Benoît
Bernard Bertrand Brigitte Bruno Camille Carine Caroline Catherine Cécile Céline Chantal Charles Charlotte Chloé
Christian Christiane Christine Christophe Claire Claude Clément Colette Corinne Cyril Damien Daniel Danielle David
Delphine Denis Denise Didier Dominique Dylan Éric Eric Élise Élodie Emma Emmanuel Emmanuelle Enzo Estelle Étienne
Eva Fabien Fabienne Fabrice Fanny Farid Fatima Florence Florian Francis Franck François Françoise Frédéric Gabriel
Gaëlle Geneviève Georges Gérard Gilbert Gilles Ginette Guillaume Guy Hélène Henri Hervé Hugo Hugues Inès Ines Isabelle
Jacqueline Jacques Jean Jeanne Jérémy Jérôme Joël Jonathan Joseph Josette Julie Julien Juliette Justine Karim Karine
Kevin Laetitia Laura Laurence Laurent Léa Léo Léon Lionel Louis Louise Luc Lucas Lucie Lucien Ludovic Madeleine Manon
Marc Marcel Margaux Marguerite Marie Marine Marion Martine Mathieu Mathilde Matthieu Maxime Mélanie Michel Michèle
Mickaël Mohamed Monique Morgane Muriel Nadia Nadine Nathalie Nathan Nicolas Nicole Noémie Océane Olivier Pascal
Pascale Patrice Patricia Patrick Paul Paulette Philippe Pierre Quentin Rachid Raphaël Raymond Rémi Renée René Richard
Robert Roger Romain Sabine Samuel Sandrine Sarah Sébastien Serge Simone Sophie Stéphane Stéphanie Suzanne Sylvain
Sylvie Thierry Thomas Théo Valérie Vanessa Véronique Victor Vincent Virginie Xavier Yann Yannick Yves Yvette Yvonne
Zoé John James Mary Michael William Elizabeth Robert Jennifer Linda Sarah
""".split())

# Capitalised nouns that commonly form organisation names ("Aquitaine Industrie",
# "Transports Lestrac"). Upper-case abbreviations included.
ORG_NOUNS = (
    "Industrie|Industries|Ind\\.|Conseil|Partners|Transports|Atelier|Ateliers|Métallerie|Metallerie|Groupe|Holding|"
    "Consulting|Logistique|Services|Bâtiment|Banque|Assurances|Laboratoires|Technologies|Solutions|Systems|"
    "Distribution|Immobilier|Finance|Capital|Avocats|Associés"
)
LEGAL_FORMS = "SAS|SARL|SA|SASU|EURL|SCI|SNC|SCOP|SCM|SELARL|GIE|GmbH|Ltd|LLC|Inc\\.?"

# Words that start a sentence and are capitalised for that reason only.
SENTENCE_WORDS = frozenset(
    "Le La Les L Un Une Des Du De Au Aux Ce Cet Cette Ces Notre Votre Nos Vos Son Sa Ses Leur Leurs Par Pour Avec "
    "Sans Dans Sur Entre Selon Chez Et Ou Mais Donc Contact Objet Copie Visa Rédigé Préparé Paiement Montant".split()
)
