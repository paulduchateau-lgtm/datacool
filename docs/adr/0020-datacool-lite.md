# ADR 0020 — Datacool Lite, moteur TypeScript compatible avec Studio

Statut : accepté (29 nov. 2026). Complète les ADR 0007 (jetons), 0012 (transmissions) et 0014 (politiques).

## Contexte

Mission OS doit pseudonymiser ce qu'il envoie aux LLM sans nouvelle machine Scaleway : Datacool Studio (Python, GLiNER, 3,7 Go de mémoire) n'y est pas déployé. Une étude du 29 nov. 2026 a montré que :

- l'essentiel du contexte envoyé aux modèles est assemblé côté serveur Mission OS : un moteur dans le seul navigateur ne protège presque rien ;
- le serveur Mission OS (0,5 vCPU, 1 Go) peut porter un moteur déterministe sans coût, pas GLiNER ;
- GLiNER `gliner_multi-v2.1` en ONNX tourne dans Chrome et Safari sur Mac en FP16 (14 entités sur 16 sur un texte de test, 1,5 à 3 Go au pic) ; la version INT8 ne détecte rien (0 sur 16), comme l'avait mesuré `docs/BENCHMARK.md`.

## Décision

1. **Un paquet `@datacool/lite`** dans ce dépôt (`lite/`), en TypeScript, sans dépendance d'exécution, pour Node ≥ 20 et les navigateurs. Il est publié comme archive versionnée (`npm pack`) et consommé comme dépendance : aucun fichier source de Datacool n'est copié dans une autre application.
2. **Studio reste la source de vérité de la détection déterministe.** `lite/scripts/export_from_studio.py` exporte les motifs des règles et des heuristiques, les lexiques et les bornes de tranches dans `lite/src/generated/studio.ts` ; Lite les traduit en expressions JavaScript (`\b`, `\w`, `\d` rendus Unicode comme en Python). Le même script produit `lite/conformance/vectors.json` à partir de Studio ; les tests de Lite doivent les reproduire exactement. Toute modification d'une règle de Studio se propage par `npm run export-studio`.
3. **Même format de jeton** `[[CAT_XXXXXX]]`, mêmes 9 catégories, mêmes clés de résolution, même regex de restauration tolérante, mêmes codes d'anomalie. Les jetons restent aléatoires (ADR 0007). Pour éviter les collisions entre générateurs indépendants, chaque générateur Lite possède une valeur du premier chiffre hexadécimal (Studio garde l'espace entier ; un futur import Studio ↔ Lite devra vérifier les collisions).
4. **Cryptographie par Web Crypto uniquement** : AES-256-GCM au format de Studio (`0x01 ‖ nonce ‖ chiffré‖tag`, AAD liant la valeur à son projet et à sa ligne), index aveugle HMAC-SHA256 comme Studio, clés de projet dérivées par HKDF d'une clé maîtresse de 256 bits et importées non extractibles. Le magasin de correspondances ne voit ni valeur en clair ni clé.
5. **Échec fermé** : une politique `ner: "required"` sans moteur neuronal prêt lève `ner_unavailable`, jamais de repli silencieux. Un identifiant validé, un e-mail, un téléphone ou un secret encore visible après transformation lève `transmission_blocked`. Les secrets sont toujours supprimés.
6. **Moteur neuronal optionnel** derrière l'interface `Recognizer` (`kind: "ner"`, `ready()`), à brancher plus tard (GLiNER FP16 dans un Web Worker, ordinateur seulement).

## Ce que Lite ne fait pas (v0.1)

- Pas de NER intégré ; pas de propagation des valeurs déjà vues (seul le dictionnaire couvre les noms) ; pas de décalage de dates (`shift`), qui demande la clé `lookup` de Studio ; pas de données structurées ni de valeurs fictives.
- Pas d'échange de correspondances avec Studio : il faudra une route d'export et d'import chiffrés (nouvel ADR).

## Alternatives écartées

- **Jetons déterministes (HMAC tronqué)** : permettrait de générer hors ligne les jetons de Studio, mais contredit l'ADR 0007 et expose aux attaques par dictionnaire si la clé fuit.
- **Réécrire les règles à la main en TypeScript** : deux sources qui divergent. L'export depuis Studio et les vecteurs de conformité l'évitent.
- **Dépôt séparé** : possible plus tard ; dans ce dépôt, les vecteurs sont régénérés depuis le code Python au même commit.
