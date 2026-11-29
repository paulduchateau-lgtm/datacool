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
    expect(r.link(cat, v)).toEqual({ canonical, reason });
  });

  it("does not link the exact value, unknown names, ambiguous forms or common acronyms", () => {
    expect(r.link("PER", "Jean-Michel Bernard")).toBeNull(); // same value, same token anyway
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
    expect(variant.detections.find((d) => d.value === "JM")?.link).toEqual({ canonical: "Jean-Michel Bernard", reason: "initials" });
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
