import { describe, expect, it } from "vitest";
import { DatacoolLite, DETERMINISTIC, deriveProjectKeys, EntityResolver, editDistance, MemoryStore, Vault } from "../src/index.js";

// Fictitious data only (Nova Industrie project).
const KNOWN = [
  { category: "PER" as const, value: "Jean-Michel Bernard" },
  { category: "PER" as const, value: "Hélène Marchetti" },
  { category: "PER" as const, value: "Martin Lefort" },
  { category: "ORG" as const, value: "Nova Industrie" },
  { category: "ORG" as const, value: "Aquitaine Industrie" },
  { category: "PRJ" as const, value: "Horizon" },
];
const r = new EntityResolver(KNOWN);

describe("editDistance", () => {
  it("counts a transposition as one edit", () => {
    expect(editDistance("bernard", "bernrad", 2)).toBe(1);
    expect(editDistance("industrie", "industires", 3)).toBe(2);
    expect(editDistance("abc", "xyz123", 1)).toBe(2); // early exit above max
  });
});

describe("EntityResolver.link", () => {
  it.each([
    ["PER", "JM", "Jean-Michel Bernard", "initials"],
    ["PER", "J.-M.", "Jean-Michel Bernard", "initials"],
    ["PER", "JMB", "Jean-Michel Bernard", "initials"],
    ["PER", "Jean-Michel", "Jean-Michel Bernard", "first_name"],
    ["PER", "Marchetti", "Hélène Marchetti", "surname"],
    ["PER", "H. Marchetti", "Hélène Marchetti", "initial_surname"],
    ["PER", "Marchetti Hélène", "Hélène Marchetti", "surname"],
    ["PER", "Hélène Marchetto", "Hélène Marchetti", "typo"],
    ["ORG", "Nova Industires", "Nova Industrie", "typo"],
    ["ORG", "nova industires", "Nova Industrie", "typo"],
    ["ORG", "Aquitaine Ind", "Aquitaine Industrie", "abbreviation"],
    ["ORG", "NI", "Nova Industrie", "initials"],
  ] as const)("%s « %s » → %s (%s)", (cat, v, canonical, reason) => {
    expect(r.link(cat, v)).toMatchObject({ canonical, reason });
  });

  it("does not link the exact value, unknown names, ambiguous forms or common acronyms", () => {
    expect(r.link("PER", "Jean-Michel Bernard")).toBeNull(); // same value, same token anyway
    expect(new EntityResolver([...KNOWN, { category: "PER", value: "Hélène Marchetto" }]).link("PER", "Hélène Marchetto")).toBeNull(); // two known close names stay two
    expect(r.link("PER", "Kowalczyk")).toBeNull();
    expect(r.link("ORG", "Industrie")).toBeNull(); // abbreviation of nothing: prefix of the first word only
    expect(new EntityResolver([...KNOWN, { category: "PER", value: "Julie Mercier" }]).link("PER", "JM")).toBeNull(); // two people fit
    expect(r.link("ORG", "RH")).toBeNull();
    expect(r.link("PER", "Nova")).toBeNull(); // short words are never "typos"
  });
});

describe("scan", () => {
  const found = (text: string) => r.recognizer().analyze(text) as { start: number; end: number; detector: string }[];
  const values = (text: string) => found(text).map((s) => text.slice(s.start, s.end));

  it("finds initials, partial names and typos the other recognizers miss", () => {
    expect(values("Demande à JM de relancer Marchetti chez Nova Industires.")).toEqual(["JM", "Marchetti", "Nova Industires"]);
  });

  it("leaves ordinary words alone", () => {
    expect(values("Ce matin, la DSI et les RH ont validé le PDF. Point OK.")).toEqual([]);
    expect(values("Martin est parti.")).toEqual(["Martin"]); // capitalised first name of a known person
  });
});

describe("engine with the resolver", () => {
  it("gives a variant the token of the known value and says why; restores to the full name", async () => {
    const keys = await deriveProjectKeys(new Uint8Array(32).fill(3), "t");
    const lite = new DatacoolLite({ vault: new Vault(keys, new MemoryStore(), 1), policy: DETERMINISTIC, dictionary: KNOWN.map((k) => ({ category: k.category, term: k.value })), resolver: r });
    const full = await lite.pseudonymize("Réunion avec Jean-Michel Bernard et Nova Industrie.");
    const variant = await lite.pseudonymize("JM confirme pour Nova Industires.");
    const tok = (t: string, cat: string) => t.match(new RegExp(`\\[\\[${cat}_[0-9A-F]{6}\\]\\]`))![0];
    expect(tok(variant.text, "PER")).toBe(tok(full.text, "PER"));
    expect(tok(variant.text, "ORG")).toBe(tok(full.text, "ORG"));
    expect(variant.detections.find((d) => d.value === "JM")?.link).toMatchObject({ canonical: "Jean-Michel Bernard", reason: "initials", category: "PER" });
    expect((await lite.restore(variant.text)).text).toBe("Jean-Michel Bernard confirme pour Nova Industrie.");
  });

  it("keeps a value apart when asked", async () => {
    const keys = await deriveProjectKeys(new Uint8Array(32).fill(4), "t");
    const lite = new DatacoolLite({ vault: new Vault(keys, new MemoryStore(), 1), policy: DETERMINISTIC, dictionary: [{ category: "PER", term: "Jean-Michel Bernard" }], resolver: r });
    const full = await lite.pseudonymize("Jean-Michel Bernard");
    const apart = await lite.pseudonymize("JM valide.", { separate: ["JM"] });
    expect(apart.text).toMatch(/^\[\[PER_1[0-9A-F]{5}\]\] valide\.$/);
    expect(apart.text.slice(0, 14)).not.toBe(full.text);
    expect(apart.detections[0]!.link).toBeUndefined();
  });
});

describe("compound first names and names from the same message", () => {
  it("PA stands for Pierre-Antoine (known alone)", () => {
    expect(new EntityResolver([{ category: "PER", value: "Pierre-Antoine" }]).link("PER", "PA")).toMatchObject({ canonical: "Pierre-Antoine", reason: "initials", category: "PER" });
  });

  it("a name and its initials in one message get one token", async () => {
    const keys = await deriveProjectKeys(new Uint8Array(32).fill(5), "t");
    const ner = { name: "ner.fake", kind: "ner" as const, ready: () => true, analyze: (t: string) => [...t.matchAll(/Pierre-Antoine|PA/g)].map((m) => ({ start: m.index!, end: m.index! + m[0].length, category: "PER" as const, confidence: 0.9, detector: "ner.fake" })) };
    const lite = new DatacoolLite({ vault: new Vault(keys, new MemoryStore(), 1), policy: { ...DETERMINISTIC, ner: "optional" }, recognizers: [ner], resolver: new EntityResolver([]) });
    const r = await lite.pseudonymize("Pierre-Antoine est mon frère. Je ne sais pas comment dire à PA que je suis fier.");
    const toks = r.text.match(/\[\[PER_[0-9A-F]{6}\]\]/g)!;
    expect(toks).toHaveLength(2);
    expect(toks[0]).toBe(toks[1]);
    expect(r.detections.find((d) => d.value === "PA")?.link).toMatchObject({ canonical: "Pierre-Antoine", reason: "initials", category: "PER" });
  });

  it("initials not found by any detector are found once the name is in the text", async () => {
    const keys = await deriveProjectKeys(new Uint8Array(32).fill(6), "t");
    const ner = { name: "ner.fake", kind: "ner" as const, ready: () => true, analyze: (t: string) => [...t.matchAll(/Jean-Michel Bernard/g)].map((m) => ({ start: m.index!, end: m.index! + m[0].length, category: "PER" as const, confidence: 0.9, detector: "ner.fake" })) };
    const lite = new DatacoolLite({ vault: new Vault(keys, new MemoryStore(), 1), policy: { ...DETERMINISTIC, ner: "optional" }, recognizers: [ner], resolver: new EntityResolver([]) });
    const r = await lite.pseudonymize("Jean-Michel Bernard arrive. JM a validé.");
    expect(r.text).not.toMatch(/JM|Jean-Michel/);
    const toks = r.text.match(/\[\[PER_[0-9A-F]{6}\]\]/g)!;
    expect(toks[0]).toBe(toks[1]);
  });
});

describe("one-word company names and category conflicts", () => {
  const r2 = new EntityResolver([{ category: "ORG", value: "fairdeal" }, { category: "ORG", value: "FairPlay Conseil" }, { category: "PER", value: "Pierre-Antoine" }]);

  it("FD stands for fairdeal (letters in order) and for FairDeal (capitals)", () => {
    expect(r2.link("ORG", "FD")).toMatchObject({ canonical: "fairdeal", reason: "initials", category: "ORG" });
    expect(new EntityResolver([{ category: "ORG", value: "FairDeal" }]).link("ORG", "FD")).toMatchObject({ canonical: "FairDeal", reason: "initials" });
    expect(r2.link("ORG", "FPC")).toMatchObject({ canonical: "FairPlay Conseil", reason: "initials" }); // FairPlay counts as two words
  });

  it("two one-word names that both fit: no link", () => {
    expect(new EntityResolver([{ category: "ORG", value: "fairdeal" }, { category: "ORG", value: "fondard" }]).link("ORG", "FD")).toBeNull();
  });

  it("a known person called an organisation by the model keeps the person's token", async () => {
    const keys = await deriveProjectKeys(new Uint8Array(32).fill(7), "t");
    const ner = { name: "ner.fake", kind: "ner" as const, ready: () => true, analyze: (t: string) => [...t.matchAll(/Pierre-Antoine/g)].map((m) => ({ start: m.index!, end: m.index! + m[0].length, category: "ORG" as const, confidence: 0.9, detector: "ner.fake" })) };
    const vault = new Vault(keys, new MemoryStore(), 1);
    const person = await vault.tokenFor("PER", "Pierre-Antoine");
    const lite = new DatacoolLite({ vault, policy: { ...DETERMINISTIC, ner: "optional" }, recognizers: [ner], resolver: r2 });
    const r = await lite.pseudonymize("Négocier avec Pierre-Antoine.");
    expect(r.text).toBe(`Négocier avec ${person}.`);
    expect(r.detections[0]).toMatchObject({ category: "PER", link: { reason: "known_category" } });
  });
});

describe("the exact message from the field (29 Nov.)", () => {
  it("PA read as an organisation and FD for FairDeal, all in one message, no dictionary", async () => {
    const keys = await deriveProjectKeys(new Uint8Array(32).fill(8), "t");
    // What the model returned: Pierre-Antoine a person, FairDeal, PA and FD organisations.
    const ner = {
      name: "ner.fake", kind: "ner" as const, ready: () => true,
      analyze: (t: string) => [["Pierre-Antoine", "PER"], ["FairDeal", "ORG"], ["PA", "ORG"], ["FD", "ORG"]].flatMap(([w, c]) =>
        [...t.matchAll(new RegExp(`(?<![\\p{L}])${w}(?![\\p{L}])`, "gu"))].map((m) => ({ start: m.index!, end: m.index! + w!.length, category: c as "PER" | "ORG", confidence: 0.9, detector: "ner.fake" }))),
    };
    const lite = new DatacoolLite({ vault: new Vault(keys, new MemoryStore(), 5), policy: { ...DETERMINISTIC, ner: "optional" }, recognizers: [ner], resolver: new EntityResolver([]) });
    const r = await lite.pseudonymize("Pierre-Antoine est mon frère mais c'est aussi mon associé dans FairDeal. J'aimerais négocier avec PA de faire une hostile takeover de FD");
    const [pa1, org1, pa2, org2] = r.text.match(/\[\[(PER|ORG)_[0-9A-F]{6}\]\]/g)!;
    expect(pa2).toBe(pa1);
    expect(pa2).toMatch(/^\[\[PER_/);
    expect(org2).toBe(org1);
    expect(r.detections.find((d) => d.value === "PA")).toMatchObject({ category: "PER", link: { canonical: "Pierre-Antoine", reason: "initials" } });
    expect(r.detections.find((d) => d.value === "FD")).toMatchObject({ category: "ORG", link: { canonical: "FairDeal", reason: "initials" } });
  });
});

describe("a name filed under two categories by earlier messages", () => {
  it("a value starting with a known first name is a person", () => {
    const r3 = new EntityResolver([{ category: "PER", value: "Pierre-Antoine" }, { category: "ORG", value: "Pierre-Antoine" }]);
    expect(r3.knownCategory("Pierre-Antoine")).toBe("PER");
    expect(new EntityResolver([{ category: "PER", value: "Orion" }, { category: "PRJ", value: "Orion" }]).knownCategory("Orion")).toBeNull();
  });
});

describe("a variant recorded alone earlier", () => {
  it("FD known on its own still links to FairDeal", () => {
    const r4 = new EntityResolver([{ category: "ORG", value: "FairDeal" }, { category: "ORG", value: "FD" }]);
    expect(r4.link("ORG", "FD")).toMatchObject({ canonical: "FairDeal", reason: "initials" });
    expect(r4.recognizer().analyze("prise de contrôle de FD et")).toHaveLength(1);
  });
});
