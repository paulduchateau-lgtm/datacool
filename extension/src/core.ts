/**
 * Engine of the extension, independent of the chrome.* APIs (tested under Node).
 * One project ("extension:default"), generator 5 for the tokens it creates (Mission OS server: 3).
 */
import { DatacoolLite, DETERMINISTIC, deriveProjectKeys, open, PrivacyError, seal, Vault, TOKEN_RE, type Policy, type ProjectKeys, type Recognizer, type Term } from "@datacool/lite";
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
  ) {}

  static async open(master: Uint8Array<ArrayBuffer>, store: IdbMappingStore, amountRanges: boolean, ner: Recognizer | null = null): Promise<Core> {
    const keys = await deriveProjectKeys(master, PROJECT_ID);
    const sealed = await store.getMeta(DICT_KEY);
    const terms: Term[] = sealed ? JSON.parse(await open(keys.data, sealed, DICT_AAD)) : [];
    const core = new Core(keys, store, null as unknown as DatacoolLite, terms, amountRanges, ner);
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
    this.lite.setDictionary(clean);
  }

  private rebuild() {
    this.lite = new DatacoolLite({
      vault: new Vault(this.keys, this.store, GENERATOR),
      policy: policyFor(this.amountRanges, !!this.ner),
      dictionary: this.terms,
      recognizers: this.ner ? [this.ner] : [],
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

  async protect(text: string): Promise<ProtectOutcome> {
    try {
      const r = await this.lite.pseudonymize(text);
      return {
        ok: true,
        text: r.text,
        detections: r.detections.map((d) => ({ category: d.category, value: d.value, replacement: d.replacement })),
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
