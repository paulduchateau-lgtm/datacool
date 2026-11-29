# Modèle de menace

Version phase 5, 28 nov. 2026. Méthode : actifs, acteurs, menaces, mesures, preuve, risque résiduel. « Testé » renvoie à un test automatisé (`TEST_PLAN.md`) ; « vérifié » à une vérification manuelle datée ; « principe » à une mesure de conception non testée isolément.

## Actifs

1. Documents originaux, extractions, archives d'export (chiffrés par projet).
2. Référentiel : entités, alias, correspondances (permettent la réidentification).
3. Clé maîtresse (trousseau macOS ou fichier secret) et clés de projet.
4. Sorties pseudonymisées (quittent volontairement l'environnement).
5. Réponses d'IA restaurées (de nouveau confidentielles).
6. Jetons des comptes de service.

## Acteurs

- Utilisateur légitime qui se trompe (mauvaise règle, export trop large, mauvais projet).
- Personne ayant accès au disque, au volume ou à une sauvegarde, sans la clé maîtresse.
- Page web malveillante ouverte sur le même Mac.
- Application cliente compromise ou trop curieuse (compte de service).
- Document malveillant (XML piégé, archive démesurée, formule, contenu actif, instructions cachées).
- Fournisseur de LLM externe (reçoit les sorties pseudonymisées).
- Dépendance compromise.

## Menaces, mesures, preuve

| Menace | Mesure | Preuve |
|---|---|---|
| Copie du disque ou d'une sauvegarde | Chiffrement applicatif AES-256-GCM des valeurs et fichiers ; clé hors du disque ; sauvegardes sans la clé | testé (absence de clair dans base, WAL, fichiers, archives) |
| Clé maîtresse compromise ou ancienne | Rotation en deux temps, reprise après interruption ; rotation de la clé de données d'un projet | testé (ADR 0017) |
| Perte de la clé maîtresse | Sauvegarde de la clé hors de l'hébergeur, procédure écrite | procédure seulement (`docs/DEPLOY_SCALEWAY.md`) ; perte = données irrécupérables |
| Réidentification par empreinte | HMAC à clé de projet, jamais de hash simple | testé |
| Corrélation entre projets | Clés et pseudonymes propres à chaque projet | testé |
| Page web joignant l'API locale | Écoute localhost, filtrage Host, en-tête anti-CSRF obligatoire, origine vérifiée | testé |
| Accès non authentifié (serveur) | Comptes de service à jeton, portées par route (échec fermé), HTTPS | testé |
| Application cliente trop curieuse | Portées séparées (`transmit` ne lit aucune valeur) ; comptes limités à des projets ; identifiants externes visibles par leur seule source | testé (ADR 0011, 0013, 0018) |
| Exfiltration par un serveur compromis | Conteneur sans route sortante, lecture seule, sans capacités | vérifié le 28 nov. 2026 (arm64) |
| Valeur sensible non détectée | Règles, GLiNER, dictionnaire, propagation, seconde analyse bloquante | mesuré (`docs/BENCHMARK.md`) ; testé sur le corpus Nova (aucune des 53 valeurs connues exportée) |
| Moteur de détection indisponible | Mode dégradé : export et transmission refusés, sans contournement | testé |
| Fichier masqué, métadonnées, commentaires | Reconstruction depuis le contenu analysé seulement | testé |
| Injection de formules | Préfixe en CSV, texte forcé en XLSX | testé |
| XML hostile (entités externes, expansion) | defusedxml (openpyxl), entités non résolues (python-docx), lxml limité | testé |
| Archive démesurée, faux format | Identification par contenu, limites d'entrées, de taille et de ratio | testé |
| Traitement sans fin | Durée maximale par tâche | testé |
| Document contenant des instructions | Contenu traité comme donnée ; aucun LLM n'est appelé | principe (pas de LLM dans Datacool) |
| Fuite par les journaux | Journal d'activité en liste blanche ; journaux applicatifs sans message d'exception | testé |
| Fuite par télémétrie ou ressources distantes | Aucune télémétrie ; polices et scripts locaux | testé (FastAPI) ; vérifié (interface) |
| Conservation excessive | Durée de conservation par projet appliquée chaque jour | testé |
| Rejeu d'une requête | `Idempotency-Key`, réponses chiffrées 24 h | testé |
| Valeurs restaurées laissées côté serveur | Restauration jamais conservée, ni en base ni en idempotence | testé |
| Dépendance vulnérable | Versions verrouillées ; audit pip-audit et npm audit | vérifié le 28 nov. 2026 (aucune vulnérabilité connue) |
| Modèle NER piégé | Révision épinglée, safetensors uniquement, hub hors ligne | testé (chargement hors ligne) |
| Processus NER compromis ou bavard | Processus enfant `spawn` sans mémoire héritée, variables `DATACOOL_*` retirées, connexions sortantes refusées, codes d'erreur seulement (ADR 0019) | testé (`test_ner_process.py`) |

## Risques résiduels acceptés ou ouverts

- **Rappel de détection imparfait** : 83 à 97 % des mentions protégées sur de petits jeux réservés. Une mention manquée sort en clair, et la seconde analyse ne voit pas ce que rien n'a détecté.
- **Identification indirecte** : contexte, fonctions et chiffres conservés peuvent suffire à identifier quelqu'un. Pas de LLM local pour la repérer.
- **Utilisateurs nominatifs** : il n'y en a pas, les comptes de service identifient des applications. En mode Mac, l'utilisateur local a tous les droits.
- **Clé de recherche jamais tournée** (ADR 0017).
- **Rotation et sauvegarde de la clé maîtresse** : procédures manuelles.
- **Valeurs fictives** : un téléphone fictif peut exister.
- **Non testé en conditions réelles** : image amd64, déploiement Scaleway, Mac vierge.
