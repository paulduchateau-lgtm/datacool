# ADR 0007 — Détection, référentiel et restauration

Statut : accepté (phase 3, 28 nov. 2026)

## Décision

- Détection par niveaux, chaque moteur derrière l'interface `Recognizer` :
  1. règles déterministes avec validateurs (IBAN mod 97, Luhn pour SIREN/SIRET, clé NIR, clé TVA, IPv4) ;
  2. GLiNER (ADR 0008), complété par des heuristiques françaises (civilité, initiale, prénom connu + nom, formes juridiques, « Projet X », adresses) ;
  3. LLM local : non fait ;
  4. dictionnaire du projet (termes chiffrés dans le coffre) ;
  5. consolidation (confiance puis longueur), puis propagation des valeurs déjà détectées à tous les documents du projet.
- Résolution : seules les normalisations sans perte sont automatiques (casse, accents, espaces, forme juridique, format de téléphone). Initiales, nom seul, abréviations : entité distincte et suggestion, jamais de fusion sans décision humaine.
- Pseudonymes aléatoires `[[PER_7F2A91]]`, uniques par projet, jamais dérivés de la valeur.
- Table `mappings` en ajout seul, versionnée : un export fige une version ; la restauration lit la ligne la plus récente de version inférieure ou égale. Un rattachement ultérieur ne casse pas un ancien export.
- Secrets d'authentification toujours supprimés, sans correspondance. Montants en tranche : non restaurables, et la restauration le dit.
- Décalage de dates : même décalage pour tout le projet, dérivé de la clé de recherche (HMAC), jamais stocké.
- Export reconstruit depuis les fragments (jamais depuis le fichier d'origine), puis seconde analyse : une valeur protégée ou un identifiant validé restant bloque le fichier, les autres s'exportent.

## Limite assumée

Le contrôle avant export ne peut pas rattraper un nom que rien n'a détecté. Les heuristiques seules ont un rappel faible : le niveau 2 est assuré par GLiNER (ADR 0008), les heuristiques restent un complément.
