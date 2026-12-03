# ADR 0026 — Fichier protégé dans son format d'origine, téléchargé un par un

Statut : accepté (2 déc. 2026), choix de Paul. Complète l'ADR 0016 (données structurées), qui gardait déjà le format des CSV, XLSX et JSON.

## Contexte

Paul veut déposer un fichier à gauche, voir sa version protégée à droite, la télécharger seule, et retrouver la forme du document. Jusqu'ici l'export était un lot (archive ZIP), et les PDF, Word, images et textes ressortaient en Markdown.

## Décision

1. **Format « original »** (`POST /exports` avec `"format": "original"`). Chaque fichier ressort dans son format :
   - texte et Markdown : le texte d'origine, chaque paragraphe remplacé à sa place ;
   - Word : le paquet d'origine réécrit. Les valeurs sont remplacées à leur position exacte, dans les segments qui les portaient (mise en forme gardée). La règle est « analysé ou vidé » : zones de texte, contrôles de contenu, tableaux imbriqués, champs, notes, commentaires et glossaire sont vidés ; modifications suivies et leurs auteurs, ancres de commentaires, images, objets incorporés, liens externes et propriétés du document sont retirés ;
   - PDF, scans et images : la page est redessinée en image (144 dpi). Chaque valeur remplacée est recouverte d'un bandeau qui porte son remplacement. Sur une page de texte, les valeurs sont trouvées par les positions de caractères de PDFium, et les images de la page (logos, signatures, tampons, jamais analysés) sont recouvertes. Sur un scan, la position exacte vient de l'OCR (Apple Vision) ; à défaut, une estimation élargie d'un caractère de chaque côté. Toute ligne lue à l'export qui n'a pas été analysée est recouverte. Les PDF reçoivent une couche de texte invisible avec le texte protégé : sélectionnable, lisible par une IA. Rien d'autre du fichier d'origine n'est repris.
   - Les formats sans réécriture ressortent en Markdown.
2. **Contrôle du fichier produit**, pas seulement du texte rendu : texte relu dans le fichier produit ; pour un Word, chaque texte et chaque attribut de chaque partie XML (valeur connue = blocage) ; pour une page redessinée, le texte que l'OCR lit encore dans les pixels (valeur connue = blocage). Sans moteur OCR, l'avertissement `visual_check_unavailable` le dit.
3. **Téléchargement d'un seul fichier** : un export limité à un document (`document_ids`), puis `GET /exports/{id}/file` rend le fichier lui-même (409 `export_not_single` s'il y en a plusieurs). Chaque téléchargement crée un export, donc une version figée du référentiel pour la restauration.
4. **Interface en deux colonnes** : l'accueil est l'espace de « Mes documents » (ADR 0025) ; l'écran principal d'un projet aussi (`#/p/<id>/fichiers`). À gauche les originaux et le dépôt, à droite la version protégée de chaque fichier, son format et « Télécharger ». Le nom du fichier enregistré porte « (protégé) » pour ne jamais remplacer l'original. Le lot, le référentiel, les problèmes et l'export groupé restent accessibles depuis la navigation.

## Vérifié (2 déc. 2026)

- Tests : Word fictif (nom coupé entre gras et italique, tableau, en-tête, lien `mailto:`, auteur dans les propriétés, taille 14 points), texte, Markdown, PDF natif avec couche invisible, téléchargement d'un seul fichier.
- Non-divulgation sur tout le corpus Nova avec GLiNER et l'OCR réels, en Markdown et en format d'origine : aucune valeur connue dans les fichiers produits, ni dans leurs pixels relus par OCR.
- À l'œil, sur le corpus Nova : contrat PDF (mise en page gardée), bail scanné (aucun caractère dépassant des bandeaux après passage aux positions exactes de l'OCR), organigramme PNG.

## Limites

- Une page redessinée devient une image : fichier plus lourd, texte non éditable. La couche invisible n'a pas la mise en page de la page (lignes en haut à gauche) et utilise la police Helvetica standard : des caractères hors Latin-1 peuvent mal ressortir.
- Un remplacement plus long que la valeur est écrit en petit dans son bandeau.
- Word : un paragraphe dont la structure n'est pas reconnue est réécrit d'un bloc dans son premier segment (mise en forme interne perdue). Le contenu vidé (notes de bas de page, zones de texte) disparaît du fichier protégé.
- Restauration d'un fichier : toujours en texte, Markdown, DOCX, CSV et JSON ; pas de restauration d'un PDF ou d'une image.

## Alternatives écartées

- **Modifier le texte dans le PDF** : les polices intégrées n'ont souvent pas les caractères des jetons, et l'ancien texte peut subsister dans le fichier.
- **Reconstruire un PDF texte simple** ou **convertir en Word** : la forme d'origine est perdue.
