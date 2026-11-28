# ADR 0006 — Extraction et OCR

Statut : accepté (phase 3, 28 nov. 2026)

## Décision

- Extraction directe plutôt que Docling : `pypdf` (BSD) pour la couche texte des PDF, `pypdfium2` (Apache-2.0) pour le rendu des pages et le comptage des images, `python-docx` (MIT). Docling apporte torch et des modèles volumineux ; à réévaluer si la structure des tableaux PDF devient un besoin.
- PyMuPDF (AGPL) reste exclu.
- OCR : Apple Vision sur Mac (moteur du système, sur l'appareil, aucun modèle à télécharger), Tesseract avec le modèle français dans l'image Docker. `DATACOOL_OCR_ENGINE` force un choix (`apple`, `tesseract`, `none`).
- Une page est traitée par OCR si sa couche texte compte moins de 25 caractères : les documents mixtes sont traités page par page.
- Sans moteur OCR, une page scannée met le document en exception (« page non lue ») au lieu de passer pour vide.
- Une ligne OCR de confiance inférieure à 0,5 n'est pas exportée : la zone est signalée et bloque le document jusqu'à décision.

## Essai qui a motivé le choix (28 nov. 2026, scan de démonstration)

- RapidOCR (modèles PP-OCRv4 embarqués, 160 Mo de dépendances) : hors ligne, 0,2 s par page, mais les espaces disparaissent dans le texte latin (« AquitaineIndustrieSAS ») : écarté.
- Apple Vision : texte, accents et espaces corrects ; 26 s au premier appel (chargement du modèle), puis 0,1 s par page.
- Tesseract 5 (image Docker, arm64, sans réseau) : bail scanné et organigramme lus correctement, confiance de 0,92 à 0,97 par ligne. Seul ce contrôle à la main a été fait : pas de mesure chiffrée sur le corpus.

## Conséquences

Le pipeline OCR diffère entre Mac et serveur : les mesures faites sur Mac ne valent pas pour le serveur.
