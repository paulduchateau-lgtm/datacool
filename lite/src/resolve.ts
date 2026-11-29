/**
 * Entity resolution for variants (in the spirit of Studio `entity_resolution/keys.py`): a typo,
 * initials, a first name or a surname alone, an abbreviation. Unlike lossless resolution keys,
 * these need judgment: a variant is linked only when exactly ONE known entity fits, and the
 * caller is told why (`reason`) so a person can undo it. Several candidates: no link.
 *
 * A wrong link never leaks anything (both forms are replaced); it can only make the restored
 * answer name the wrong person. That is why the reason is always reported.
 */
import { STUDIO } from "./generated/studio.js";
import { fold, foldKey } from "./fold.js";
import { resolutionKey } from "./keys.js";
import type { Category, Recognizer, Span } from "./types.js";

export type LinkReason = "typo" | "initials" | "first_name" | "surname" | "initial_surname" | "abbreviation" | "known_category";

export interface Known {
  category: Category;
  value: string;
}

export interface Link {
  /** The known value the variant stands for: it gets that value's token. */
  canonical: string;
  reason: LinkReason;
  /** That value's category, which the variant takes ("PA" read as an organisation is still Pierre-Antoine, a person). */
  category: Category;
}

const LINKABLE = new Set<Category>(["PER", "ORG", "PRJ"]);
const FIRST_NAMES = new Set<string>(STUDIO.first_names.map((n: string) => foldKey(n)));
const SENTENCE_WORDS = new Set<string>(STUDIO.sentence_words.map((n: string) => foldKey(n)));

/** Common acronyms that must never be read as someone's initials. */
const ACRONYMS = new Set(
  "ok rh it si pdf ceo cto cfo coo dg dga dsi drh daf ca tva ht ttc sa sas sarl pme eti ue usa uk fr en cr rdv pj ia ai api kpi roi sql crm erp url cv bd ag ce cse ps nb vs etc mvp poc ux ui qa pr ko id rib iban bic siren siret nir urssaf cdi cdd tps tpe dpo rgpd gdpr faq".split(" "),
);

interface Person {
  value: string;
  first: string; // folded key of the first space-separated part ("jean michel" for Jean-Michel)
  last: string; // folded key of the rest
  initials: string; // all name parts, hyphenated parts included: "jmb"
  firstInitials: string; // first name only: "jm"
}

interface Entry {
  category: Category;
  value: string;
  key: string;
}

/** Damerau–Levenshtein (optimal string alignment), stopping early once above `max`. */
export function editDistance(a: string, b: string, max: number): number {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  const prev2 = new Array<number>(b.length + 1).fill(0);
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = new Array<number>(b.length + 1);
    cur[0] = i;
    let rowMin = cur[0];
    for (let j = 1; j <= b.length; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let v = Math.min(prev[j]! + 1, cur[j - 1]! + 1, prev[j - 1]! + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, prev2[j - 2]! + 1);
      cur[j] = v;
      rowMin = Math.min(rowMin, v);
    }
    if (rowMin > max) return max + 1;
    for (let j = 0; j <= b.length; j++) prev2[j] = prev[j]!;
    prev = cur;
  }
  return prev[b.length]!;
}

/** Edits tolerated for a key of this length: none under 5 letters, 1 up to 8, 2 beyond. */
const tolerance = (len: number) => (len < 5 ? 0 : len <= 8 ? 1 : 2);

const letters = (s: string) => fold(s).replace(/[^a-z]/g, "");
const initialsOf = (parts: string[]) => parts.flatMap((p) => p.split(/[-\s]+/u)).filter(Boolean).map((p) => fold(p)[0]).join("");

/** Initials of the words of a known name, capitals inside a word counting as word starts ("FairDeal" → "fd"). */
function wordInitials(e: Entry): string {
  const words = e.value.replace(/(\p{Ll})(\p{Lu})/gu, "$1 $2").split(/[\s-]+/u).filter((w) => w && !/^(sas|sarl|sa|sasu|eurl|sci|snc|gie|de|du|des|la|le|les|et|d|l)$/i.test(w));
  return words.length >= 2 ? words.map((w) => fold(w)[0]).join("") : "";
}

function isSubsequence(needle: string, hay: string) {
  let i = 0;
  for (const c of hay) if (c === needle[i]) i++;
  return i === needle.length;
}

function isAbbreviation(short: string, long: string) {
  const a = short.split(" "), b = long.split(" ");
  if (!a.length || a.length > b.length || a.join(" ") === b.join(" ")) return false;
  return a.every((x, i) => b[i]!.startsWith(x));
}

export class EntityResolver {
  private entries: Entry[] = [];
  private people: Person[] = [];

  constructor(known: Known[] = []) {
    this.update(known);
  }

  update(known: Known[]) {
    this.known = [...known];
    const seen = new Set<string>();
    this.entries = [];
    this.people = [];
    for (const k of known) {
      if (!LINKABLE.has(k.category)) continue;
      const key = resolutionKey(k.category, k.value);
      if (!key || seen.has(`${k.category}:${key}`)) continue;
      seen.add(`${k.category}:${key}`);
      this.entries.push({ category: k.category, value: k.value.trim(), key });
      const parts = k.value.trim().replace(/\s+/g, " ").split(" ");
      // Targets of partial forms: full names (two parts or more), and a compound first name on
      // its own ("Pierre-Antoine" is the target of "PA").
      if (k.category === "PER" && parts.length >= 2 && !/^\p{L}\.?$/u.test(parts[0]!)) {
        this.people.push({ value: k.value.trim(), first: foldKey(parts[0]!), last: foldKey(parts.slice(1).join(" ")), initials: initialsOf(parts), firstInitials: initialsOf([parts[0]!]) });
      } else if (k.category === "PER" && parts.length === 1 && /^\p{L}{2,}(?:-\p{L}{2,})+$/u.test(parts[0]!)) {
        this.people.push({ value: k.value.trim(), first: foldKey(parts[0]!), last: "", initials: initialsOf(parts), firstInitials: initialsOf(parts) });
      }
    }
  }

  get size() {
    return this.entries.length;
  }

  private known: Known[] = [];

  /** A resolver that also knows `more` (names found in the text being processed). */
  extended(more: Known[]): EntityResolver {
    return new EntityResolver([...this.known, ...more]);
  }

  /**
   * The category this exact value is already known under, when it is known under one only
   * (a model that calls a known person an organisation keeps the person's token).
   */
  knownCategory(value: string): Category | null {
    const cats = new Set(this.entries.filter((e) => e.key === resolutionKey(e.category, value)).map((e) => e.category));
    if (cats.size === 1) return [...cats][0]!;
    // Known both ways (an earlier message filed a person as an organisation): a value starting
    // with a known first name is a person.
    const first = foldKey(value.trim().split(/[\s-]+/u)[0] ?? "");
    if (cats.has("PER") && FIRST_NAMES.has(first)) return "PER";
    return null;
  }

  /** The single known entity a detected value stands for, or null (unknown, exact, or ambiguous). */
  link(category: Category, value: string): Link | null {
    if (!LINKABLE.has(category)) return null;
    const key = resolutionKey(category, value);
    if (!key) return null;
    // A value already known as such ("FD", recorded alone by an earlier message) can still be a
    // partial form of a fuller name ("FairDeal"): initials, first name, surname, abbreviation are
    // still looked for. Typos are not: two known names that are close stay two entities.
    const exact = this.entries.some((e) => e.category === category && e.key === key);
    const same = this.entries.filter((e) => e.category === category && e.key !== key);
    const found = new Map<string, { reason: LinkReason; category: Category }>();
    const add = (v: string, r: LinkReason, c: Category = category) => resolutionKey(c, v) === key || found.has(v) || found.set(v, { reason: r, category: c });

    const raw = value.trim();
    const compact = raw.replace(/[.\s-]/g, "");
    const looksLikeInitials = /^\p{Lu}{2,4}$/u.test(compact) && !ACRONYMS.has(compact.toLowerCase());
    if (category === "PER" || looksLikeInitials) {
      const ini = letters(compact);
      if (looksLikeInitials) for (const p of this.people) if (p.initials === ini || p.firstInitials === ini) add(p.value, "initials", "PER");
    }
    if (category === "PER" && !looksLikeInitials) {
      const tokens = key.split(" ");
      const parts = raw.replace(/\s+/g, " ").split(" ");
      const firstPart = foldKey(parts[0] ?? "");
      if (parts.length === 1) {
        for (const p of this.people) {
          if (p.first === firstPart) add(p.value, "first_name");
          else if (p.last === firstPart) add(p.value, "surname");
        }
      } else if (/^\p{L}\.?$/u.test(parts[0]!)) {
        const last = foldKey(parts.slice(1).join(" "));
        for (const p of this.people) if (p.last === last && p.first[0] === firstPart[0]) add(p.value, "initial_surname");
      } else if (tokens.length >= 2) {
        // "Marchetti Hélène": surname first.
        for (const p of this.people) if (key === `${p.last} ${p.first}`) add(p.value, "surname");
      }
    }
    if (category !== "PER" && !looksLikeInitials) for (const e of same) if (isAbbreviation(key, e.key)) add(e.value, "abbreviation");
    if (category !== "PER" && looksLikeInitials) {
      const ini = letters(compact);
      // Word initials first: "NI" for Nova Industrie, "FD" for FairDeal (capitals inside one word).
      for (const e of same) if (wordInitials(e) === ini) add(e.value, "initials");
      // Then one word written in one piece: "FD" for "fairdeal" (first letter, then the others in order).
      if (!found.size) for (const e of same) if (!e.key.includes(" ") && e.key.length >= 5 && e.key[0] === ini[0] && isSubsequence(ini.slice(1), e.key.slice(1))) add(e.value, "initials");
    }
    if (!found.size && !exact) {
      const max = tolerance(key.length);
      if (max)
        for (const e of same)
          if (e.key[0] === key[0] && e.key.split(" ").length === key.split(" ").length && editDistance(key, e.key, max) <= max) add(e.value, "typo");
    }
    if (found.size !== 1) return null;
    const [[canonical, { reason, category: cat }]] = [...found.entries()] as [[string, { reason: LinkReason; category: Category }]];
    return { canonical, reason, category: cat };
  }

  /**
   * Finds variants the other recognizers miss: initials of known people (JM), a known first
   * name or surname alone, and typos of known names. Each span is kept only if it links to a
   * single known entity.
   */
  recognizer(): Recognizer {
    return { name: "resolver", kind: "dictionary", analyze: (text) => this.scan(text) };
  }

  private scan(text: string): Span[] {
    if (!this.entries.length) return [];
    const spans: Span[] = [];
    const push = (start: number, end: number, category: Category, detector: string, confidence: number) => spans.push({ start, end, category, confidence, detector });

    // Initials: JM, J.-M., JMB (upper case in the text).
    for (const m of text.matchAll(/(?<![\p{L}\p{N}])(?:\p{Lu}\.?-?){2,4}(?![\p{L}\p{N}])/gu)) {
      const v = m[0].replace(/[-.]$/, "");
      for (const cat of ["PER", "ORG", "PRJ"] as const) {
        if (this.link(cat, v)?.reason === "initials") {
          push(m.index!, m.index! + v.length, cat, "resolver.initials", 0.8);
          break;
        }
      }
    }

    // Word windows: a first name or surname alone (capitalised), and typos of known names.
    const words = [...text.matchAll(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu)].map((m) => ({ w: m[0], s: m.index!, e: m.index! + m[0].length }));
    // Window sizes in written words ("Jean-Michel" is one word): each known name's, plus 1 for partial forms.
    const counts = new Set([1, ...this.entries.map((e) => e.value.split(/\s+/u).length)]);
    for (let i = 0; i < words.length; i++) {
      for (const n of counts) {
        const win = words.slice(i, i + n);
        if (win.length < n) continue;
        const start = win[0]!.s, end = win[n - 1]!.e;
        const v = text.slice(start, end);
        const key = foldKey(v);
        const capitalised = /^\p{Lu}/u.test(v);
        // A lone lowercase word is too often an ordinary word ("matin" ≈ Martin): needs a capital or 7+ letters.
        if (n === 1 && !capitalised && key.length < 7) continue;
        if (n === 1 && capitalised && SENTENCE_WORDS.has(key) && (start === 0 || /[.!?]\s*$/.test(text.slice(0, start)))) continue;
        for (const cat of ["PER", "ORG", "PRJ"] as const) {
          const l = this.link(cat, v);
          if (!l) continue;
          if (l.reason === "typo" || ((l.reason === "first_name" || l.reason === "surname") && capitalised)) {
            push(start, end, cat, `resolver.${l.reason}`, 0.75);
            break;
          }
        }
      }
    }
    return spans;
  }
}
