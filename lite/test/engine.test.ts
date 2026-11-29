import { describe, expect, it } from "vitest";
import { DatacoolLite, DETERMINISTIC, deriveProjectKeys, MemoryStore, PrivacyError, STUDIO_STANDARD, TOKEN_RE, Vault, open, seal, type MappingStore, type Recognizer } from "../src/index.js";

const MASTER = new Uint8Array(32).fill(7); // fictitious test key
const DICTIONARY = [
  { category: "PER" as const, term: "Hélène Marchetti" },
  { category: "PER" as const, term: "Hélène" },
  { category: "ORG" as const, term: "Nova Industrie" },
  { category: "PRJ" as const, term: "Orion" },
];

async function lite(opts: { store?: MappingStore; generator?: number; recognizers?: Recognizer[]; policy?: typeof DETERMINISTIC } = {}) {
  const keys = await deriveProjectKeys(MASTER, "mission-os-test");
  const store = opts.store ?? new MemoryStore();
  return { store, engine: new DatacoolLite({ vault: new Vault(keys, store, opts.generator ?? 1), policy: opts.policy ?? DETERMINISTIC, dictionary: DICTIONARY, recognizers: opts.recognizers }) };
}

describe("pseudonymisation", () => {
  it("remplace les entités du dictionnaire et les identifiants, garde le reste", async () => {
    const { engine } = await lite();
    const r = await engine.pseudonymize("Point avec Hélène Marchetti (Nova Industrie) sur Orion : budget 48 000 €, écrire à h.marchetti@nova.example ou au 06 12 34 56 78, le 3 décembre.");
    expect(r.text).not.toMatch(/Hélène|Marchetti|Nova|Orion|48 000|@|06 12/);
    expect(r.text).toContain("[montant : entre 10 k€ et 50 k€]");
    expect(r.text).toContain("le 3 décembre"); // DATE: keep in the default policy
    expect(r.text.match(TOKEN_RE)?.length).toBe(5);
    expect(r.detections.map((d) => d.category).sort()).toEqual(["DATE", "MAIL", "MNT", "ORG", "PER", "PRJ", "TEL"]);
  });

  it("même valeur, même jeton, y compris sous une autre graphie et d'un appel à l'autre", async () => {
    const { engine, store } = await lite();
    const a = await engine.pseudonymize("Hélène Marchetti valide.");
    const b = await engine.pseudonymize("HÉLÈNE   MARCHETTI a validé, puis hélène marchetti aussi.");
    const tok = a.text.match(TOKEN_RE)![0];
    expect(b.text.match(TOKEN_RE)).toEqual([tok, tok]);
    const again = await (await lite({ store })).engine.pseudonymize("Hélène Marchetti"); // new process, same store
    expect(again.text).toBe(tok);
  });

  it("le premier chiffre hexadécimal identifie le générateur", async () => {
    const { engine } = await lite({ generator: 0xa });
    const r = await engine.pseudonymize("Nova Industrie");
    expect(r.text).toMatch(/^\[\[ORG_A[0-9A-F]{5}\]\]$/);
  });

  it("les secrets sont supprimés, jamais mis en correspondance", async () => {
    const { engine, store } = await lite();
    const r = await engine.pseudonymize("La clé sk_live_51HxyzABCDEF1234567890 ne doit pas circuler.");
    expect(r.text).toBe("La clé [supprimé] ne doit pas circuler.");
    expect((store as MemoryStore).size).toBe(0);
  });

  it("le magasin ne voit ni valeur en clair ni clé", async () => {
    const { engine, store } = await lite();
    await engine.pseudonymize("Hélène Marchetti");
    const row = await (store as MemoryStore).byToken((await engine.pseudonymize("Hélène Marchetti")).text);
    expect(row).toBeDefined();
    expect(new TextDecoder().decode(row!.sealed)).not.toContain("Hélène");
    expect(row!.digest).toMatch(/^[0-9a-f]{64}$/);
  });
});

describe("échec fermé", () => {
  it("une politique qui exige le NER échoue sans moteur neuronal prêt", async () => {
    const { engine } = await lite({ policy: STUDIO_STANDARD });
    await expect(engine.pseudonymize("Hélène Marchetti")).rejects.toMatchObject({ code: "ner_unavailable" });
    expect(engine.canRun()).toBe(false);
    const notReady: Recognizer = { name: "gliner", kind: "ner", ready: () => false, analyze: () => [] };
    const e2 = (await lite({ policy: STUDIO_STANDARD, recognizers: [notReady] })).engine;
    await expect(e2.pseudonymize("x")).rejects.toBeInstanceOf(PrivacyError);
  });

  it("avec un moteur neuronal prêt, ses détections sont utilisées", async () => {
    const ner: Recognizer = { name: "fake-ner", kind: "ner", ready: () => true, analyze: (t) => (t.indexOf("Durand") >= 0 ? [{ start: t.indexOf("Paul Durand"), end: t.indexOf("Paul Durand") + 11, category: "PER", confidence: 0.9, detector: "ner.fake" }] : []) };
    const { engine } = await lite({ policy: STUDIO_STANDARD, recognizers: [ner] });
    const r = await engine.pseudonymize("Réunion avec Paul Durand demain.");
    expect(r.text).toMatch(/^Réunion avec \[\[PER_[0-9A-F]{6}\]\] demain\.$/);
  });

  it("un identifiant protégé resté visible bloque l'envoi", async () => {
    // A recognizer that hides the e-mail from consolidation by claiming a wider "keep" span.
    const keepAll: Recognizer = { name: "bad", kind: "heuristics", analyze: (t) => [{ start: 0, end: t.length, category: "LOC", confidence: 1, detector: "rules.fake", secret: false }] };
    const { engine } = await lite({ recognizers: [keepAll] });
    await expect(engine.pseudonymize("écrire à claire@nova.example")).rejects.toMatchObject({ code: "transmission_blocked" });
  });
});

describe("restauration", () => {
  it("restaure les jetons exacts, signale le reste sans rien inventer", async () => {
    const { engine } = await lite();
    const p = await engine.pseudonymize("Hélène Marchetti (Nova Industrie), budget 48 000 €");
    const [per, org] = p.text.match(TOKEN_RE)!;
    const answer = `D'accord : ${per} chez ${org}. Voir aussi ${per!.replace("[[", "[").replace("]]", "]")}, [[PER_FFFFFF]] et [montant : entre 10 k€ et 50 k€].`;
    const r = await engine.restore(answer);
    expect(r.text).toContain("D'accord : Hélène Marchetti chez Nova Industrie.");
    expect(r.issues.map((i) => i.code).sort()).toEqual(["altered_token", "non_restorable_amount", "unknown_token"]);
    expect((await engine.restore(answer, { acceptAltered: true })).replaced).toBe(3);
  });

  it("restaure un flux même quand un jeton est coupé entre deux morceaux", async () => {
    const { engine } = await lite();
    const tok = (await engine.pseudonymize("Hélène Marchetti")).text;
    const full = `Bonjour ${tok}, le projet avance. [note] Fin ${tok}]`;
    for (const size of [1, 2, 3, 5, 7, 11]) {
      let out = "";
      const s = engine.streamRestorer((t) => (out += t));
      for (let i = 0; i < full.length; i += size) s.push(full.slice(i, i + size));
      await s.end();
      expect([size, out]).toEqual([size, "Bonjour Hélène Marchetti, le projet avance. [note] Fin Hélène Marchetti]"]);
    }
  });
});

describe("chiffrement", () => {
  it("une valeur scellée ne s'ouvre qu'avec la même clé et le même contexte", async () => {
    const k1 = await deriveProjectKeys(MASTER, "p1");
    const k2 = await deriveProjectKeys(MASTER, "p2");
    const s = await seal(k1.data, "Hélène", "p1:mapping:x:value");
    expect(s[0]).toBe(1);
    expect(await open(k1.data, s, "p1:mapping:x:value")).toBe("Hélène");
    await expect(open(k1.data, s, "p1:mapping:y:value")).rejects.toThrow();
    await expect(open(k2.data, s, "p1:mapping:x:value")).rejects.toThrow();
  });

  it("deux projets n'ont ni les mêmes jetons ni les mêmes empreintes", async () => {
    const s1 = new MemoryStore();
    const s2 = new MemoryStore();
    const e1 = new DatacoolLite({ vault: new Vault(await deriveProjectKeys(MASTER, "p1"), s1), policy: DETERMINISTIC, dictionary: DICTIONARY });
    const e2 = new DatacoolLite({ vault: new Vault(await deriveProjectKeys(MASTER, "p2"), s2), policy: DETERMINISTIC, dictionary: DICTIONARY });
    const t1 = (await e1.pseudonymize("Nova Industrie")).text;
    const t2 = (await e2.pseudonymize("Nova Industrie")).text;
    expect((await s1.byToken(t1))!.digest).not.toBe((await s2.byToken(t2))!.digest);
    expect(t1).not.toBe(t2); // random tokens: equal with probability 2^-20
    const r = await e2.restore(t1); // a token of p1 means nothing in p2
    expect(r.text).toBe(t1);
    expect(r.issues.map((i) => i.code)).toEqual(["unknown_token"]);
  });
});
