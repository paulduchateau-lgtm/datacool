# ADR 0008 — Moteur de reconnaissance des noms : GLiNER

Statut : accepté (phase 3, 28 nov. 2026)

## Décision

- Moteur principal : `urchade/gliner_multi-v2.1` (Apache-2.0, multilingue), révision épinglée `443d26d6`. Comparé à `gliner_multi_pii-v1` sur les mêmes jeux : rappel égal ou meilleur, moins de faux positifs, poids publiés en safetensors (`docs/BENCHMARK.md`).
- Exécution locale uniquement, CPU sur Linux (torch CPU) et sur Mac. Le hub est forcé hors ligne avant tout import.
- Téléchargement à l'installation (`datacool models download`, `scripts/install-mac.sh`, construction de l'image Docker), jamais pendant un traitement. Les fichiers de l'encodeur (mDeBERTa, MIT) sont copiés à côté du modèle et le tokenizer rapide est construit une fois ; le chargement ne contacte jamais le hub.
- Safetensors uniquement. Un modèle publié en pickle (`pytorch_model.bin`) est converti une fois avec `torch.load(weights_only=True)`, qui refuse tout objet exécutable ; seule la copie convertie est chargée.
- Modèle chargé une fois, partagé par toutes les tâches, inférence sérialisée par un verrou. Depuis l'ADR 0019, il tourne dans un processus enfant démarré à la première détection et arrêté après une période d'inactivité.
- Interface `EntityRecognizer` (`analyze`, `analyze_batch`) : GLiNER en est une implémentation ; un autre moteur pourra le remplacer sans toucher au pipeline.
- Étiquettes, modèle et seuil configurables par projet (`policy.ner`), avec des catégories métier libres associées à la taxonomie (`"site industriel": "LOC"`).
- Textes longs : fenêtres de 180 mots avec 40 mots de chevauchement ; positions ramenées au texte d'origine, doublons du chevauchement fusionnés (meilleur score).
- Consolidation : les motifs structurels et validés (e-mail, téléphone, IP, URL, clés, IBAN/SIREN valides) gardent toujours la priorité sur le modèle ; constaté sur Nova, où GLiNER coupait une adresse e-mail en personne et organisation.
- spaCy n'est pas utilisé comme moteur principal ; il pourra être proposé comme moteur léger complémentaire.

## Mode dégradé

Si la politique exige le modèle et qu'il est absent ou ne se charge pas :

- aucune bascule silencieuse vers les heuristiques ;
- chaque document détecté sans le modèle passe en exception (`ner_unavailable`), avec pour seules actions « relancer la détection » ou « exclure le fichier » ;
- l'export écarte ces documents même si le problème a été masqué (défense en profondeur) ;
- `/api/v1/health` et le bilan signalent le mode dégradé et sa raison.

## Coûts mesurés (Mac Apple Silicon, 28 nov. 2026)

Chargement : environ 11 s. Mémoire maximale du processus : 3,3 Go. Inférence : environ 0,05 s par phrase courte. Image Docker : voir `docs/INSTALL_SERVER.md`.

## À étudier ensuite

Export ONNX et quantification INT8 : mesurés en phase 5 (ADR 0019, `docs/BENCHMARK.md`). Aucun des deux n'est adopté par défaut.
