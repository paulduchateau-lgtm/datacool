# Fiche du Chrome Web Store, français

## Nom

datacool

## Description courte (105 caractères sur 132)

Le Chrome Web Store reprend la description du manifeste (`_locales/fr/messages.json`, générée par `build.mjs`). Rien à saisir.

> Pseudonymise vos messages avant Claude, ChatGPT et Gemini, et remet les vrais noms dans un panneau local.

## Description longue

```text
datacool remplace les noms, e-mails, numéros et identifiants de vos messages par des codes avant qu'ils partent vers Claude, ChatGPT ou Gemini. Quand la réponse revient, le panneau latéral l'affiche avec les vrais noms. La table qui relie chaque code à sa valeur reste chiffrée dans votre navigateur.

Comment ça marche
• Vous écrivez comme d'habitude. À l'envoi, le panneau montre ce qui sera remplacé et ce que le site recevra : « Claire Martin » devient [[PER_5A1B2C]]. Vous envoyez la version protégée ou vous annulez.
• Une variante garde le même code. « Claire », « Martin » ou une faute de frappe sont rattachés au nom déjà vu, et le panneau indique pourquoi.
• La réponse de l'IA s'affiche en clair dans le panneau, pas dans la page du site.
• Sur un autre site (un CRM, une messagerie web), vous activez datacool depuis le panneau. Chrome demande l'accès à ce site seulement, et un bouton « Protéger » apparaît dans les champs de saisie.

Détection des noms
Votre dictionnaire liste les personnes, entreprises et projets à toujours remplacer. En option, un modèle de détection (GLiNER, 580 Mo, téléchargé depuis Hugging Face quand vous le demandez) repère aussi les noms absents du dictionnaire. Il tourne dans le navigateur.

Ce qui reste chez vous
L'extension n'a ni serveur, ni compte, ni télémétrie. Le coffre est chiffré avec une clé dérivée de votre phrase secrète (PBKDF2, AES-256-GCM). En cas de doute, rien ne part : un coffre verrouillé, un panneau fermé ou une zone de saisie introuvable bloquent l'envoi.

Limites
• Texte seulement : les fichiers joints ne sont pas protégés.
• Sans le modèle, un nom absent du dictionnaire part tel quel. Avec le modèle, certains noms peuvent encore passer.
• Ce que vous tapez dans la zone de saisie du site, le site le voit avant l'envoi. Pour un texte sensible, écrivez dans la zone « Rédiger ici » du panneau.
• Sur un site activé, un message envoyé sans cliquer sur « Protéger » part tel quel.

Interface en français, anglais, espagnol, allemand, italien et portugais.

Code source (Apache-2.0) : https://github.com/paulduchateau-lgtm/datacool
Confidentialité : https://datacool.ijen.fr/privacy.html
```
