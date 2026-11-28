# ADR 0013 — Entités identifiées par une application cliente

Statut : accepté (phase 3.1, étape 6, 28 nov. 2026)

## Contexte

Une application cliente (Mission OS) est la source de vérité de ses entités métier (personnes, clients, missions). Datacool est la source de vérité de leurs pseudonymes. Il faut relier les deux sans que Datacool lise l'application cliente, et sans fusion hasardeuse.

## Décision

- `PUT /api/v1/projects/{p}/entities/external/{source}/{external_id}` (portée `registry:write`) : l'application pousse `category`, `value`, `aliases`. Idempotent : le même couple (`source`, `external_id`) désigne toujours la même entité et le même pseudonyme.
- Identifiant externe **chiffré** au repos (il peut être révélateur, par exemple une adresse e-mail), retrouvé par empreinte à clé (HMAC du projet).
- **Valeur déjà connue** de Datacool (vue dans un document ou une transmission) et pas encore liée à cette source : l'entité existante est rattachée, son pseudonyme est conservé.
- **Homonymes** : si l'entité correspondant à la valeur est déjà liée à un autre identifiant de la même source, une entité distincte est créée, avec son propre pseudonyme. La réponse le signale (`homonym_of`) : une mention de cette valeur dans un texte reste attribuée à la première entité, faute de pouvoir les distinguer automatiquement.
- **Renommage** (nouvelle valeur pour un même identifiant) : même pseudonyme ; nouvelle ligne de correspondance dans la version courante (les anciennes versions restaurent l'ancienne valeur) ; l'ancienne valeur devient un alias validé.
- **Alias poussés** : validés (l'application en répond). Un alias égal à la valeur d'une autre entité est refusé et compté (`alias_conflicts`), jamais appliqué.
- Valeurs et alias poussés sont recherchés dans les documents et les transmissions, même jamais vus auparavant.
- `DELETE` détache l'identifiant ; l'entité et son pseudonyme restent restaurables pour le passé.
- **Visibilité** : dans une réponse de transmission, un client ne voit que ses propres identifiants (source = nom de son compte de service), tous seulement avec `registry:read`. `GET …/external/{source}/{id}` renvoie la valeur en clair et demande `registry:read`.

## Limites

- Les homonymes ne sont pas départagés dans le texte libre ; l'application cliente peut éviter l'ambiguïté en poussant des valeurs distinctes (nom complet, alias spécifiques).
- Pas d'import en lot d'entités externes : un appel par entité (idempotent, donc rejouable).
