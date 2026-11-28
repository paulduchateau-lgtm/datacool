# Limitations connues (fin de phase 2)

## Fonctionnelles

- Aucune extraction, aucun OCR, aucune détection, aucune transformation, aucun export, aucune restauration : phase 3. Les documents sont seulement importés, identifiés et chiffrés.
- Pas d'interface graphique : seule l'API existe. Le frontend du parcours par lot arrive en phase 3.
- Le gabarit de réponse d'IA de la démo ne contient pas encore de jetons réels : ils dépendent du référentiel (phase 3).
- HEIC non pris en charge (hors liste de la spécification), refusé comme format inconnu.

## Sécurité

- Pas de rotation des clés ni de sauvegarde de la clé maîtresse : la perdre rend les données irrécupérables.
- Mode serveur : un jeton unique, sans comptes ni rôles.
- Le texte des exceptions peut apparaître dans les journaux applicatifs locaux (stderr), pas en base.
- Métadonnées en clair dans la base : voir `SECURITY.md`.
- Le chaînage du journal détecte une modification isolée, pas une réécriture complète par quelqu'un qui a l'accès en écriture.

## Vérification

- Le trousseau macOS et les scripts Mac ne sont pas couverts par les tests automatisés.
- L'image Docker a été construite et testée sur arm64 seulement ; amd64 non essayé.
- Aucun benchmark n'a été réalisé.
