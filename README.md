# Datacool

**Français** · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Datacool sert à travailler avec une IA externe (ChatGPT, Claude, Mistral…) sur des documents confidentiels sans lui transmettre les noms, coordonnées, numéros et montants qu'ils contiennent.

Il tourne sur votre machine ou sur votre serveur. Il remplace chaque information sensible par un jeton et garde la correspondance chiffrée chez vous. Une fois la réponse de l'IA revenue, il remet les vraies valeurs à la place des jetons.

```
Avant   Réunion du 12 mars avec Claire Moreau (Nova Industrie), IBAN FR76 3000 6000 0112 3456 7890 189.
Envoyé  Réunion du 12 mars avec [[PER_3F9A1C2B]] ([[ORG_81D04E77]]), IBAN [[REF_C02B5A19]].
Retour  [[PER_3F9A1C2B]] doit valider l'avenant avant la fin du mois.
Restauré  Claire Moreau doit valider l'avenant avant la fin du mois.
```

Les jetons restent les mêmes d'un document à l'autre dans un même projet : l'IA peut suivre qui fait quoi sans savoir de qui il s'agit.

> La pseudonymisation réversible n'est pas une anonymisation. Datacool réduit ce qui sort de votre environnement ; il ne garantit pas la conformité RGPD et ne repère pas tout (voir [Limites](#limites)).

## Deux produits

| | Pour quoi | Où | Démarrer |
|---|---|---|---|
| **Datacool Studio** | Les documents : PDF, Word, tableurs, scans. Vous déposez, relisez le référentiel, exportez la version protégée, puis restaurez la réponse. | Sur votre Mac ou votre serveur | [Installer en local (Mac)](#installer-en-local-mac) |
| **Datacool pour Chrome** | Les conversations dans Claude, ChatGPT et Gemini, et tout champ de saisie d'un site que vous activez. Chaque message est relu dans un panneau latéral avant de partir, et la réponse s'y affiche avec les vrais noms. | Dans votre navigateur | [`extension/README.md`](extension/README.md) · [Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) |

Les deux utilisent le même format de jetons et les mêmes règles de détection. Le moteur de l'extension, **Datacool Lite** ([`lite/`](lite/README.md)), est une bibliothèque TypeScript sans dépendance que d'autres applications peuvent intégrer : Mission OS s'en sert côté serveur.

La suite de ce document décrit Studio ; l'extension a son propre [README](extension/README.md). Les interfaces des deux produits existent en français, anglais, espagnol, allemand, italien et portugais, selon la langue du navigateur.

## Comment ça marche (Studio)

1. Import des PDF (texte ou scanné), DOCX, TXT, Markdown, images, CSV, XLSX et JSON. Le format est reconnu d'après le contenu du fichier, quelle que soit son extension, et chaque fichier est chiffré dès son arrivée.
2. Détection, par plusieurs moteurs qui se complètent : règles et validateurs (IBAN, SIREN, e-mails, téléphones…), le modèle GLiNER exécuté en local pour les noms de personnes et d'organisations, un dictionnaire propre au projet, puis la propagation des valeurs déjà connues.
3. Constitution du référentiel : chaque personne, organisation ou numéro devient une entité avec un jeton unique. Les variantes probables (« C. Moreau », « Moreau » seul) sont proposées au rattachement, et vous décidez.
4. Export contrôlé. Une seconde analyse relit chaque fichier pseudonymisé et retient ceux qui contiennent encore une valeur suspecte. Si le moteur de détection est indisponible, rien ne sort.
5. Restauration : vous collez la réponse de l'IA : les jetons du projet sont remplacés par les vraies valeurs, localement. Les jetons inconnus ou altérés sont signalés.

Pour les tableurs, des règles par colonne permettent de choisir la transformation : jeton, valeur fictive, tranche de montant, décalage de date, suppression ou conservation.

Tout passe par une API HTTP (`/api/v1`). L'interface web n'en est qu'un client, ce qui permet à une autre application de faire appel à Datacool comme à un service privé.

## Stack

| Couche | Choix |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, SQLite, migrations Alembic |
| Détection | GLiNER `gliner_multi-v2.1` (local, hors ligne), règles et validateurs maison |
| OCR | Apple Vision sur Mac, Tesseract en conteneur |
| Chiffrement | AES-256-GCM (bibliothèque `cryptography`), une clé par projet, protégée par une clé maîtresse rangée dans le trousseau macOS ou dans un fichier secret |
| Interface | React, Vite, Tailwind, servie par l'API sur le même port |
| Outils | uv (Python), npm (interface), pytest |
| Déploiement serveur | Docker, Caddy (HTTPS) |

Aucun appel à un LLM externe, aucune télémétrie, aucune police ni aucun script chargé depuis Internet.

## Installer en local (Mac)

Prérequis : un Mac Apple Silicon avec 8 Go de mémoire, [uv](https://docs.astral.sh/uv/) et Node.js.

```bash
brew install uv node
```

```bash
scripts/install-mac.sh
```

```bash
scripts/start-mac.sh
```

L'installation télécharge Python 3.12, les dépendances et le modèle GLiNER (environ 1,2 Go). Ensuite, Datacool fonctionne sans Internet.

Ouvrez http://127.0.0.1:8765. La documentation interactive de l'API est sur http://127.0.0.1:8765/api/v1/docs. Datacool n'écoute que sur 127.0.0.1.

Le modèle GLiNER (environ 2,6 Go en mémoire) n'est chargé qu'à la première détection et se décharge après 15 minutes sans usage ; la détection qui suit attend environ 10 s.

Au premier démarrage, une clé maîtresse est créée dans le trousseau macOS (service `fr.datacool.app`). **Sans elle, les projets sont illisibles.** Les données sont dans `~/Library/Application Support/Datacool/`.

Détails et dépannage : [`docs/INSTALL_MAC.md`](docs/INSTALL_MAC.md). Installation serveur (Linux, Docker) : [`docs/INSTALL_SERVER.md`](docs/INSTALL_SERVER.md).

### Essayer avec le corpus fictif

Le dépôt contient un jeu de documents inventés (société Nova Industrie : contrat, compte rendu, export CRM, bail scanné…) avec des pièges volontaires, décrits dans `demo/nova/TRAPS.md`.

```bash
cd backend && uv run datacool demo load ../demo/nova
```

Ouvrez ensuite le projet dans l'interface, lancez le traitement, relisez le référentiel puis exportez.

### Développer

```bash
cd backend && uv sync --group demo --extra ner
```

```bash
cd backend && DATACOOL_MODE=mac uv run --extra ner datacool serve
```

Pour modifier l'interface avec rechargement à chaud, lancez Vite dans un second terminal (http://127.0.0.1:5173, l'API est jointe par le proxy de Vite). Le serveur doit alors accepter cette origine : ajoutez `DATACOOL_ALLOWED_ORIGINS='["http://127.0.0.1:5173"]'` à la commande précédente.

```bash
cd frontend && npm ci && npm run dev
```

Tests (sans accès réseau sortant) :

```bash
cd backend && uv run pytest
```

La commande `uv run datacool --help` liste le reste : sauvegardes, rotation des clés, comptes de service, modèles, mesures de performance.

## Limites

- La détection est imparfaite : sur nos jeux fictifs, elle repère 83 à 97 % des mentions protégées selon le jeu (`docs/BENCHMARK.md`). Ce qui n'est détecté par aucun moteur sort en clair : relisez le référentiel avant d'exporter.
- Une fonction, un lieu ou un chiffre conservé peut suffire à reconnaître quelqu'un (identification indirecte).
- La perte de la clé maîtresse rend les données irrécupérables. Sa sauvegarde et sa rotation sont des procédures manuelles.
- Pas encore vérifiés en conditions réelles : installation sur un Mac vierge, image amd64, déploiement Scaleway.
- Extension Chrome : elle ne protège que le texte (un fichier joint par le bouton du site part tel quel). Sans son modèle de détection, un nom absent du dictionnaire et sans forme reconnaissable part en clair.

Liste complète : [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md). Avancement par phase : [`ROADMAP.md`](ROADMAP.md).

## Documentation

| Fichier | Contenu |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Modules, modèle de données, API |
| [`SECURITY.md`](SECURITY.md), [`THREAT_MODEL.md`](THREAT_MODEL.md) | Mesures de sécurité, modèle de menace |
| [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md), [`docs/openapi-v1.json`](docs/openapi-v1.json) | Contrats de l'API v1 |
| [`docs/BENCHMARK.md`](docs/BENCHMARK.md) | Mesures de détection et de performance |
| [`docs/DEPLOY_SCALEWAY.md`](docs/DEPLOY_SCALEWAY.md) | Déploiement comme service privé |
| [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md) | Dépendances et licences |
| [`docs/adr/`](docs/adr/) | Décisions d'architecture |
| [`extension/README.md`](extension/README.md) | Extension Chrome : installation, usage, tests (ADR 0021, 0022) |
| [`lite/README.md`](lite/README.md) | Datacool Lite, le moteur TypeScript (ADR 0020) |
| [`PRODUCT_SPEC.md`](PRODUCT_SPEC.md), [`UX_SPEC.md`](UX_SPEC.md) | Spécification produit, décisions UX |
| [`TEST_PLAN.md`](TEST_PLAN.md) | Ce que couvrent les tests |

## Licence

Apache 2.0, voir [`LICENSE`](LICENSE) et [`NOTICE`](NOTICE). Le modèle GLiNER, téléchargé à l'installation, a sa propre licence (Apache 2.0).
