# Modèle de menace (version initiale, phase 2)

À compléter en phase 5. Méthode : actifs, acteurs, menaces, mesures, risque résiduel.

## Actifs

1. Documents originaux et extractions.
2. Coffre : table de correspondance (permet la réidentification).
3. Clé maîtresse.
4. Exports pseudonymisés (sortent volontairement de l'environnement).
5. Réponses d'IA restaurées (de nouveau confidentielles).

## Acteurs

- Utilisateur légitime qui se trompe (export trop large, mauvais projet).
- Personne ayant accès au disque ou à une sauvegarde, sans la clé.
- Page web malveillante ouverte sur le même Mac.
- Document malveillant (archive piégée, contenu actif, instructions cachées).
- Assistant IA ou client MCP qui demande plus que nécessaire.
- Dépendance compromise.

## Menaces et mesures

| Menace | Mesure | État |
|---|---|---|
| Copie du disque ou d'une sauvegarde | Chiffrement applicatif des valeurs et fichiers (ADR 0002), clé hors du disque (trousseau, secret) | fait |
| Réidentification par empreinte de nom | HMAC à clé de projet | fait |
| Corrélation entre projets | Clés de projet distinctes | fait |
| Page web joignant l'API locale | Écoute localhost, filtrage Host (DNS rebinding) | fait |
| Accès réseau non authentifié (serveur) | Jeton obligatoire, comptes de service à portées, HTTPS via Caddy | fait (ADR 0011) ; pas de restriction par projet |
| Exfiltration par le serveur compromis | Réseau Docker interne, pas de route sortante | fait |
| Archive piégée, faux format | Identification par contenu, limites d'archive et de taille | fait |
| Document contenant des instructions | Contenu traité comme donnée, jamais exécuté ni transmis à un LLM distant | principe ; à tester en phase 3 avec le LLM local |
| Injection de formules dans les exports | Neutralisation à l'export | phase 3/4 (piège présent dans la démo) |
| Fuite par les journaux | Liste blanche, codes d'erreur sans texte | fait |
| Fuite par télémétrie | Aucune télémétrie, OpenTelemetry désactivé | fait |
| Valeur sensible non détectée à l'export | Seconde analyse, valeurs connues en clair bloquantes | phase 3/5 |
| Client MCP lisant les originaux | Accès limité à la version protégée, durée, révocation | phase 6 |
| Perte de la clé maîtresse | Sauvegarde chiffrée de la clé | phase 5 — risque actuel : perte définitive des données |
| Dépendance compromise | Verrouillage `uv.lock`, revue des licences | partiel ; audit automatisé phase 5 |
