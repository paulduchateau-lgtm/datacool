# ADR 0024 — Modèle GLiNER obtenu au premier lancement de l'application

Statut : accepté (1er déc. 2026), choix de Paul. Complète les ADR 0008 et 0023. Introduit une exception écrite à la règle « aucun appel réseau sortant à l'exécution ».

## Contexte

Le modèle `gliner_multi-v2.1` (1,1 Go) est aujourd'hui téléchargé depuis Hugging Face par `datacool models download`, que lance le script d'installation. L'application Mac (ADR 0023) n'a pas de script d'installation. Trois façons ont été étudiées : modèle dans l'image disque (1,3 à 1,5 Go à chaque mise à jour), pack importé à la main seulement, téléchargement par l'application. L'extension Chrome télécharge déjà son modèle au clic, empreinte vérifiée (ADR 0021, point 9).

## Décision

1. **Seule connexion sortante de l'application : le téléchargement du modèle, au clic de l'utilisateur.** Un écran le propose au premier lancement et reste accessible ensuite. Jamais de téléchargement automatique, jamais pendant un traitement, aucune autre requête (pas de vérification de version, pas de télémétrie).
2. **Une archive publiée par Datacool.** Le dossier produit par `datacool models download` (poids safetensors, fichiers de l'encodeur, `tokenizer.json`, `datacool_model.json`, licences) est empaqueté en une archive et publié comme fichier d'une release GitHub du dépôt Datacool. L'adresse, la taille et l'empreinte SHA-256 de l'archive sont écrites dans le code de l'application (`ner/catalog.py`). Une nouvelle archive passe par une nouvelle version de l'application.
3. **Vérification avant usage.** Taille et empreinte sont contrôlées avant l'extraction ; une archive non conforme est supprimée. L'extraction refuse les chemins absolus, les `..` et les liens, se fait dans un dossier `.part`, puis le dossier est renommé, comme `download.py` aujourd'hui. Le chargement reste hors ligne et en safetensors seulement (ADR 0008).
4. **Téléchargement dans un processus à part**, lancé en `spawn` sans aucune variable `DATACOOL_*`, comme le processus GLiNER (ADR 0019). Il ne reçoit que l'adresse fixée et le dossier des modèles. Le processus qui détient la clé maîtresse ne se connecte jamais.
5. **Import hors ligne.** La même archive, choisie sur le disque, passe les mêmes vérifications. C'est la voie des postes sans accès à Internet.
6. **Sans modèle, rien ne change dans les garanties** : mode dégradé de l'ADR 0008 (documents en exception `ner_unavailable`, export refusé). L'écran explique pourquoi et propose le téléchargement ou l'import.
7. **Licences** : modèle sous Apache 2.0, encodeur mDeBERTa sous MIT. Leurs textes sont dans l'archive et cités dans `NOTICE`.
8. **Publication de l'archive** : construite par `datacool models archive <fichier.tar>`, publiée par Paul (action publique).

## Mise en œuvre (1er déc. 2026)

- `datacool/ner/archive.py` : archive tar non compressée, reproductible (dates, propriétaires et droits fixes, chemin de l'encodeur remplacé par `encoder`). Deux constructions depuis un modèle téléchargé le même jour donnent la même empreinte. Extraction : filtre `data` de tarfile, en plus du contrôle de chaque entrée (fichier ou dossier sous `<nom>/`), dans un dossier `.part` renommé à la fin. L'archive reçue est supprimée dans tous les cas.
- `datacool/ner/catalog.py`, `ARCHIVES` : `gliner_multi-v2.1-443d26d6.tar`, 1 176 197 120 octets, SHA-256 `77786922b7a2e9d4b3eddcd8adf50b3a8908b03e602c4a48e5853dd6864b6bd5`, adresse prévue `https://github.com/paulduchateau-lgtm/datacool/releases/download/model-gliner_multi-v2.1-443d26d6/gliner_multi-v2.1-443d26d6.tar`.
- `datacool/ner/installer.py` : le processus enfant n'accepte que `https` vers `github.com`, `objects.githubusercontent.com` et `release-assets.githubusercontent.com`, à chaque redirection, et s'arrête au-delà de la taille attendue.
- API : `GET /api/v1/models/{name}`, `POST …/download`, `…/cancel`, `…/import` (portée admin, mode Mac seulement). Interface : encart en tête de page tant que le modèle manque (`ModelSetup.tsx`), en six langues.

Vérifié : 21 tests (archive hostile avec la bonne empreinte, mauvaise taille ou empreinte, hôtes refusés, enfant sans variable `DATACOOL_*`, annulation, import par l'API, refus en mode serveur) ; import de la vraie archive de 1,2 Go dans l'application gelée, puis détection GLiNER ; téléchargement réel par `fetch` d'un fichier de release GitHub existant (redirection vers le stockage de GitHub acceptée, plafond de taille appliqué). Pas vérifié : le téléchargement de l'archive du modèle elle-même, qui n'est pas encore publiée (l'adresse répond 404).

## Règle amendée

`CLAUDE.md`, « Aucun appel réseau sortant à l'exécution » : sauf le téléchargement du modèle, au clic, empreinte vérifiée (ADR 0021 pour l'extension, présent ADR pour l'application Mac). Le mode serveur et les scripts gardent le téléchargement à l'installation.

## Alternatives écartées

- **Modèle dans l'image disque** : aucune connexion, mais 1,1 Go de plus à chaque mise à jour, signé et notarisé à chaque fois.
- **Import manuel seulement** : plus difficile à expliquer à un utilisateur non technique ; gardé comme voie de secours.
- **Téléchargement direct depuis Hugging Face** : plusieurs fichiers, une source tierce qui peut changer d'adresse, et la conversion du tokenizer faite chez l'utilisateur par transformers. L'archive est vérifiée d'un seul tenant.
