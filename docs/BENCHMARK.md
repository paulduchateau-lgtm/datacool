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

## ONNX et INT8 (phase 5, 28 nov. 2026)

Export local (`datacool models export-onnx`) : `model.onnx` (fp32, 1,16 Go) et `model_quantized.onnx` (INT8 dynamique, 349 Mo). Même benchmark, même machine, modèle dans son processus enfant (ADR 0019).

| Jeu | multi-v2.1 (PyTorch) | ONNX fp32 | ONNX INT8 | Sans NER |
|---|---|---|---|---|
| A, Nova (57) | 56/57 | 56/57 | 56/57 | 56/57 |
| B, réservé FR (34) | 33/34 | 33/34 | 18/34 | 18/34 |
| C, réservé FR (35) | 33/35 | 33/35 | 13/35 | 13/35 |
| D, réservé EN (29) | 24/29 | 24/29 | 6/29 | 6/29 |

| | PyTorch | ONNX fp32 | ONNX INT8 |
|---|---|---|---|
| Chargement (benchmark) | 10,8 s | 5,3 s | 5,4 s |
| Mémoire maximale du processus du modèle (benchmark) | 3 272 Mo (processus unique, phase 3) | 3 826 Mo | 1 775 Mo |

- ONNX fp32 protège exactement les mêmes mentions que PyTorch, avec des scores identiques sur une phrase de contrôle. Il charge deux fois plus vite mais occupe plus de mémoire.
- INT8 n'apporte rien : il protège autant que l'absence de modèle. Ses scores s'effondrent (0,98 → 0,26 sur un nom complet), presque rien ne passe le seuil de 0,5. Il est écarté.
- Le modèle par défaut reste `gliner_multi-v2.1` (PyTorch). ONNX fp32 peut être choisi par projet (`policy.ner.model = "gliner_multi-v2.1-onnx"`) quand le temps de chargement compte plus que la mémoire (extra `onnx` installé et export fait).

## Volumes (phase 5, 28–29 nov. 2026)

`datacool demo perf <scénario>` : fichiers fictifs générés (Faker, graine fixe), traités par le vrai pipeline dans un projet jetable, modèle PyTorch dans son processus enfant (ADR 0019), un scénario par processus. Le chargement du modèle (10 à 11 s) est mesuré à part et n'entre pas dans le temps de traitement. Mac Apple Silicon.

| Scénario | Contenu | Traitement | Export | Pic processus principal | Pic processus du modèle | Exporté |
|---|---|---|---|---|---|---|
| `pdf_native_10` | PDF texte, 10 pages | 2,1 s | 0,0 s | 223 Mo | 3 844 Mo | 1/1 |
| `pdf_scanned_50` | PDF scanné, 50 pages (OCR) | 14,2 s | 0,1 s | 505 Mo | 3 838 Mo | 1/1 |
| `docx_100` | DOCX, 1 200 paragraphes | 25,8 s | 0,9 s | 233 Mo | 3 840 Mo | 1/1 |
| `project_50` | 50 DOCX de 24 paragraphes | 25,3 s | 3,7 s | 282 Mo | 3 765 Mo | 50/50 |
| `csv_10k` | CSV, 10 000 lignes | 157,3 s | 12,0 s | 595 Mo | 3 842 Mo | 1/1 |
| `xlsx_sheets` | XLSX, 3 feuilles de 5 000 lignes | 207,1 s | 15,0 s | 781 Mo | 3 836 Mo | 1/1 |
| `csv_100k` | CSV, 100 000 lignes (13,8 Mo) | 4 532,9 s | 393,1 s | 3 684 Mo | 3 842 Mo | 0/1 |

- Le processus du modèle monte à environ 3,8 Go pendant un traitement, contre 2,6 Go au repos une fois chargé (ADR 0019). C'est le chiffre à prévoir pour la mémoire du poste.
- Avant le processus enfant, un seul processus montait à 2,7–3,4 Go sur les mêmes scénarios (`csv_10k` 168,9 s, `xlsx_sheets` 229,5 s, `project_50` 26,6 s, `docx_100` 34,4 s). Les temps actuels sont du même ordre, un peu meilleurs : le tube ne coûte pas de temps visible.
- **Les tableurs sont lents.** Le CSV de 100 000 lignes prend 75 min, presque trois fois plus que dix fois le CSV de 10 000 lignes : le temps croît plus vite que le volume. Le processus principal monte alors à 3,7 Go.
- Ce CSV a été traité mais **retenu par le contrôle avant export** (0 fichier exporté). La cause n'a pas été recherchée (une nouvelle exécution prend 80 min). Le contrôle a joué son rôle : rien n'est sorti.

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
- Centaines de documents, PDF de centaines de pages (les volumes mesurés sont au-dessus).
- Cause du blocage à l'export du CSV de 100 000 lignes.
