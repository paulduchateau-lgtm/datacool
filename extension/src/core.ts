/**
 * Engine of the extension, independent of the chrome.* APIs (tested under Node).
 * One project ("extension:default"), generator 5 for the tokens it creates (Mission OS server: 3).
 */
import { DatacoolLite, DETERMINISTIC, deriveProjectKeys, EntityResolver, open, PrivacyError, seal, TermRecognizer, Vault, TOKEN_RE, type Known, type Policy, type ProjectKeys, type Recognizer, type Term } from "@datacool/lite";
import { normalizeTerms } from "./dict.js";
import type { DetectionView } from "./messages.js";
import type { IdbMappingStore } from "./store.js";

export const PROJECT_ID = "extension:default";
export const GENERATOR = 5;
const DICT_KEY = "dictionary";
const DICT_AAD = `${PROJECT_ID}:dictionary`;

/**
 * With the name detector turned on, NER is "required": if the model cannot run, nothing is sent
 * (ner_unavailable), never a silent fallback to the dictionary alone.
 */
export function policyFor(amountRanges: boolean, ner: boolean): Policy {
  return { ...DETERMINISTIC, ner: ner ? "required" : "off", rules: { ...DETERMINISTIC.rules, MNT: amountRanges ? "range" : "keep" } };
}

export type ProtectOutcome =
  | { ok: true; text: string; detections: DetectionView[]; warnings: number }
  | { ok: false; code: "transmission_blocked" | "ner_unavailable" | "error"; category?: string };

export class Core {
  private constructor(
    private keys: ProjectKeys,
    private store: IdbMappingStore,
    private lite: DatacoolLite,
    private terms: Term[],
    private amountRanges: boolean,
    private ner: Recognizer | null,
    /** People, organisations and projects already seen (decrypted from the vault) or listed. */
    private seen: Known[] = [],
    private resolver = new EntityResolver(),
  ) {}

  static async open(master: Uint8Array<ArrayBuffer>, store: IdbMappingStore, amountRanges: boolean, ner: Recognizer | null = null): Promise<Core> {
    const keys = await deriveProjectKeys(master, PROJECT_ID);
    const sealed = await store.getMeta(DICT_KEY);
    const terms: Term[] = sealed ? JSON.parse(await open(keys.data, sealed, DICT_AAD)) : [];
    // Memory of entities: every value already pseudonymised in this vault, decrypted in memory only.
    const seen: Known[] = [];
    for (const row of await store.all()) {
      if (row.category !== "PER" && row.category !== "ORG" && row.category !== "PRJ") continue;
      seen.push({ category: row.category, value: await open(keys.data, row.sealed, `${PROJECT_ID}:mapping:${row.digest}:value`) });
    }
    const core = new Core(keys, store, null as unknown as DatacoolLite, terms, amountRanges, ner, seen);
    core.rebuild();
    return core;
  }

  get dictionary(): Term[] {
    return this.terms;
  }

  /** The dictionary is sealed with the project data key, like the mappings. */
  async setDictionary(terms: Term[]) {
    const clean = normalizeTerms(terms);
    await this.store.setMeta(DICT_KEY, await seal(this.keys.data, JSON.stringify(clean), DICT_AAD));
    this.terms = clean;
    this.rebuild();
  }

  private known(): Known[] {
    return [...this.terms.map((t) => ({ category: t.category, value: t.term })), ...this.seen];
  }

  private rebuild() {
    this.resolver.update(this.known());
    this.lite = new DatacoolLite({
      resolver: this.resolver,
      vault: new Vault(this.keys, this.store, GENERATOR),
      policy: policyFor(this.amountRanges, !!this.ner),
      dictionary: this.terms,
      // Memory: every name already protected is looked for again, even if the model misses it
      // this time. A single word must start with a capital ("FD", "Siobhan"): a lowercase common
      // word wrongly flagged once does not come back everywhere.
      recognizers: [...(this.ner ? [this.ner] : []), new TermRecognizer(this.seen.map((k) => ({ category: k.category, term: k.value })), { name: "memory", confidence: 0.9, capitalisedSingleWords: true })],
    });
  }

  setPolicy(amountRanges: boolean) {
    this.amountRanges = amountRanges;
    this.rebuild();
  }

  /** null: dictionary, rules and heuristics only (by explicit choice). */
  setNer(ner: Recognizer | null) {
    this.ner = ner;
    this.rebuild();
  }

  get nerRequired() {
    return !!this.ner;
  }

  /** Number of people, organisations and projects the resolver can link variants to. */
  get knownEntities() {
    return this.resolver.size;
  }

  async protect(text: string, separate: string[] = []): Promise<ProtectOutcome> {
    try {
      const r = await this.lite.pseudonymize(text, { separate });
      // New full names become known: a later "JM" or "Nova Industires" can be linked to them.
      const fresh = r.detections.filter((d) => !d.link && d.transformation === "token" && (d.category === "PER" || d.category === "ORG" || d.category === "PRJ"));
      const have = new Set(this.known().map((k) => `${k.category}:${k.value.toLocaleLowerCase("fr")}`));
      const added = fresh.filter((d) => !have.has(`${d.category}:${d.value.toLocaleLowerCase("fr")}`));
      if (added.length) {
        this.seen.push(...added.map((d) => ({ category: d.category, value: d.value })));
        this.rebuild(); // resolver and memory learn the new names
      }
      return {
        ok: true,
        text: r.text,
        detections: r.detections.map((d) => ({ category: d.category, value: d.value, replacement: d.replacement, ...(d.link ? { link: d.link } : {}) })),
        warnings: r.warnings.length,
      };
    } catch (e) {
      if (e instanceof PrivacyError && e.code === "ner_unavailable") return { ok: false, code: "ner_unavailable" };
      if (e instanceof PrivacyError && e.code === "transmission_blocked") return { ok: false, code: "transmission_blocked", category: typeof e.details.category === "string" ? e.details.category : undefined };
      return { ok: false, code: "error" };
    }
  }

  async restore(text: string) {
    const r = await this.lite.restore(text);
    return { text: r.text, unknown: r.issues.filter((i) => i.code === "unknown_token").length, altered: r.issues.filter((i) => i.code === "altered_token").length };
  }

  /** token → value, for the tokens this vault knows (unknown tokens are left out). */
  async resolve(tokens: string[]): Promise<Record<string, string>> {
    const out: Record<string, string> = {};
    for (const t of new Set(tokens)) {
      if (!new RegExp(`^${TOKEN_RE.source}$`, "u").test(t)) continue;
      const r = await this.lite.restore(t);
      if (r.text !== t) out[t] = r.text;
    }
    return out;
  }

  mappings() {
    return this.store.count();
  }
}

export { normalizeTerms, parseDictionary, formatDictionary } from "./dict.js";
