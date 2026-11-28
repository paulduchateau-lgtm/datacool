# ADR 0016 — Données structurées (Excel, CSV, JSON)

Statut : accepté (phase 4, 28 nov. 2026)

## Décision

- **Connecteurs** : CSV (délimiteur détecté et conservé), XLSX (openpyxl, valeurs seulement), JSON (chemin de chaque valeur, indices neutralisés en `[*]` pour former des colonnes). Une cellule = un fragment, avec sa clé de colonne et son type d'origine.
- **Éléments jamais exportés, signalés** : feuilles, lignes et colonnes masquées, commentaires, images et graphiques, liens externes, propriétés, macros. Les formules sont exportées comme valeurs (valeur calculée enregistrée dans le fichier ; sans elle, cellule vide et signalée).
- **Profil de colonne** : en-tête (« nom », « prénom », « matricule », « iban », « montant », « api_key »…), forme des valeurs (règles et validateurs), type. Une colonne de texte sans catégorie certaine passe par la détection complète dans chaque cellule (GLiNER, règles, heuristiques, dictionnaire) : jamais laissée en clair par défaut.
- **Règle par colonne**, stockée, avec sa portée : cette feuille, ce fichier, tout le projet (même en-tête). La règle d'une personne l'emporte toujours sur la proposition automatique. Changer une règle remet les documents concernés en détection. En-têtes chiffrés, retrouvés par empreinte à clé.
- **Identité composée** : Prénom + Nom d'une même ligne = une personne, un jeton. Une colonne clé (matricule) départage les homonymes : même matricule, même personne dans tous les fichiers ; deux « Jean Dupont » de matricules différents restent deux personnes (référence de ligne, comme les identifiants externes, ADR 0013).
- **Jointures entre fichiers** : une même valeur reçoit le même jeton ou la même valeur fictive partout (résolution par valeur, déterministe). Datacool compare les valeurs des colonnes de fichiers différents (empreintes à clé, jamais en clair), propose les groupes et signale une jointure cassée (transformations différentes). Créer un groupe aligne catégorie et transformation de tous ses membres.
- **Transformations** : jeton, valeur fictive, tranche (montants), arrondi, facteur (secret par colonne si non fourni), décalage (dates du projet, ou nombre avec décalage donné), généralisation (mois ou année ; ordre de grandeur), suppression, conservation. Chaque transformation numérique indique son impact sur l'analyse ; aucune n'est présentée comme réversible.
- **Valeurs fictives** (Faker, MIT) : déterministes par entité (graine dérivée de la clé de recherche du projet et de l'entité, jamais de la valeur), uniques dans le projet, différentes des valeurs réelles connues ; e-mails en `.example` ; identifiants et téléphones gardent leur forme (préfixe, indicatif), avec de nouveaux chiffres. Restaurables (correspondance versionnée). Le contrôle avant export ignore exactement les valeurs fictives que l'export vient d'écrire, rien d'autre.
- **Reconstruction** : CSV (même délimiteur, UTF-8, cellules qui seraient exécutées comme formules préfixées d'une apostrophe), XLSX neuf et propre (texte écrit comme texte, jamais comme formule ; créateur « Datacool »), JSON de même structure (clés, ordre, types conservés quand la transformation garde un nombre).
- **Clés JSON** : non transformées (c'est la structure). Une clé qui ressemble à un nom ou un identifiant bloque le fichier jusqu'à décision.
- **Restauration** : CSV et JSON (cellule par cellule, structure conservée), en plus du texte, du Markdown et du DOCX ; valeurs fictives restaurées si elles apparaissent telles quelles, signalées.

## Limites

- Téléphones fictifs : forme conservée, aucune plage réservée à la fiction n'est utilisée (non vérifiée pour chaque pays) : un numéro fictif peut exister.
- IBAN et identifiants fictifs : clé de contrôle généralement invalide, volontairement.
- Une seule identité composée par tableau (Prénom + Nom [+ clé]) ; en-tête sur une seule ligne (la première non vide).
- Mise en forme, cellules fusionnées, graphiques et styles non reproduits (reconstruction propre).
- Décalage de dates par projet seulement (pas par entité).
- Pas de suppression d'un groupe de colonnes par API.
