# Benchmark de détection

Mesuré le 28 nov. 2026 sur un Mac Apple Silicon, OCR Apple Vision, CPU uniquement. Commandes :

```bash
cd backend
uv run datacool demo benchmark ../demo/nova                                  # sans NER
uv run datacool demo benchmark ../demo/nova --model gliner_multi-v2.1        # avec GLiNER
uv run datacool demo benchmark ../demo/nova --model gliner_multi_pii-v1
```

Le pipeline réel tourne (extraction, OCR, détection, propagation) dans un dossier et avec une clé jetables. Toutes les catégories sont détectées pour la mesure. Chaque modèle tourne dans son propre processus (mémoire mesurée séparément). Configuration GLiNER fixée avant la première exécution : étiquettes `person`, `organization`, `project`, seuil 0,5.

## Jeux

| Jeu | Contenu | Statut |
|---|---|---|
| A | Corpus Nova, 5 fichiers (PDF natif et scanné, DOCX, image), 57 mentions | Jeu de réglage : écrit par l'auteur des détecteurs. Non-régression seulement. |
| B | 12 phrases françaises, 34 mentions (`demo/holdout.py`) | Réservé. Écrit avant la mesure des heuristiques. |
| C | 12 phrases françaises, 35 mentions (`demo/holdout_c.py`) | Réservé. Écrit avant la première exécution de GLiNER. |
| D | 10 phrases anglaises, 29 mentions (`demo/holdout_en.py`) | Réservé. Écrit avant la première exécution de GLiNER. |

B, C et D ont maintenant servi à une mesure. Ils ne doivent pas servir à régler les détecteurs : tout réglage futur se mesure sur un nouveau jeu réservé.

Seul réglage fait après une mesure : la priorité des motifs structurels (e-mail, téléphone, IP, URL, clés) sur le modèle, décidée sur le jeu A, où GLiNER coupait une adresse e-mail.

## Résultat principal : mentions protégées

Une mention annotée est **protégée** si une détection la recouvre, quelle que soit sa catégorie ou ses bornes (« Projet Horizon » protège « Horizon »). C'est la mesure qui compte pour la confidentialité.

| Jeu | Sans NER | gliner_multi-v2.1 | gliner_multi_pii-v1 |
|---|---|---|---|
| A, Nova (FR, 57 mentions, jeu de réglage) | 56/57 (98%) | 56/57 (98%) | 56/57 (98%) |
| B, réservé FR (34) | 18/34 (53%) | 33/34 (97%) | 32/34 (94%) |
| C, réservé FR (35) | 13/35 (37%) | 33/35 (94%) | 33/35 (94%) |
| D, réservé EN (29) | 6/29 (21%) | 24/29 (83%) | 24/29 (83%) |

Par catégorie, jeux réservés B+C+D réunis :

| Catégorie | Sans NER | multi-v2.1 | multi_pii-v1 |
|---|---|---|---|
| PER | 10/34 | 34/34 | 34/34 |
| ORG | 5/31 | 30/31 | 29/31 |
| PRJ | 4/9 | 8/9 | 8/9 |
| LOC | 2/5 | 2/5 | 2/5 |
| DATE | 4/6 | 4/6 | 4/6 |
| MNT | 1/2 | 1/2 | 1/2 |
| REF | 7/7 | 7/7 | 7/7 |
| MAIL | 2/2 | 2/2 | 2/2 |
| TEL | 2/2 | 2/2 | 2/2 |

## Mesure stricte (catégorie et bornes exactes)

| Jeu | Sans NER | gliner_multi-v2.1 | gliner_multi_pii-v1 |
|---|---|---|---|
| A | 56/57, 0 en trop | 53/57, 10 en trop | 53/57, 15 en trop |
| B | 19/34, 1 en trop | 33/34, 1 en trop | 31/34, 2 en trop |
| C | 13/35, 0 en trop | 33/35, 1 en trop | 32/35, 2 en trop |
| D | 6/29, 0 en trop | 21/29, 2 en trop | 21/29, 2 en trop |

« En trop » sur le jeu A : surtout des fonctions (« directeur industriel » pris pour une personne), des titres (« BAIL COMMERCIAL », « Comité de pilotage ») et des bornes différentes (« Projet Horizon »). Ces faux positifs sur-protègent ; ils ne laissent rien fuir mais remplacent du texte utile.

## Coûts

| | Sans NER | multi-v2.1 | multi_pii-v1 |
|---|---|---|---|
| Chargement du modèle | — | 10.8 s | 10.6 s |
| Mémoire maximale du processus | 343 Mo | 3272 Mo | 3832 Mo |
| Temps de traitement, jeu A (5 fichiers, OCR compris) | 0.9 s | 1.3 s | 1.4 s |
| Temps de traitement, jeux B+C+D (34 phrases) | 0.3 s | 1.4 s | 1.4 s |

## Faux négatifs restants avec gliner_multi-v2.1 (mentions non protégées)

- A : LOC 'Bègles'
- B : ORG 'Logidis'
- C : DATE 'janvier', LOC 'Stockholm'
- D : DATE 'March 4, 2026', LOC 'Leeds', MNT '$1,250,000', PRJ 'Driftwood', LOC '1420 Harbor Street, Oakland, CA 94607'

## Lecture

- GLiNER fait passer la protection des jeux réservés français de 37–53 % à 94–97 %, et de 21 % à 83 % en anglais.
- `gliner_multi-v2.1` est retenu : protection égale ou meilleure que `gliner_multi_pii-v1`, moins de faux positifs, poids publiés en safetensors.
- Les manques restants : règles centrées sur le français (dates, montants en dollars, adresses anglaises), quelques mots isolés (« Logidis », « Driftwood »), lieux sans contexte (« Leeds », « Stockholm », LOC n'est pas demandé au modèle).
- **Ces jeux restent petits (98 mentions réservées).** Les pourcentages varient de plusieurs points pour une mention. Ils indiquent un ordre de grandeur, pas une garantie. Un corpus fictif plus large, proche des documents réels des utilisateurs, reste nécessaire.
- Aucune mesure ne prouve l'absence de fuite : le contrôle avant export et la relecture restent nécessaires.

## Non mesuré

- Tesseract (mode serveur) sur ces jeux ; GLiNER dans l'image Docker : chargement et inférence vérifiés, pas le benchmark complet.
- Gros volumes (centaines de documents, PDF de centaines de pages).
- ONNX et INT8 (phase 5).
