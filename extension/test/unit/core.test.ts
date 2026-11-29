import "fake-indexeddb/auto";
import { describe, expect, it } from "vitest";
import { Core, GENERATOR } from "../../src/core.js";
import { formatDictionary, parseDictionary } from "../../src/dict.js";
import { createKeyRecord, unlockWith } from "../../src/keyring.js";
import { IdbMappingStore, openDb } from "../../src/store.js";

// Fictitious data only (Nova Industrie project).
let n = 0;
const fresh = async () => new IdbMappingStore(await openDb(`t${n++}`));
const MASTER = new Uint8Array(32).fill(7);

describe("keyring", () => {
  it("unlocks with the right passphrase only, and stores no secret", async () => {
    const { record, master } = await createKeyRecord("phrase secrète de test", 1000);
    expect(JSON.stringify(record)).not.toMatch(/phrase/);
    expect(await unlockWith(record, "phrase secrète de test")).toEqual(master);
    expect(await unlockWith(record, "phrase secrète de tesT")).toBeNull();
  });

  it("refuses a short passphrase", async () => {
    await expect(createKeyRecord("trop court")).rejects.toThrow("passphrase_too_short");
  });
});

describe("dictionary text", () => {
  it("parses categories, defaults to person, drops duplicates and comments", () => {
    const terms = parseDictionary("# équipe\nPER: Hélène Marchetti\nHélène\nORG:  Nova   Industrie \norg: oublié\nPER: hélène marchetti\nX");
    expect(terms).toEqual([
      { category: "PER", term: "Hélène Marchetti" },
      { category: "PER", term: "Hélène" },
      { category: "ORG", term: "Nova Industrie" },
      { category: "PER", term: "org: oublié" },
    ]);
    expect(parseDictionary(formatDictionary(terms))).toEqual(terms);
  });
});

describe("IndexedDB store", () => {
  it("is unique on token and on digest", async () => {
    const s = await fresh();
    const row = { token: "[[PER_5ABCDE]]", category: "PER" as const, digest: "d1", sealed: new Uint8Array([1, 2]) };
    expect(await s.insert(row)).toBe("ok");
    expect(await s.insert({ ...row, token: "[[PER_5FFFFF]]" })).toBe("digest_taken");
    expect(await s.insert({ ...row, digest: "d2" })).toBe("token_taken");
    expect((await s.byToken("[[PER_5ABCDE]]"))?.digest).toBe("d1");
    expect(await s.count()).toBe(1);
  });
});

describe("Core", () => {
  it("protects dictionary names and identifiers, keeps amounts, restores", async () => {
    const store = await fresh();
    const core = await Core.open(MASTER, store, false);
    await core.setDictionary(parseDictionary("PER: Hélène Marchetti\nPER: Hélène\nORG: Nova Industrie"));
    const r = await core.protect("Point avec Hélène Marchetti (Nova Industrie), budget 48 000 €, helene@nova.example, 06 12 34 56 78. Hélène valide.");
    if (!r.ok) throw new Error(r.code);
    expect(r.text).not.toMatch(/Hélène|Nova|helene@|06 12/);
    expect(r.text).toContain("48 000 €");
    expect(r.text).toMatch(new RegExp(`\\[\\[PER_${GENERATOR}[0-9A-F]{5}\\]\\]`));
    const back = await core.restore(`Réponse : ${r.text}`);
    // "Hélène" alone is Hélène Marchetti (only Hélène known): same code, restored as the full name.
    expect(back.text).toBe("Réponse : Point avec Hélène Marchetti (Nova Industrie), budget 48 000 €, helene@nova.example, 06 12 34 56 78. Hélène Marchetti valide.");
    expect(back.unknown).toBe(0);
  });

  it("keeps tokens and dictionary across a restart; the store holds no clear value", async () => {
    const store = await fresh();
    const a = await Core.open(MASTER, store, false);
    await a.setDictionary([{ category: "ORG", term: "Nova Industrie" }]);
    const t1 = await a.protect("Nova Industrie");
    const b = await Core.open(MASTER, store, false); // service worker restarted
    expect(b.dictionary).toEqual([{ category: "ORG", term: "Nova Industrie" }]);
    const t2 = await b.protect("nova industrie");
    expect(t1.ok && t2.ok && t1.text === t2.text).toBe(true);
    const raw = JSON.stringify(await store.byToken((t1 as { text: string }).text));
    expect(raw).not.toMatch(/Nova/);
    expect(new TextDecoder().decode((await store.getMeta("dictionary"))!)).not.toMatch(/Nova/);
  });

  it("another key cannot read the dictionary or the mappings", async () => {
    const store = await fresh();
    const a = await Core.open(MASTER, store, false);
    await a.setDictionary([{ category: "ORG", term: "Nova Industrie" }]);
    await expect(Core.open(new Uint8Array(32).fill(9), store, false)).rejects.toThrow();
  });

  it("amount ranges when asked", async () => {
    const core = await Core.open(MASTER, await fresh(), true);
    const r = await core.protect("Budget de 48 000 € HT.");
    expect(r.ok && r.text).toContain("[montant : entre 10 k€ et 50 k€]");
  });

  it("deletes secrets and flags unknown tokens", async () => {
    const core = await Core.open(MASTER, await fresh(), false);
    const r = await core.protect("La clé sk_live_51HxyzABCDEF1234567890 ne doit pas circuler.");
    expect(r.ok && r.text).toBe("La clé [supprimé] ne doit pas circuler.");
    const back = await core.restore("Voir [[PER_5ABCDE]].");
    expect(back.unknown).toBe(1);
    expect(await core.resolve(["[[PER_5ABCDE]]", "pas un jeton"])).toEqual({});
  });
});

describe("Core with a name detector", () => {
  const fakeNer = (ready: boolean) => ({
    name: "ner.fake",
    kind: "ner" as const,
    ready: () => ready,
    // Finds "Kowalczyk" wherever it is, as a model would.
    analyze: (t: string) => [...t.matchAll(/Wojciech Kowalczyk/g)].map((m) => ({ start: m.index!, end: m.index! + m[0].length, category: "PER" as const, confidence: 0.9, detector: "ner.fake" })),
  });

  it("protects names the dictionary does not know", async () => {
    const core = await Core.open(MASTER, await fresh(), false, fakeNer(true));
    const r = await core.protect("Réponse de Wojciech Kowalczyk ce matin.");
    expect(r.ok && r.text).toMatch(/^Réponse de \[\[PER_5[0-9A-F]{5}\]\] ce matin\.$/);
  });

  it("fails closed when the detector is required but not ready", async () => {
    const core = await Core.open(MASTER, await fresh(), false, fakeNer(false));
    expect(await core.protect("Réponse de Wojciech Kowalczyk.")).toEqual({ ok: false, code: "ner_unavailable" });
  });

  it("turning the detector off goes back to dictionary and rules, by explicit choice", async () => {
    const core = await Core.open(MASTER, await fresh(), false, fakeNer(false));
    core.setNer(null);
    const r = await core.protect("Réponse de Wojciech Kowalczyk.");
    expect(r.ok && r.text).toBe("Réponse de Wojciech Kowalczyk."); // not found without the model
  });
});

describe("Core remembers entities and links variants", () => {
  const ner = {
    name: "ner.fake",
    kind: "ner" as const,
    ready: () => true,
    analyze: (t: string) => [...t.matchAll(/Jean-Michel Bernard/g)].map((m) => ({ start: m.index!, end: m.index! + m[0].length, category: "PER" as const, confidence: 0.9, detector: "ner.fake" })),
  };
  const per = (t: string) => t.match(/\[\[PER_[0-9A-F]{6}\]\]/)?.[0];

  it("a name seen once (no dictionary) makes its initials recognisable, even after a restart", async () => {
    const store = await fresh();
    const a = await Core.open(MASTER, store, false, ner);
    const first = await a.protect("Réunion avec Jean-Michel Bernard demain.");
    const b = await Core.open(MASTER, store, false, ner); // service worker restarted: memory rebuilt from the vault
    const r = await b.protect("JM confirme.");
    if (!first.ok || !r.ok) throw new Error("protect");
    expect(per(r.text)).toBe(per(first.text));
    expect(r.detections[0]).toMatchObject({ value: "JM", link: { canonical: "Jean-Michel Bernard", reason: "initials" } });
    expect((await b.restore(r.text)).text).toBe("Jean-Michel Bernard confirme.");
  });

  it("a typo of a dictionary organisation gets its code; 'separate' undoes the link", async () => {
    const core = await Core.open(MASTER, await fresh(), false);
    await core.setDictionary([{ category: "ORG", term: "Nova Industrie" }]);
    const a = await core.protect("Contrat Nova Industrie.");
    const b = await core.protect("Relancer nova industires.");
    const c = await core.protect("Relancer nova industires.", ["nova industires"]);
    const org = (r: typeof a) => (r.ok ? r.text.match(/\[\[ORG_[0-9A-F]{6}\]\]/)?.[0] : undefined);
    expect(org(b)).toBe(org(a));
    expect(org(c)).not.toBe(org(a));
  });
});

describe("Core: one-word company names", () => {
  it("FD gets the code of fairdeal seen earlier", async () => {
    const ner = { name: "ner.fake", kind: "ner" as const, ready: () => true, analyze: (t: string) => [...t.matchAll(/fairdeal|FD/g)].map((m) => ({ start: m.index!, end: m.index! + m[0].length, category: "ORG" as const, confidence: 0.9, detector: "ner.fake" })) };
    const core = await Core.open(MASTER, await fresh(), false, ner);
    const a = await core.protect("Le rôle de fairdeal dans l'opération.");
    const b = await core.protect("Est-ce que FD est cotée ?");
    const org = (r: typeof a) => (r.ok ? r.text.match(/\[\[ORG_[0-9A-F]{6}\]\]/)?.[0] : undefined);
    expect(org(b)).toBe(org(a));
    expect(b.ok && b.detections[0]!.link).toMatchObject({ canonical: "fairdeal", reason: "initials", category: "ORG" });
  });
});

describe("Core: memory of protected names", () => {
  it("a name the model found once is protected next time even if the model misses it", async () => {
    let calls = 0;
    const ner = { name: "ner.fake", kind: "ner" as const, ready: () => true, analyze: (t: string) => (calls++ === 0 ? [...t.matchAll(/FD/g)].map((m) => ({ start: m.index!, end: m.index! + 2, category: "ORG" as const, confidence: 0.9, detector: "ner.fake" })) : []) };
    const store = await fresh();
    const a = await Core.open(MASTER, store, false, ner);
    const first = await a.protect("Rachat de FD.");
    const b = await Core.open(MASTER, store, false, ner); // later, model misses it
    const second = await b.protect("Prise de contrôle de FD et de ses filiales.");
    if (!first.ok || !second.ok) throw new Error("protect");
    expect(second.text).not.toMatch(/\bFD\b/);
    expect(second.text.match(/\[\[ORG_[0-9A-F]{6}\]\]/)![0]).toBe(first.text.match(/\[\[ORG_[0-9A-F]{6}\]\]/)![0]);
  });

  it("FD recorded alone, FairDeal known: FD now takes FairDeal's code", async () => {
    const ner = { name: "ner.fake", kind: "ner" as const, ready: () => true, analyze: (t: string) => [...t.matchAll(/FD|FairDeal/g)].map((m) => ({ start: m.index!, end: m.index! + m[0].length, category: "ORG" as const, confidence: 0.9, detector: "ner.fake" })) };
    const store = await fresh();
    const a = await Core.open(MASTER, store, false, ner);
    await a.protect("Rachat de FD."); // recorded alone first
    const fd = await a.protect("Associé dans FairDeal."); // then the full name
    const later = await a.protect("Contrôle de FD.");
    const org = (r: typeof fd) => (r.ok ? r.text.match(/\[\[ORG_[0-9A-F]{6}\]\]/)![0] : "");
    expect(org(later)).toBe(org(fd));
  });

  it("a lowercase single word flagged once is not replaced everywhere afterwards", async () => {
    let calls = 0;
    const ner = { name: "ner.fake", kind: "ner" as const, ready: () => true, analyze: (t: string) => (calls++ === 0 ? [{ start: 0, end: 5, category: "PER" as const, confidence: 0.6, detector: "ner.fake" }] : []) };
    const core = await Core.open(MASTER, await fresh(), false, ner);
    await core.protect("merci pour tout");
    const r = await core.protect("encore merci");
    expect(r.ok && r.text).toBe("encore merci");
  });
});
