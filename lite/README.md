# Datacool Lite

Pseudonymisation réversible de texte en TypeScript, pour le navigateur et Node.js, compatible avec les jetons de Datacool Studio (`[[PER_7F2A91]]`). Décision et limites : `../docs/adr/0020-datacool-lite.md`.

- Aucune dépendance d'exécution, aucun appel réseau, aucune télémétrie.
- Détection déterministe reprise de Studio : règles et validateurs (e-mail, téléphones, IBAN, SIREN/SIRET, NIR, TVA, IP, URL, clés d'API, références, montants, dates), heuristiques françaises, dictionnaire métier avec alias.
- Correspondances chiffrées (AES-256-GCM, Web Crypto), cloisonnées par projet, clé hors du magasin.
- Rattachement des variantes à une entité connue (`EntityResolver`) : faute de frappe, initiales, prénom ou nom seul, abréviation, seulement si un seul candidat convient, avec la raison (ADR 0022).
- Restauration déterministe, en une fois ou en flux, avec signalement des jetons inconnus ou altérés.
- Échec fermé : `ner_unavailable` si la politique exige un modèle absent, `transmission_blocked` si un identifiant protégé resterait visible.

```ts
import { DatacoolLite, DETERMINISTIC, deriveProjectKeys, hexToBytes, MemoryStore, Vault } from "@datacool/lite";

const keys = await deriveProjectKeys(hexToBytes(masterKeyHex), "mon-projet");
const lite = new DatacoolLite({
  vault: new Vault(keys, new MemoryStore(), 1), // 1 = premier chiffre hexadécimal des jetons de ce générateur
  policy: DETERMINISTIC,
  dictionary: [{ category: "PER", term: "Hélène Marchetti" }, { category: "ORG", term: "Nova Industrie" }],
});
const { text } = await lite.pseudonymize("Point avec Hélène Marchetti (Nova Industrie)");
// "Point avec [[PER_1A2B3C]] ([[ORG_14F00D]])"
const back = await lite.restore(answer); // { text, replaced, issues }
```

`MemoryStore` sert aux tests : en production, fournir un `MappingStore` persistant (Postgres côté serveur, IndexedDB côté navigateur).

## Développement

```bash
npm install
npm test               # conformité avec Studio + moteur
npm run export-studio  # après toute modification d'une règle de Studio
npm pack               # archive versionnée consommée par les applications
```

Limite à garder en tête : sans modèle neuronal, un nom absent du dictionnaire et sans forme reconnaissable (civilité, prénom connu, forme juridique) passe en clair. Sur les jeux réservés de Studio, la détection sans NER trouvait 10 personnes sur 34 (`../docs/BENCHMARK.md`).
