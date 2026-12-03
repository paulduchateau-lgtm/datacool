# Limitations connues (28 nov. 2026, fin de phase 3)

## Détection

- Avec GLiNER, 83 à 97 % des mentions des jeux réservés sont protégées (`docs/BENCHMARK.md`), sur 98 mentions seulement. Une mention manquée part en clair, et le contrôle avant export ne la voit pas. Une relecture reste recommandée pour les documents les plus sensibles.
- Règles déterministes centrées sur le français : dates anglaises, montants en dollars et adresses anglaises ne sont pas reconnus.
- GLiNER ne cherche pas les lieux (LOC) : seules les adresses et codes postaux sont détectés.
- Faux positifs : fonctions et titres parfois pris pour des personnes ou organisations (sur-protection).
- GLiNER demande environ 3,3 Go de mémoire et 10 s de chargement par processus.
- Pas de LLM local (niveau 3) : les informations indirectement identifiantes (« seul site en France », effectif) ne sont pas repérées.
- Pas de tolérance aux fautes d'OCR : une variante mal lue d'un nom connu n'est pas propagée.
- Une valeur d'un seul mot n'est propagée que si elle commence par une majuscule.

## Formats

- Excel, CSV, JSON (phase 4) : mise en forme, fusions et graphiques non reproduits ; formules exportées comme valeurs ; une identité composée par tableau ; en-tête sur une ligne ; téléphones fictifs pouvant exister ; décalage de dates par projet seulement (ADR 0016).
- Export en Markdown ou texte, ou dans le format d'origine (ADR 0026) : Word réécrit en Word (contenu non analysé vidé : zones de texte, notes, commentaires, images), PDF, scans et images redessinés en images avec une couche de texte invisible (texte de la couche sans mise en page, police Helvetica standard : les caractères hors Latin-1 peuvent mal ressortir ; remplacements longs écrits en petit dans leur bandeau) ; fichiers structurés dans leur format (CSV, XLSX, JSON). Restauration en texte, Markdown, DOCX, CSV et JSON ; un paragraphe DOCX restauré perd sa mise en forme interne (gras partiel, etc.).
- Images insérées dans un PDF ou un DOCX textuel : exclues de l'export et signalées, pas analysées par OCR.
- HEIC non pris en charge.

## Interface

- « Annuler » disponible sur les problèmes, identités incertaines et entités laissées en clair. Pas de relecture document par document ni de comparaison avant/après, pas d'édition de la politique (API seulement) ni du dictionnaire, pas de journal d'activité à l'écran (journal et dictionnaire accessibles par API).
- Mode serveur : le jeton est demandé par une fenêtre du navigateur et gardé pour l'onglet.

## Sécurité

- Rotation des clés par la ligne de commande, service arrêté ; la clé de recherche (HMAC) n'est jamais tournée (ADR 0017). Sauvegarde de la clé maîtresse : procédure manuelle ; la perdre rend tout irrécupérable.
- Mode serveur : comptes de service à portées, limitables à des projets ; pas de comptes utilisateurs nominatifs ni d’expiration des jetons.
- Journaux applicatifs : messages d'exception masqués, mais les messages d'avertissement de bibliothèques tierces ne sont pas filtrés.
- Le chaînage du journal détecte une modification isolée, pas une réécriture complète par quelqu'un qui a l'accès en écriture.

## Vérification

- Trousseau macOS et scripts Mac non vérifiés sur un Mac vierge.
- Image Docker (5,3 Go, modèle compris) construite et testée sur arm64 seulement.
- Parcours vérifié à la main dans le navigateur, pas encore par des tests Playwright.
- Gros tableurs : un CSV de 100 000 lignes prend 18 min et 3,3 Go dans le processus principal (`docs/BENCHMARK.md`). Au-delà d'environ 300 000 lignes, la durée maximale par défaut d'une tâche (1 h) serait dépassée.
- Le moteur de noms occupe environ 3,8 Go pendant un traitement.

## Interopérabilité

Transmissions de texte synchrones seulement (200 000 caractères). Politique modifiable par API mais pas dans l'interface ; déploiement Scaleway documenté mais jamais exécuté ; homonymes poussés par un client non départagés dans le texte : voir `docs/INTEROP_AUDIT.md` (phase 3.1 en cours).
