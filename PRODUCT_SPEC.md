> Note du 28 nov. 2026 : le produit s’appelle désormais **Datacool** (anciennement Cloak). Le brief ci-dessous est conservé tel quel.

<!-- Spécification produit d'origine, fournie par Paul Duchateau. Texte inchangé. Les décisions ultérieures (parcours par lot, statuts, taxonomie) sont dans UX_SPEC.md. -->

# CLOAK — Local-first AI Privacy Gateway

## 1. Ton rôle

Tu agis comme une équipe produit senior composée de :

- Un Product Designer spécialisé dans les logiciels professionnels.
- Un Product Manager spécialisé dans les outils de gestion documentaire.
- Un architecte logiciel spécialisé dans la sécurité et la confidentialité.
- Un ingénieur spécialisé dans le NLP, l'OCR et les modèles d'IA locaux.
- Un développeur full-stack senior.

Ta mission est de concevoir puis de développer une application de pseudonymisation réversible de documents et de données structurées, entièrement hébergeable en local.

**IMPORTANT : tu dois impérativement commencer par la conception UX/UI dans Paper, via son serveur MCP. Ne commence aucun développement applicatif avant ma validation explicite des maquettes.**

---

# 2. Vision produit

## Proposition de valeur

Cloak permet de préparer des documents confidentiels pour leur utilisation avec des modèles d'intelligence artificielle externes, en remplaçant les informations sensibles par des pseudonymes cohérents et réversibles.

L'utilisateur peut ensuite récupérer les conclusions produites par une IA externe et restaurer les véritables informations dans son environnement privé.

Le produit doit être indépendant des fournisseurs de LLM : OpenAI, Anthropic, Google, Mistral ou autres.

Il ne doit pas nécessiter de connexion à ces services pour fonctionner.

## Promesse utilisateur

**Protect your data. Keep your context.**

Permettre à un utilisateur de :

1. Importer un ensemble de documents.
2. Identifier automatiquement les informations sensibles.
3. Vérifier et corriger les détections.
4. Remplacer les informations sensibles par des codes ou des valeurs fictives.
5. Exporter les documents pseudonymisés.
6. Les utiliser dans un outil d'IA autorisé.
7. Importer les conclusions produites par cette IA.
8. Restaurer localement les informations originales.

## Utilisateurs cibles

- Consultants en stratégie et transformation.
- Consultants data et IA.
- Directions financières.
- Directions des ressources humaines.
- Juristes.
- Professionnels de santé.
- Analystes métier.
- Entreprises souhaitant expérimenter des usages IA tout en maîtrisant l'exposition de leurs données.

## Positionnement

Cloak n'est pas un chatbot.

Cloak n'est pas un simple outil de masquage de texte.

Cloak est un espace de travail documentaire permettant de contrôler la circulation des données sensibles entre un environnement privé et des systèmes d'IA externes.

Ne jamais présenter la pseudonymisation comme une garantie d'anonymat ou de conformité RGPD.

---

# 3. PHASE 1 — Conception UX/UI dans Paper

## Instructions impératives

Commence par vérifier que tu as accès aux outils MCP de Paper.

Utilise réellement Paper pour créer des artboards éditables et inspecter leur rendu.

Je ne veux pas :

- De simples descriptions textuelles de maquettes.
- De wireframes ASCII.
- De captures d'écran d'une application déjà développée.
- De développement React prématuré.
- D'une interface générique générée automatiquement.

Si Paper n'est pas disponible, indique-moi précisément le blocage et arrête-toi avant le développement.

Utilise exclusivement des documents et des identités fictives pour concevoir les maquettes. Aucune donnée confidentielle réelle ne doit être transmise à Paper ou à un assistant externe.

## Étape 1 — Explorer trois directions artistiques

Crée trois directions visuelles réellement distinctes dans Paper.

Pour chacune, représente le même écran principal : un utilisateur vérifiant les entités sensibles détectées dans un document.

### Direction A — Professional Workspace

Inspirations :

- Linear.
- Notion.
- Stripe.
- Raycast.

Caractéristiques :

- Interface claire.
- Navigation latérale compacte.
- Typographie précise.
- Palette neutre.
- Densité d'information maîtrisée.
- Sensation de logiciel de productivité haut de gamme.

### Direction B — Privacy Laboratory

Inspirations :

- Outils d'analyse documentaire.
- Interfaces de développement.
- Logiciels de data analysis.
- Outils de cybersécurité professionnels.

Caractéristiques :

- Interface plus technique.
- Mode sombre.
- Informations structurées.
- Comparaisons visuelles.
- Excellente lisibilité des entités, métadonnées et transformations.
- Impression de contrôle et de précision.

Éviter impérativement l'esthétique hacker, les néons et les effets futuristes.

### Direction C — Calm Document Studio

Inspirations :

- Apple.
- Bear.
- Craft.
- Applications d'édition documentaire modernes.

Caractéristiques :

- Interface minimaliste.
- Document au centre de l'expérience.
- Peu d'éléments de navigation.
- Beaucoup de respiration.
- Interactions contextuelles.
- Accessibilité pour les utilisateurs non techniques.

Présente les trois propositions côte à côte dans Paper, avec une planche comparative des couleurs, typographies, composants et principes d'interaction.

**Arrête-toi ensuite pour me permettre de sélectionner une direction artistique.**

## Étape 2 — Concevoir le design system

Après validation de la direction artistique, construis un design system dans Paper.

Il doit inclure :

- Typographie et hiérarchie.
- Palette de couleurs.
- Espacements.
- Boutons et champs.
- Navigation.
- Tableaux.
- Menus contextuels.
- Modales.
- Panneaux latéraux.
- Sélecteurs de politiques de confidentialité.
- États de traitement.
- Surlignage des entités détectées.
- Indicateurs de confiance.
- Alertes de sécurité.
- États vides.
- États d'erreur.
- Composants de comparaison documentaire.

Les couleurs doivent avoir une signification fonctionnelle.

Chaque catégorie d'entité peut disposer d'une couleur discrète, mais l'interface ne doit pas devenir un arc-en-ciel.

Ne jamais communiquer une information importante uniquement par la couleur.

## Étape 3 — Maquetter le parcours utilisateur complet

Crée des artboards desktop de 1440 × 1000 px environ.

### Écran 01 — Accueil

Objectif : comprendre immédiatement ce que permet l'application.

Éléments :

- Liste des projets récents.
- Bouton principal « Nouveau projet ».
- Possibilité de déposer directement un document.
- Accès à la restauration d'une réponse IA.
- Indication du mode d'exécution local ou serveur privé.
- Accès aux paramètres de sécurité.

Ne pas transformer cet écran en dashboard analytique inutile.

### Écran 02 — Création d'un projet

L'utilisateur configure un espace de travail isolé.

Champs :

- Nom du projet.
- Description facultative.
- Politique de confidentialité.
- Langue principale des documents.
- Stratégie de pseudonymisation.
- Durée de conservation des documents et correspondances.

Exemples de politiques :

- Données personnelles.
- Confidentialité client.
- Ressources humaines.
- Finance.
- Santé.
- Politique personnalisée.

### Écran 03 — Espace projet

Vue centrale regroupant les documents, les entités détectées et les exports.

Afficher :

- Liste des documents.
- Type de fichier.
- Nombre de pages ou de lignes.
- Statut de traitement.
- Nombre d'entités détectées.
- Nombre d'éléments restant à vérifier.
- Historique des versions.
- Actions de traitement par lots.

Prévoir un véritable système de navigation entre les documents.

### Écran 04 — Import documentaire

Zone de drag and drop.

Formats acceptés :

- PDF natif.
- PDF scanné.
- DOCX.
- XLSX.
- CSV.
- JSON.
- TXT.
- Markdown.
- PNG.
- JPEG.
- TIFF.

Afficher clairement la progression :

1. Import.
2. Extraction.
3. OCR si nécessaire.
4. Détection des entités.
5. Regroupement des correspondances.
6. Vérification requise.

Prévoir les erreurs d'OCR, les documents protégés par mot de passe, les formats non supportés et les traitements interrompus.

### Écran 05 — Vérification documentaire

**Il s'agit de l'écran le plus important du produit. Il doit bénéficier d'un soin UX particulier.**

Construire une interface de type workspace :

- À gauche : navigation entre les documents et leurs pages.
- Au centre : document original avec entités détectées en surbrillance.
- À droite : inspecteur des entités et transformations.
- En haut : barre d'outils, modes d'affichage et progression de la vérification.

Permettre de basculer entre trois vues :

- Original.
- Pseudonymisé.
- Comparaison côte à côte.

Lorsqu'un utilisateur clique sur une entité, il peut :

- Consulter sa valeur originale.
- Consulter sa valeur de remplacement.
- Modifier sa catégorie.
- Modifier le pseudonyme.
- Voir toutes ses occurrences.
- Appliquer le remplacement à toutes les occurrences.
- Ignorer une détection incorrecte.
- Ajouter une information au dictionnaire du projet.
- Signaler une ambiguïté.

Afficher les détections à faible confiance en priorité, sans masquer les autres.

Permettre de sélectionner manuellement une portion du texte pour ajouter une entité non détectée.

Prévoir une navigation rapide au clavier entre les éléments à vérifier.

### Écran 06 — Vérification des données structurées

Créer une interface spécifique pour les fichiers Excel, CSV et JSON tabulaires.

Ne pas utiliser simplement le visualiseur documentaire de l'écran précédent.

Créer une expérience proche d'un data grid professionnel.

Pour chaque colonne, afficher :

- Nom de la colonne.
- Type de données.
- Catégorie sensible détectée.
- Nombre de valeurs distinctes.
- Exemples de valeurs.
- Politique de transformation.
- Nombre de cellules concernées.

Permettre de configurer la transformation :

- Conserver.
- Remplacer par un identifiant.
- Remplacer par une valeur fictive.
- Décaler.
- Multiplier par un facteur.
- Généraliser.
- Supprimer.
- Configurer une règle personnalisée.

Prévoir un aperçu avant/après.

Prévoir un mécanisme permettant de relier plusieurs colonnes entre différents fichiers pour préserver les jointures.

Exemple :

- `clients.xlsx > customer_id`
- `factures.csv > client_ref`

Ces deux colonnes doivent pouvoir partager un même référentiel de pseudonymes.

### Écran 07 — Référentiel des entités

Créer un dictionnaire central des entités du projet.

Exemple :

| Type | Valeur originale | Pseudonyme | Occurrences |
|---|---|---|---|
| Personne | Jean Dupont | PERSON_001 | 24 |
| Entreprise | Aquitaine Industrie | COMPANY_001 | 18 |
| Projet | Projet Horizon | PROJECT_001 | 12 |

Permettre de :

- Rechercher.
- Filtrer par catégorie.
- Fusionner des entités.
- Séparer des entités.
- Ajouter des alias.
- Corriger les correspondances.
- Visualiser les documents concernés.
- Masquer ou révéler les valeurs originales.
- Consulter l'historique des modifications.

Les opérations de fusion et de séparation doivent être facilement compréhensibles et réversibles.

### Écran 08 — Politiques de confidentialité

Permettre de définir les catégories d'informations à protéger.

Présenter les catégories sous forme de groupes logiques, avec une politique de transformation configurable pour chacune.

Inclure :

- Identité personnelle.
- Coordonnées.
- Identifiants administratifs.
- Informations bancaires.
- Entreprises et organisations.
- Informations contractuelles.
- Données financières.
- Informations médicales.
- Informations techniques.
- Secrets et identifiants d'accès.
- Entités métier personnalisées.

Permettre de créer des règles réutilisables dans plusieurs projets.

### Écran 09 — Export et contrôle de confidentialité

Créer une étape explicite avant l'export.

Afficher :

- Documents sélectionnés.
- Transformations appliquées.
- Entités restant à vérifier.
- Catégories sensibles conservées.
- Métadonnées supprimées.
- Pages ou éléments non traités.
- Résultats de la seconde analyse.
- Limitations identifiées.

Permettre de sélectionner le format d'export :

- Markdown.
- TXT.
- CSV.
- JSON.
- XLSX reconstruit.
- DOCX reconstruit.
- ZIP contenant les documents nettoyés.

Ne jamais afficher « Document 100 % sécurisé ».

Distinguer les statuts :

- Non vérifié.
- Vérification requise.
- Export bloqué.
- Vérifié par l'utilisateur.
- Exporté.

### Écran 10 — Restauration des conclusions IA

Créer une interface permettant de :

- Coller directement une réponse d'IA.
- Importer un fichier.
- Sélectionner le projet et la version de correspondance.
- Détecter les pseudonymes connus.
- Restaurer les valeurs originales.
- Identifier les codes inconnus ou modifiés par le LLM.
- Comparer la version pseudonymisée et la version restaurée.
- Copier ou exporter la version restaurée.

Exemple :

Entrée :

« COMPANY_001 devrait prioriser le déploiement de PROJECT_001 sous la responsabilité de PERSON_001. »

Sortie :

« Aquitaine Industrie devrait prioriser le déploiement de Projet Horizon sous la responsabilité de Jean Dupont. »

Prévoir un avertissement indiquant que le résultat restauré contient de nouveau des informations confidentielles.

### Écran 11 — Journal d'activité

Afficher les opérations effectuées :

- Import.
- Détection.
- Validation.
- Modification.
- Fusion d'entités.
- Export.
- Restauration.
- Suppression.

Chaque opération possède une date, un utilisateur si applicable, un projet, un document et un identifiant de version.

Les valeurs sensibles ne doivent pas être affichées en clair dans le journal général.

### Écran 12 — Paramètres et sécurité

Afficher :

- Mode d'exécution.
- Modèles NLP installés.
- Moteur OCR disponible.
- Espace disque utilisé.
- État du coffre-fort.
- Paramètres de conservation.
- Gestion des sauvegardes chiffrées.
- Paramètres linguistiques.
- Gestion des accès en mode serveur.
- Vérification des connexions réseau autorisées.

## Étape 4 — Revue UX

Une fois les maquettes créées :

- Inspecte chaque artboard via les outils Paper.
- Vérifie les alignements, espacements et débordements.
- Identifie les parcours trop complexes.
- Vérifie que l'utilisateur sait toujours où il se trouve.
- Vérifie que chaque écran possède une action principale identifiable.
- Vérifie que les opérations de confidentialité sont compréhensibles par un utilisateur non technique.
- Présente les principales décisions UX.
- Identifie les arbitrages et limitations.

Ne développe pas l'application avant ma validation explicite du parcours et des maquettes.

---

# 4. Principes UX non négociables

Je veux une application professionnelle, sobre, mature et rapide.

Évite les caractéristiques habituelles des interfaces générées par IA :

- Multiplication des cartes arrondies.
- Dégradés violets.
- Effets glassmorphism.
- Badges omniprésents.
- Icônes décoratives sans fonction.
- Grandes introductions marketing.
- Métriques inutiles.
- Espacements excessifs.
- Descriptions longues sous chaque titre.
- Écrans où toutes les actions ont la même importance.

Privilégie :

- De vrais espaces de travail.
- Des tableaux denses mais lisibles.
- Des panneaux redimensionnables.
- Des interactions contextuelles.
- Des raccourcis clavier.
- Une hiérarchie visuelle forte.
- Des actions principales clairement identifiables.
- Une navigation persistante.
- Des composants homogènes.
- Un mode clair et un mode sombre.
- Des interfaces accessibles.
- Des messages d'erreur actionnables.

L'interface doit être desktop-first, optimisée pour un MacBook, mais rester utilisable sur d'autres tailles d'écran.

Langues : français et anglais.

---

# 5. Spécifications fonctionnelles

## 5.1. Gestion des projets

Chaque projet possède son propre espace documentaire et référentiel d'entités.

Un projet doit pouvoir contenir plusieurs centaines de documents.

Une même entité doit recevoir le même pseudonyme dans tous les documents d'un projet, après résolution de son identité.

Deux projets différents ne doivent pas partager automatiquement les mêmes pseudonymes.

Prévoir des snapshots versionnés du référentiel pour garantir la restauration d'anciens exports.

## 5.2. Ingestion documentaire

L'application doit utiliser une architecture de connecteurs documentaires.

Pour chaque document, conserver une représentation normalisée comprenant :

- Texte.
- Pages.
- Paragraphes.
- Titres.
- Tableaux.
- Cellules.
- Positions dans le document.
- Coordonnées des zones de texte lorsque disponibles.
- Provenance de chaque fragment.
- Informations de confiance OCR.
- Indication des éléments non traités.

Utiliser l'extraction native lorsqu'un document contient déjà du texte.

Utiliser l'OCR lorsque nécessaire.

Supporter les documents mixtes contenant simultanément du texte natif et des images scannées.

Les tableaux et leur structure doivent être préservés autant que possible.

Les images, signatures manuscrites, visages, logos, graphiques et autres éléments visuels non analysés doivent être signalés ou exclus de l'export.

## 5.3. Moteur de détection

Construire un moteur hybride et extensible.

### Niveau 1 — Détection déterministe

Utiliser des expressions régulières, validateurs et règles métier pour :

- Adresses email.
- Téléphones.
- IBAN.
- BIC.
- Numéros de sécurité sociale français.
- SIREN.
- SIRET.
- Identifiants fiscaux.
- Numéros de TVA.
- Adresses IP.
- URL.
- Identifiants techniques.
- Clés API.
- Matricules.
- Références contractuelles.

Utiliser des algorithmes de validation lorsque disponibles.

### Niveau 2 — Reconnaissance d'entités nommées

Utiliser Presidio et des modèles spécialisés tels que GLiNER, avec une configuration adaptée au français et à l'anglais.

Détecter :

- Personnes.
- Organisations.
- Entreprises.
- Lieux.
- Adresses postales.
- Noms de projets.
- Marques.
- Produits.
- Établissements.
- Fonctions professionnelles.
- Entités personnalisées.

Les modèles doivent s'exécuter localement.

Ne pas supposer que leurs performances sont suffisantes par défaut : réaliser des benchmarks sur des documents représentatifs.

### Niveau 3 — Analyse contextuelle locale

Prévoir un connecteur optionnel vers un LLM local via Ollama ou un moteur compatible Apple Silicon.

Ce moteur doit permettre d'identifier :

- Informations indirectement identifiantes.
- Noms de projets internes.
- Informations confidentielles métier.
- Secrets commerciaux.
- Combinaisons de données potentiellement identifiantes.
- Données sensibles inhabituelles.

Le fonctionnement du produit ne doit pas dépendre de ce LLM.

### Niveau 4 — Dictionnaire métier

Permettre à l'utilisateur de fournir des listes de :

- Collaborateurs.
- Clients.
- Fournisseurs.
- Produits.
- Sites.
- Projets.
- Acronymes.
- Références internes.

### Niveau 5 — Consolidation

Fusionner les résultats des différents moteurs.

Gérer :

- Chevauchements.
- Détections imbriquées.
- Doublons.
- Conflits de classification.
- Variantes orthographiques.
- Accents.
- Majuscules et minuscules.
- Erreurs d'OCR.

Conserver la provenance de chaque détection et son score de confiance.

## 5.4. Résolution des entités

Le système doit pouvoir identifier qu'une même personne ou organisation est mentionnée sous plusieurs formes.

Exemple :

- Jean Dupont.
- J. Dupont.
- Monsieur Dupont.
- Jean.

Ces mentions peuvent correspondre à la même entité, mais ce rapprochement ne doit jamais être effectué aveuglément.

Deux personnes peuvent avoir exactement le même nom.

Prévoir un système de suggestion de rapprochement avec validation humaine.

Ne jamais fusionner automatiquement deux entités sur la seule base d'un nom identique lorsque le contexte est ambigu.

## 5.5. Moteur de transformation

Prévoir plusieurs stratégies.

### A. Pseudonymisation par codes

Exemples :

- `[[PERSON_7F2A91]]`
- `[[COMPANY_81B340]]`
- `[[PROJECT_23D178]]`
- `[[EMAIL_4A28B0]]`

Utiliser des identifiants stables, opaques, générés aléatoirement et suffisamment résistants aux collisions.

Ne pas dériver directement les identifiants de la valeur originale.

Permettre la configuration du format des codes.

### B. Substitution par valeurs fictives

Exemples :

- Jean Dupont → Thomas Bernard.
- Aquitaine Industrie → Nova Industrie.
- Adresse réelle → Adresse fictive.

Utiliser Faker ou un mécanisme équivalent.

Préserver lorsque pertinent :

- Le type de donnée.
- Le format.
- La langue.
- La cohérence entre plusieurs champs.
- Les relations entre les entités.
- L'unicité des identifiants.

Éviter les collisions et utiliser des valeurs réservées aux exemples lorsqu'elles existent, notamment pour les domaines email.

### C. Transformation numérique

Supporter :

- Multiplication par un facteur constant.
- Décalage.
- Arrondi.
- Tranches.
- Généralisation.
- Suppression.

Chaque méthode doit indiquer son impact sur l'analyse.

Ne pas présenter une transformation numérique comme réversible lorsque des arrondis, des agrégations ou des pertes de précision rendent l'inversion impossible.

### D. Transformation temporelle

Permettre un décalage cohérent des dates à l'échelle d'un projet ou d'une entité.

Préserver les durées et les relations temporelles lorsque la politique choisie le permet.

### E. Suppression irréversible

Permettre de supprimer certaines informations sans conserver de correspondance.

Politique par défaut pour les mots de passe, clés API, jetons d'accès et autres secrets d'authentification.

### F. Conservation explicite

Permettre de conserver des données nécessaires à l'analyse.

Exemple : conserver les montants de facturation tout en remplaçant les identités des clients.

Signaler les risques d'identification indirecte liés aux données conservées.

## 5.6. Données structurées

La pseudonymisation des données structurées doit préserver autant que possible :

- Les types.
- Les valeurs nulles.
- Les doublons.
- La cardinalité.
- L'intégrité référentielle.
- Les clés primaires.
- Les clés étrangères.
- Les jointures.
- Les relations entre fichiers.
- La structure des objets JSON.

Permettre de définir des groupes de correspondance entre plusieurs colonnes.

Détecter les cellules contenant du texte libre et les traiter avec le moteur NLP.

Pour Excel, reconstruire par défaut un fichier propre à partir des données traitées.

Ne jamais recopier automatiquement :

- Macros.
- Feuilles cachées.
- Commentaires.
- Métadonnées.
- Liens externes.
- Caches.
- Objets embarqués.
- Données invisibles.

Signaler les formules non préservées.

Prévenir également les risques d'injection de formules dans les exports CSV et Excel.

## 5.7. Contrôle avant export

Effectuer une seconde analyse du contenu reconstruit.

Vérifier :

- Les informations sensibles résiduelles.
- La présence de valeurs originales connues.
- Les pages non traitées.
- Les métadonnées.
- Les éléments non analysés.
- Les erreurs de transformation.
- Les conflits de correspondance.

Les erreurs critiques doivent bloquer l'export.

Les avertissements contextuels doivent être présentés à l'utilisateur pour décision.

Une vérification automatique ne constitue pas une preuve d'anonymisation.

## 5.8. Restauration

La restauration doit s'appuyer sur une version précise du référentiel de correspondance.

Utiliser un remplacement déterministe pour les pseudonymes reconnus.

Supporter le texte, Markdown, DOCX, CSV et JSON dans un premier temps, avec reconstruction adaptée à chaque format.

Détecter :

- Pseudonymes inconnus.
- Pseudonymes altérés.
- Pseudonymes provenant d'un autre projet.
- Correspondances ambiguës.
- Transformations numériques non réversibles.

Ne jamais inventer une correspondance.

Ne pas prétendre pouvoir restaurer automatiquement toutes les conclusions statistiques produites à partir de données modifiées.

---

# 6. Architecture technique cible

Construire une application web local-first, auto-hébergeable.

Elle doit pouvoir fonctionner :

- Sur macOS Apple Silicon.
- Sur un serveur Linux Scaleway.
- Sans API commerciale obligatoire.
- Sans service SaaS nécessaire à son fonctionnement.

## Frontend

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- Composants accessibles, par exemple Radix UI.
- Lucide Icons.
- TanStack Table et virtualisation pour les données structurées.
- PDF.js pour la prévisualisation PDF locale.
- Système i18n français/anglais.

Les dépendances sont indicatives. Justifie toute alternative.

## Backend

- Python.
- FastAPI.
- Pydantic.
- API REST.
- WebSocket ou Server-Sent Events pour la progression des traitements.
- Système de jobs persistants.
- Annulation et reprise des traitements lorsque possible.

Privilégier une architecture de monolithe modulaire pour le MVP.

Éviter les microservices et les dépendances d'infrastructure inutiles.

## Document processing

Étudier et intégrer :

- Docling.
- RapidOCR.
- Tesseract.
- PyMuPDF.
- python-docx.
- OpenPyXL.
- Polars.
- Pillow.

Vérifier leur compatibilité, leurs licences et leurs limitations.

PyMuPDF notamment nécessite une attention particulière concernant sa licence en cas de redistribution du produit.

## NLP

- Presidio Analyzer.
- Presidio Anonymizer.
- GLiNER multilingue.
- spaCy si nécessaire.
- Moteurs de reconnaissance personnalisés.
- Connecteur optionnel Ollama ou MLX.

Définir une interface commune pour pouvoir remplacer les moteurs sans modifier le reste du produit.

## Stockage

Utiliser initialement une base locale compatible avec SQLCipher ou un mécanisme de chiffrement éprouvé.

Prévoir :

- Documents originaux.
- Représentations extraites.
- Entités.
- Occurrences.
- Correspondances.
- Politiques.
- Exports.
- Journaux.
- Versions.

Le stockage des documents, fichiers temporaires et résultats OCR doit également être protégé. Le chiffrement de la seule base de données ne suffit pas.

## Déploiement

Fournir deux modes.

### Mode Mac

- Installation locale simple.
- Backend accessible uniquement depuis localhost.
- Exécution native des modèles lorsque cela améliore les performances Apple Silicon.
- Script de démarrage.
- Script de téléchargement initial des modèles.
- Intégration au trousseau macOS lorsque possible.

### Mode serveur

- Docker Compose.
- Compatibilité Linux ARM64 et AMD64, sous réserve des dépendances.
- Reverse proxy.
- HTTPS.
- Authentification.
- Volumes chiffrés ou stockage applicatif chiffré.
- Gestion sécurisée des secrets.
- Restriction des connexions réseau sortantes.
- Possibilité de déploiement derrière un VPN.

Ne pas exposer publiquement l'application sans authentification et configuration de sécurité appropriée.

Ne pas créer de ressources Scaleway ni engager de coûts sans mon autorisation.

---

# 7. Architecture logique des modules

Organiser le backend autour de modules indépendants :

- `projects`
- `documents`
- `ingestion`
- `ocr`
- `extraction`
- `recognizers`
- `entity_resolution`
- `policies`
- `transformations`
- `vault`
- `validation`
- `exports`
- `restoration`
- `audit`
- `security`
- `jobs`

Chaque module doit disposer de responsabilités explicites, d'interfaces documentées et de tests.

L'architecture doit permettre d'ajouter ultérieurement des connecteurs de fichiers, des moteurs NLP et de nouvelles stratégies de transformation.

---

# 8. Modèle de données

Prévoir au minimum les objets suivants.

## Project

- id
- name
- description
- default_policy_id
- language
- retention_policy
- created_at
- updated_at

## Document

- id
- project_id
- filename
- mime_type
- content_hash
- status
- encrypted_storage_reference
- extraction_version
- created_at

## Entity

- id
- project_id
- entity_type
- encrypted_canonical_value
- canonical_lookup_digest
- confidence
- review_status
- created_at
- updated_at

Le mécanisme de recherche de valeurs identiques doit utiliser un mécanisme cryptographique à clé secrète et non un simple hash non salé.

## EntityOccurrence

- id
- entity_id
- document_id
- page_number
- text_start
- text_end
- bounding_box
- sheet_name
- row_index
- column_index
- json_path
- detector
- confidence
- review_status

## EntityAlias

- id
- entity_id
- encrypted_alias_value
- validation_status

## Mapping

- id
- project_id
- entity_id
- pseudonym
- strategy
- encrypted_transformation_parameters
- mapping_version
- created_at

## Export

- id
- project_id
- policy_version
- mapping_version
- document_versions
- format
- validation_status
- created_at

## AuditEvent

- id
- project_id
- action
- object_type
- object_id
- user_id
- timestamp
- sanitized_metadata

Prévoir également des objets pour les politiques, versions, tâches de traitement et résultats de validation.

---

# 9. Sécurité et confidentialité

La sécurité est un élément constitutif du produit, pas une fonctionnalité secondaire.

## Exigences

- Aucun document original envoyé à un service externe par défaut.
- Aucun appel à une API LLM externe pour la détection.
- Aucune télémétrie applicative.
- Aucun outil d'analytics tiers.
- Aucune police distante.
- Aucun chargement de ressources externes dans les prévisualisations.
- Aucun secret enregistré en clair dans les journaux.
- Chiffrement des données sensibles au repos.
- Gestion séparée des clés de chiffrement.
- Utilisation de primitives cryptographiques éprouvées.
- Isolation des projets.
- Authentification et contrôle des accès en mode serveur.
- Protection contre les accès non autorisés.
- Suppression des fichiers temporaires.
- Sauvegardes chiffrées.
- Politique de conservation configurable.
- Vérification des dépendances et de leurs licences.
- Protection contre les fichiers malveillants et archives démesurées.
- Limitation de la taille et de la durée des traitements.
- Prévention des injections HTML, XSS et formules.
- Traitement des documents comme des données non fiables, jamais comme des instructions.

Le téléchargement des modèles et dépendances peut nécessiter Internet lors de l'installation.

Après cette étape, les traitements documentaires doivent pouvoir fonctionner sans accès Internet.

Mettre en place un test démontrant le fonctionnement hors ligne.

Ne pas inventer de mécanismes cryptographiques propriétaires.

## Coffre-fort

Le coffre-fort contient les informations permettant de réidentifier les données.

Il doit être distinct du journal d'activité.

Le journal d'activité contient les événements et identifiants techniques, pas une copie des données originales.

Les correspondances doivent être protégées par chiffrement authentifié.

Prévoir une stratégie de sauvegarde, restauration et rotation des clés.

## RGPD et confidentialité contractuelle

Ne jamais présenter Cloak comme un outil garantissant automatiquement la conformité RGPD.

La pseudonymisation réversible n'est pas une anonymisation.

Les données restantes peuvent être identifiantes par leur contexte.

Les autorisations de traitement, obligations contractuelles, règles internes et conditions de transfert de données restent applicables.

Afficher cette limite de manière claire, sans rendre l'expérience utilisateur inutilement anxiogène.

---

# 10. Préparation pour les modèles cloud

Les documents exportés doivent être optimisés pour leur compréhension par les LLM.

Privilégier :

- Markdown structuré.
- Tableaux lisibles.
- CSV propres.
- JSON cohérents.
- Titres préservés.
- Séparation logique des documents.
- Identifiants stables.

Prévoir un export ZIP contenant uniquement les documents pseudonymisés et un manifeste non sensible.

Le manifeste peut indiquer :

- Le format des pseudonymes.
- Les types d'entités.
- Les transformations générales appliquées.
- Les limitations analytiques.
- Les instructions pour conserver les pseudonymes dans les conclusions.

Il ne doit contenir ni les données originales, ni les clés, ni les correspondances privées.

Générer également un prompt optionnel à transmettre au LLM :

« Analyse ces documents en considérant les pseudonymes comme des identifiants stables. Conserve exactement leur orthographe et leur format dans tes conclusions. N'essaie pas de déduire les identités originales. »

---

# 11. Données de démonstration

Créer un projet de démonstration entièrement fictif.

Nom : Nova Industrie.

Contexte : mission de transformation d'une entreprise industrielle.

Documents :

1. Contrat commercial PDF.
2. Compte rendu de réunion DOCX.
3. Export CRM XLSX.
4. Factures fournisseurs CSV.
5. Organigramme.
6. Document scanné.
7. Rapport financier.
8. Export JSON d'un ERP.

Introduire volontairement :

- Personnes présentes dans plusieurs documents.
- Entreprises présentes sous plusieurs appellations.
- Homonymes.
- Variantes orthographiques.
- Erreurs d'OCR.
- Identifiants identiques entre plusieurs fichiers.
- Informations financières sensibles.
- Informations confidentielles non personnelles.
- Feuilles Excel cachées.
- Commentaires et métadonnées.
- Faux positifs.
- Informations indirectement identifiantes.

Créer également une réponse IA fictive contenant des pseudonymes valides, modifiés et inconnus.

Ce projet doit permettre de tester l'intégralité du parcours utilisateur.

---

# 12. Tests et critères d'acceptation

Utiliser Pytest pour le backend et Playwright pour les parcours utilisateur.

## Tests fonctionnels

Vérifier notamment que :

- Une identité correctement résolue conserve le même pseudonyme dans plusieurs fichiers.
- Deux projets ne partagent pas automatiquement leurs correspondances.
- Deux homonymes peuvent être distingués.
- Les corrections manuelles sont conservées.
- Les relations entre tables restent utilisables.
- Un PDF scanné peut être traité.
- Les documents mixtes sont correctement détectés.
- Les pseudonymes peuvent être restaurés.
- Les codes inconnus sont signalés.
- Un ancien export reste restaurable après modification du référentiel.
- Les fichiers non traités sont identifiés.
- Une erreur critique peut bloquer un export.

## Tests de sécurité

Vérifier notamment que :

- Aucune donnée originale connue ne se retrouve accidentellement dans les exports censés la protéger.
- Les métadonnées sensibles ne sont pas conservées.
- Les correspondances ne sont pas présentes dans les archives exportées.
- Les journaux ne contiennent pas de données sensibles en clair.
- Les fichiers temporaires sont protégés et nettoyés.
- Les utilisateurs non autorisés ne peuvent pas accéder aux projets.
- Les documents malveillants ne peuvent pas déclencher d'exécution de code.
- Les contenus distants embarqués ne génèrent pas de requêtes réseau.
- Le traitement fonctionne avec les connexions sortantes bloquées.

## Benchmark NLP

Créer un corpus annoté de documents fictifs français et anglais.

Mesurer par catégorie :

- Précision.
- Rappel.
- F1-score.
- Faux positifs.
- Faux négatifs.
- Temps de traitement.
- Consommation mémoire.

Accorder une importance particulière au rappel, car une information sensible non détectée peut être plus problématique qu'un faux positif facilement corrigeable.

Ne pas inventer les résultats des benchmarks.

## Benchmark de performance

Tester :

- PDF natif de 10 pages.
- PDF scanné de 50 pages.
- Document Word de 100 pages.
- CSV de 10 000 lignes.
- CSV de 100 000 lignes.
- Excel contenant plusieurs feuilles.
- Projet contenant 50 documents.

Mesurer les performances réelles sur les environnements disponibles.

L'interface doit rester réactive pendant les traitements.

---

# 13. Roadmap de développement

## Phase 1 — Product Design

- Trois directions artistiques dans Paper.
- Validation de la direction.
- Design system.
- Maquettes complètes.
- Revue UX.

**Validation utilisateur obligatoire.**

## Phase 2 — Fondations techniques

- Architecture.
- Modèle de données.
- Gestion des projets.
- Stockage sécurisé.
- Gestion des jobs.
- Installation Mac.
- Installation Docker.
- Projet de démonstration.

## Phase 3 — MVP documentaire

- PDF.
- OCR.
- DOCX.
- TXT.
- Markdown.
- Détection hybride.
- Vérification manuelle.
- Référentiel des entités.
- Pseudonymisation par codes.
- Export Markdown/TXT.
- Restauration des réponses IA.

Cette phase doit aboutir à un parcours utilisateur complet et fonctionnel.

## Phase 4 — Données structurées

- Excel.
- CSV.
- JSON.
- Configuration par colonne.
- Correspondances inter-fichiers.
- Intégrité référentielle.
- Substitution fictive.
- Transformations numériques et temporelles.

## Phase 5 — Sécurisation avancée

- Contrôles d'export.
- Journal d'activité.
- Gestion des accès.
- Sauvegardes.
- Tests de non-divulgation.
- Benchmarks.
- Threat model.
- Documentation de sécurité.

Les exigences de sécurité essentielles doivent néanmoins être intégrées dès les premières phases.

## Phase 6 — Évolutions futures

Préparer l'architecture, sans implémenter immédiatement :

- Proxy compatible avec les API de LLM.
- Passerelle de pseudonymisation en temps réel.
- Intégration RAG.
- Connecteurs SharePoint et espaces documentaires.
- API de pseudonymisation.
- Génération de jeux de données synthétiques statistiquement représentatifs.
- Exécution locale et isolée de scripts analytiques générés par un LLM.
- Gestion multi-utilisateur avancée.
- Extension navigateur.
- Intégration aux outils d'agents IA.
- Serveur MCP Cloak.

---

# 14. Livrables attendus

Après validation des maquettes et au fur et à mesure du développement, produire :

- Le fichier Paper et ses artboards.
- Le design system.
- Le code source.
- Un README complet.
- Un guide d'installation Mac.
- Un guide d'installation Scaleway.
- Un fichier Docker Compose.
- Une documentation d'architecture.
- Une documentation API.
- Un modèle de menace.
- Un registre des décisions d'architecture.
- Une liste des dépendances et licences.
- Un rapport de tests.
- Un rapport de benchmarks.
- Un projet de démonstration.
- Un inventaire des limitations connues.

Maintenir les fichiers suivants dans le dépôt :

- `CLAUDE.md`
- `PRODUCT_SPEC.md`
- `UX_SPEC.md`
- `ARCHITECTURE.md`
- `SECURITY.md`
- `THREAT_MODEL.md`
- `ROADMAP.md`
- `TEST_PLAN.md`

Ne pas déclarer une fonctionnalité terminée si elle repose sur des données simulées, un mock ou une implémentation incomplète.

---

# 15. Première action attendue

Pour le moment, ne développe pas l'application.

Commence uniquement par :

1. Vérifier ta connexion à Paper via MCP.
2. Identifier les outils Paper disponibles.
3. Concevoir les trois directions artistiques.
4. Créer trois véritables maquettes haute fidélité du même écran de vérification documentaire.
5. Créer une planche comparative.
6. Inspecter les rendus.
7. Présenter tes choix de design et les avantages de chaque direction.

Je veux pouvoir ouvrir Paper, examiner les trois propositions et choisir celle qui me convient.

Attends ma validation explicite avant de passer à la conception des autres écrans.

L'objectif est de construire un véritable produit de qualité professionnelle, pas simplement une démonstration technique de pseudonymisation.
