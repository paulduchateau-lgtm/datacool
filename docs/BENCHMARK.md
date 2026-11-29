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

## Volumes (phase 5, 29 nov. 2026)

`datacool demo perf <scénario>` : fichiers fictifs générés (Faker, graine fixe), traités par le vrai pipeline dans un projet jetable, modèle PyTorch dans son processus enfant (ADR 0019), un scénario par processus. Le chargement du modèle (9 à 11 s) est mesuré à part et n'entre pas dans le temps de traitement. Mac Apple Silicon.

| Scénario | Contenu | Traitement | Export | Pic processus principal | Pic processus du modèle | Exporté |
|---|---|---|---|---|---|---|
| `pdf_native_10` | PDF texte, 10 pages | 1,9 s | 0,1 s | 219 Mo | 3 961 Mo | 1/1 |
| `pdf_scanned_50` | PDF scanné, 50 pages (OCR) | 14,3 s | 0,1 s | 495 Mo | 3 846 Mo | 1/1 |
| `docx_100` | DOCX, 1 200 paragraphes | 23,4 s | 0,7 s | 244 Mo | 3 839 Mo | 1/1 |
| `project_50` | 50 DOCX de 24 paragraphes | 24,6 s | 1,2 s | 288 Mo | 3 843 Mo | 50/50 |
| `csv_10k` | CSV, 10 000 lignes | 107,2 s | 8,9 s | 622 Mo | 3 845 Mo | 1/1 |
| `xlsx_sheets` | XLSX, 3 feuilles de 5 000 lignes | 154,6 s | 11,4 s | 858 Mo | 3 840 Mo | 1/1 |
| `csv_100k` | CSV, 100 000 lignes (13,8 Mo) | 1 080,4 s | 83,1 s | 3 314 Mo | 3 845 Mo | 1/1 |

- Le processus du modèle monte à environ 3,8 Go pendant un traitement, contre 2,6 Go au repos une fois chargé (ADR 0019). C'est le chiffre à prévoir pour la mémoire du poste.
- Le temps croît maintenant comme le volume : environ 11 ms par ligne de CSV, dont près de la moitié dans le modèle. Le CSV de 100 000 lignes tient en 18 min, sous la durée maximale par défaut d'une tâche (1 h). Son processus principal monte encore à 3,3 Go.

Premier passage, le 28 nov., avant deux corrections : `csv_10k` 157,3 s, `xlsx_sheets` 207,1 s, et surtout `csv_100k` 4 532,9 s de traitement, 393,1 s d'export, fichier retenu au contrôle avant export. Deux causes :

- **Coûts quadratiques.** Les suggestions de rapprochement comparaient chaque organisation à toutes les autres, et chaque nom partiel à tous les noms complets. La recherche des valeurs connues essayait, à chaque début de mot, tous les termes commençant par les deux mêmes lettres : des milliers sur un gros tableau. Les deux passent par un index ; des tests vérifient qu'ils donnent exactement les mêmes résultats qu'avant (`test_suggest_index.py`, `test_term_lookup.py`).
- **Blocage à l'export.** « Pierre Sauvage » n'existait que dans les colonnes prénom et nom. Le commentaire libre d'une autre ligne contenait « pierre sauvage » (deux mots du texte factice). Le contrôle avant export connaissait ce nom composé, la propagation non : elle tourne avant la création des entités. Elle reçoit désormais aussi les identités composées des tableaux. La mention est donc protégée au lieu de bloquer le fichier (`test_a_person_from_two_columns_is_protected_in_free_text_elsewhere`). Ici c'était un faux positif ; dans un vrai commentaire (« rappeler pierre sauvage »), c'aurait été une fuite que seul le contrôle arrêtait.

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

## Réglages de PasteGuard (29 nov. 2026)

PasteGuard (`sgasser/pasteguard`, Apache-2.0) détecte les noms inconnus avec GLiNER `gliner_multi_pii-v1`. Il interroge les étiquettes `person`, `location` et `address`, et ne garde une personne qu'à partir d'un score de 0,99 (0,80 pour les lieux et adresses). Ce sont ses valeurs par défaut documentées. Elles ont été mesurées telles quelles, sans réglage :

```bash
cd backend
uv run --extra ner python -m datacool.demo.gliner_configs <dossier des modèles>
```

Jeux réservés B, C et D, modèle seul : ni règles, ni heuristiques, ni propagation. On isole ainsi ce que le modèle apporte sur les noms inconnus. Une personne compte comme trouvée si une détection la recouvre, comme dans le résultat principal. « En trop » : détections qui ne recouvrent aucune mention annotée, toutes étiquettes confondues.

| Réglage | Personnes trouvées | En trop |
|---|---|---|
| `multi-v2.1`, réglages Datacool (seuil 0,5) | 33/34 | 7 |
| `multi_pii-v1`, réglages Datacool (0,5) | 33/34 | 9 |
| `multi_pii-v1`, réglages PasteGuard (personne ≥ 0,99) | 24/34 | 1 |
| `multi-v2.1`, réglages PasteGuard | 0/34 | 5 |
| `multi_pii-v1`, étiquettes PasteGuard, personne ≥ 0,5 | 33/34 | 2 |

- Au seuil de 0,99, PasteGuard laisse passer 10 personnes sur 34, dont des noms complets (« Ngozi Adeyemi », « Abdelkader Haddad », « Grégoire Vasseur », « Ibrahima Sow ») et des prénoms ou noms seuls (« Olivier », « Lefèvre », « Sam »). En échange, il ne détecte presque rien en trop. Ce compromis évite d'abîmer le texte, au prix de fuites de noms.
- Le seuil ne se transpose pas d'un modèle à l'autre. `multi_pii-v1` donne des scores très hauts : 22 des 37 personnes qu'il propose dépassent 0,99. `multi-v2.1` plafonne à 0,985 sur ces jeux, si bien qu'au seuil de 0,99 il ne retient personne.
- Au seuil de 0,5, les deux modèles trouvent les mêmes personnes (tous deux manquent un « Priya » isolé). L'écart de bruit vient des étiquettes : les faux positifs naissent surtout de `organization` et `project`, que PasteGuard ne demande pas.
- Le choix de `multi-v2.1` est inchangé : poids publiés en safetensors, environ 560 Mo de mémoire en moins, et les organisations sont couvertes.
- Avec 34 personnes, une mention fait varier le résultat d'environ 3 points. Les écarts mesurés ici dépassent largement cette marge.

## Non mesuré

- Tesseract (mode serveur) sur ces jeux ; GLiNER dans l'image Docker : chargement et inférence vérifiés, pas le benchmark complet.
- Centaines de documents, PDF de centaines de pages (les volumes mesurés sont au-dessus).
