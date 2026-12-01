# ADR 0023 — Studio distribué comme application Mac

Statut : accepté (1er déc. 2026), choix de Paul à l'issue de l'étude de faisabilité du même jour. Windows fera l'objet d'un ADR à part.

## Contexte

Studio s'installe aujourd'hui par `scripts/install-mac.sh` : il faut uv, Node.js et le Terminal. Le site renvoie vers le README. Paul veut une application qu'un non-développeur installe comme une autre.

L'étude a comparé PyInstaller, Briefcase, une coquille Tauri ou Electron, une fenêtre pywebview et le statu quo. Elle a mesuré 1,0 Go de dépendances Python sur ce Mac (dont torch, 595 Mo) et 1,1 Go pour le modèle GLiNER.

## Décision

1. **Mac Apple Silicon seulement** pour la première version. Les Mac Intel sont exclus : torch ne publie plus pour eux. Windows viendra ensuite.
2. **PyInstaller, en mode dossier**, dans un paquet `Datacool.app` (identifiant `fr.datacool.studio`), livré dans une image disque `.dmg`. Le point d'entrée appelle `multiprocessing.freeze_support()` : le processus GLiNER (ADR 0019) est relancé à partir de l'exécutable gelé, toujours en `spawn`. Les migrations Alembic, l'interface construite et les fichiers de données des bibliothèques sont déclarés comme données du paquet. onnx, onnxruntime et les groupes `demo` et `dev` n'y entrent pas.
3. **Interface dans le navigateur par défaut, avec une icône dans la barre des menus.** Au lancement, l'application démarre le serveur (inchangé : 127.0.0.1:8765, mode `mac`, clé dans le trousseau) puis ouvre l'interface dans le navigateur. L'icône propose « Ouvrir Datacool », la version et « Quitter ». Fermer l'onglet n'arrête rien. « Quitter » arrête le serveur et le processus GLiNER. Une seule instance : si Datacool répond déjà sur le port, un second lancement ouvre seulement le navigateur. Si le port est pris par autre chose, l'application le dit et s'arrête.
4. **Emplacements inchangés** : données et modèle dans `~/Library/Application Support/Datacool/`, clé maîtresse dans le trousseau (service `fr.datacool.app`), exports dans `~/Datacool/Exports`. L'application elle-même ne contient aucune donnée et n'écrit pas dans son paquet. Le chemin de l'interface est lu dans le paquet quand l'application est gelée.
5. **Signature Developer ID et notarisation** de chaque version publiée, avec le runtime durci. Les exceptions au runtime durci dont torch aurait besoin sont établies au premier essai et listées ici, une par une. Le ticket de notarisation est agrafé à l'image disque.
6. **La signature protège l'accès à la clé.** L'élément du trousseau est attaché à la signature de l'application qui le lit. Avec un identifiant d'équipe stable, une mise à jour garde l'accès. Sur un Mac qui utilisait déjà Studio par les scripts, macOS demande une fois d'autoriser la nouvelle application à lire la clé (« Toujours autoriser »).
7. **Mises à jour manuelles.** L'application affiche sa version. L'utilisateur télécharge la nouvelle image disque et remplace l'application. Aucune vérification de version par le réseau. Les migrations s'appliquent au démarrage avec une copie de la base avant chaque montée (comportement existant de `migrate.py`).
8. **Construction par GitHub Actions** sur une machine macOS Apple Silicon : tests, construction de l'interface, PyInstaller, image disque, puis signature et notarisation quand les secrets existent (certificat Developer ID, clé d'API App Store Connect). Une étiquette `studio-vX.Y.Z` crée une release en brouillon ; Paul la publie à la main. Une image non signée n'est publiée que comme aperçu (amendement du 1er déc. 2026, ci-dessous).
9. **Les scripts restent** pour développer et pour le mode serveur (`docs/INSTALL_SERVER.md`).

## Coût

Compte Apple Developer, environ 99 € par an, ouvert et payé par Paul. Tant qu'il n'existe pas, l'application n'est distribuée que comme aperçu non signé (amendement ci-dessous).

## Premier paquet (1er déc. 2026, signature ad hoc, ce Mac)

Construction : `scripts/build-mac-app.sh` (recette `packaging/mac/Datacool.spec`, PyInstaller 6.22, environnement à part `packaging/mac/.venv`).

Mesuré :

- Taille : `Datacool.app` 725 Mo, image disque 207 Mo. Le modèle s'obtient à part (ADR 0024). Mémoire inchangée : 8 Go recommandés.
- Démarrage du serveur : 4 s jusqu'à la première réponse de `/api/v1/health`.
- GLiNER chargé dans le processus enfant de l'application gelée (`--multiprocessing-fork`) : une transmission de texte, chargement compris, en 8 s. Même texte pseudonymisé que dans l'environnement de développement.
- Corpus Nova (9 fichiers, dont le bail scanné lu par Apple Vision) : traité en 11 s, 9 documents prêts, export accepté par le contrôle.
- Second lancement : ouvre le navigateur et s'arrête en 0,2 s. « Quitter » (événement Apple) arrête le serveur, le processus GLiNER et le traqueur de ressources.
- Port 8765 pris par un autre serveur : Datacool ne démarre pas. Le message d'alerte n'a pas été vu à l'écran.

Corrigé en chemin :

- `openpyxl` sert à l'exécution (tableurs) mais n'était déclaré que dans le groupe `demo`. Il est passé dans les dépendances.
- python-docx trouve ses modèles XML par un chemin relatif à ses modules : il est livré en fichiers sources (`module_collection_mode`). Les échecs d'extraction sont désormais journalisés, type et pile seulement (ADR 0018).

Essais faits avec une clé maîtresse en fichier et un dossier de données temporaire : le trousseau n'a pas été touché.

## Encore à vérifier

- Création et lecture de la clé dans le trousseau par l'application, sur un compte utilisateur neuf.
- Exceptions du runtime durci nécessaires à torch, à la première signature Developer ID.
- Notarisation (taille de l'envoi, durée).
- Téléchargement du modèle depuis la release GitHub, une fois l'archive publiée (ADR 0024) ; l'import de l'archive est vérifié dans l'application gelée.

## Amendement du 1er déc. 2026 : aperçu non signé

À la demande de Paul, la version 0.1.0 est publiée avant l'ouverture du compte Apple Developer, comme aperçu :

- image disque à signature ad hoc, construite sur le Mac de Paul (pas encore par la CI), publiée en préversion GitHub `studio-v0.1.0`, empreinte SHA-256 dans les notes ;
- le site datacool.ijen.fr la propose en la présentant comme un aperçu non signé, avec les étapes d'ouverture (Réglages système, Confidentialité et sécurité, « Ouvrir quand même », mot de passe administrateur) ;
- conséquences acceptées : blocage par Gatekeeper au premier lancement, inutilisable sur un Mac où l'utilisateur n'est pas administrateur, nouvelle autorisation du trousseau demandée à chaque version tant que la signature reste ad hoc ;
- non vérifié avant publication : le premier lancement avec la clé créée dans le trousseau (les essais utilisaient une clé en fichier).

Icône : la gélule de la marque (`datacool-brand/svg/datacool-app-icon.svg`) sur la grille des icônes macOS (`packaging/mac/icon/`, `make-icns.sh`), aussi icône du volume de l'image disque.

## Alternatives écartées

- **Tauri ou Electron avec le backend en processus annexe** : deux chaînes de construction de plus ; Electron ajoute environ 150 Mo ; leur principal apport, la mise à jour automatique, suppose un appel réseau.
- **Briefcase** : ses applications démarrent par un lanceur natif, et `multiprocessing` en `spawn` relance `sys.executable`, dont dépend le processus GLiNER. Non vérifié, donc plus risqué que PyInstaller sur ce point.
- **Fenêtre native pywebview** : reportée. Elle s'ajoutera au lanceur sans changer le reste si l'onglet du navigateur gêne à l'usage.
- **Scripts et icône de lancement** : exigent toujours uv, Node.js et le Terminal.
