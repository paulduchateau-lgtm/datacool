# UX_SPEC — Datacool

Source de vérité visuelle : fichier Paper « Cloak » (nom d’origine du produit) (id `01M8GZEHMCGBKFRMY1DP889PXK`).
Maquettes validées par Paul Duchateau le 28 nov. 2026.

| Page Paper | Contenu |
|---|---|
| 01 Directions artistiques | Explorations A, B, C (référence, non maintenues) |
| 02 Direction retenue A + C | Relecture documentaire facultative |
| 03 Design system | Fondations, contrôles, composants de confidentialité |
| 04 Parcours utilisateur | Écrans 01 à 12 (03, 04 et 09 remplacés par le parcours par lot) |
| 05 Corrections et nouveaux états | Comparaison, scan, tableur, politique, réversibilité ; annotations |
| 06 Parcours par lot (principal) | L1 import, L2 bilan, L3 exceptions, L4 modifier l'export, L5 résultat ; rendus 1280 px |
| 07 Intégrations | MCP (M1–M3), navigateur (B1, B2), Finder (F1) |
| 08 Livrables de revue | Écrans corrigés, parcours de bout en bout, garanties |

Les notes beiges en pointillés (« Annotation de conception, hors interface ») ne font pas partie du produit.

## Parcours principal : traitement par lot

Importer → Traitement automatique → Exporter.

- Datacool applique la politique et les contrôles automatiques sans demander de confirmer chaque entité.
- Une personne n'intervient que pour un problème aux conséquences concrètes, avec une résolution collective.
- Bilan : « 31 fichiers prêts, 3 problèmes sur 4 fichiers ». Les fichiers encore en traitement sont affichés à part.
- « Exporter les N fichiers » exporte directement vers le dernier dossier utilisé. « Modifier… » ouvre l'écran d'export (facultatif).
- Les fichiers prêts s'exportent sans attendre la résolution des autres.
- Relecture document par document et comparaison avant/après : outils facultatifs. Une politique peut exiger une relecture humaine.

## Statuts de fichier

« Traité automatiquement », « Contrôles automatiques passés », « Exception à résoudre », « Relu par une personne ».

## Taxonomie unique

| Code | Catégorie | Transformation par défaut | Restauration |
|---|---|---|---|
| PER | Personnes | jeton | depuis le coffre |
| ORG | Organisations | jeton | depuis le coffre |
| PRJ | Projets, noms de code | jeton | depuis le coffre |
| MAIL | Adresses e-mail | jeton | depuis le coffre |
| TEL | Téléphones | jeton | depuis le coffre |
| REF | Identifiants, IBAN compris | jeton | depuis le coffre |
| MNT | Montants | tranche | impossible |
| LOC | Lieux | selon la politique | selon la politique |
| DATE | Dates | selon la politique | selon la politique |

Format des jetons : `[[PER_7F2A91]]`.

## Règles de décision

- Identité incertaine : jeton distinct par défaut, fichier exportable, cohérence limitée signalée au bilan. Rattacher à une personne connue reste facultatif.
- « Ignorer » n'existe pas : « Reporter » ou « Peut rester en clair », toujours avec la portée (mention, document, projet).
- Entrée ne valide jamais un choix incertain sans sélection préalable.
- Pas de confirmation pour une action courante réversible : « Annuler » après coup. Confirmation seulement pour l'irréversible ou un nouvel accès externe.
- Destination et contenu partagé affichés au moment d'un transfert externe.
- Statut compact « Local ▾ » ; au clic : traitement local, état du coffre, accès MCP, séparés.

## Thème

Mission OS : fond blanc, Questa (titres), Inter (interface), Inconsolata (codes, dates), rayons de 10 px, libellés en casse de phrase, pas de points médians.

## Interdits de formulation

- Jamais « Document 100 % sécurisé ».
- Jamais de garantie de conformité RGPD.
- La pseudonymisation n'est pas une anonymisation.
