/**
 * Business dictionary (port of Studio `recognizers/dictionary.py`): exact lookup of folded terms
 * (case and accents ignored), on word boundaries, longest term first. The cost depends on the
 * text, not on the number of terms.
 */
import { fold } from "./fold.js";
import { isWord } from "./pyre.js";
import type { Category, Recognizer, Span } from "./types.js";

type Order = [number, string, string];
type Entry = { order: Order; category: Category; single: boolean };

const cmpStr = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);
const cmpOrder = (a: Order, b: Order) => a[0] - b[0] || cmpStr(a[1], b[1]) || cmpStr(a[2], b[2]);
const STARTS = /(?<![\p{L}\p{N}_])\S/gu;

export interface Term {
  category: Category;
  term: string;
}

export class TermRecognizer implements Recognizer {
  readonly name: string;
  readonly kind = "dictionary" as const;
  private terms = new Map<string, Entry[]>();
  private longest = new Map<string, number>();

  constructor(
    terms: Term[],
    private opts: { name?: string; confidence?: number; minLength?: number; capitalisedSingleWords?: boolean } = {},
  ) {
    this.name = opts.name ?? "dictionary";
    const minLength = opts.minLength ?? 2;
    const seen = new Set<string>();
    for (const { category, term: raw } of terms) {
      if (raw.trim().length < minLength) continue;
      const term = raw.split(/\s+/u).filter(Boolean).join(" ");
      const id = `${category}\u0000${term}`;
      if (seen.has(id)) continue;
      seen.add(id);
      const folded = fold(term).split(/\s+/u).filter(Boolean).join(" ");
      const list = this.terms.get(folded) ?? [];
      list.push({ order: [-term.length, category, term], category, single: !term.includes(" ") });
      this.terms.set(folded, list);
      const head = folded.slice(0, 2);
      this.longest.set(head, Math.max(this.longest.get(head) ?? 0, folded.length));
    }
  }

  get size() {
    return this.terms.size;
  }

  analyze(text: string): Span[] {
    if (!this.terms.size) return [];
    const confidence = this.opts.confidence ?? 0.95;
    const { folded, origin } = singleSpaced(fold(text));
    const ends: number[] = [];
    for (let j = 1; j <= folded.length; j++) if (j === folded.length || !isWord(folded[j])) ends.push(j);
    const out: Span[] = [];
    for (const s of folded.matchAll(STARTS)) {
      const i = s.index!;
      const longest = this.longest.get(folded.slice(i, i + 2));
      if (longest === undefined) continue;
      const found: { order: Order; category: Category; single: boolean; j: number }[] = [];
      for (let k = bisectRight(ends, i); k < ends.length && ends[k]! <= i + longest; k++) {
        const j = ends[k]!;
        for (const e of this.terms.get(folded.slice(i, j)) ?? []) found.push({ ...e, j });
      }
      found.sort((a, b) => cmpOrder(a.order, b.order) || cmpStr(a.category, b.category) || Number(a.single) - Number(b.single) || a.j - b.j);
      const begin = origin[i]!;
      for (const f of found) {
        const first = text[begin]!;
        const upper = first !== first.toLowerCase() && first === first.toUpperCase();
        if (!(f.single && this.opts.capitalisedSingleWords && !upper)) out.push({ start: begin, end: origin[f.j - 1]! + 1, category: f.category, confidence, detector: this.name });
      }
    }
    return out;
  }
}

function bisectRight(a: number[], x: number) {
  let lo = 0;
  let hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (x < a[mid]!) hi = mid;
    else lo = mid + 1;
  }
  return lo;
}

/** Whitespace runs reduced to one space, and the original offset of each character (plus the end). */
function singleSpaced(folded: string) {
  let out = "";
  const origin: number[] = [];
  let last = 0;
  for (const m of folded.matchAll(/\s+/gu)) {
    out += folded.slice(last, m.index) + " ";
    for (let k = last; k <= m.index!; k++) origin.push(k);
    last = m.index! + m[0].length;
  }
  out += folded.slice(last);
  for (let k = last; k <= folded.length; k++) origin.push(k);
  return { folded: out, origin };
}
