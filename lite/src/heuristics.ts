/**
 * Heuristic recognizers for people, organisations, projects and places (port of Studio
 * `recognizers/heuristics.py`). A stopgap for NER: they catch common French patterns only.
 */
import { STUDIO } from "./generated/studio.js";
import { compile } from "./pyre.js";
import type { Category, Recognizer, Span } from "./types.js";

const H = Object.fromEntries(Object.entries(STUDIO.heuristics).map(([k, p]) => [k, compile(p)])) as Record<keyof typeof STUDIO.heuristics, RegExp>;
const FIRST_NAMES = new Set<string>(STUDIO.first_names);
const SENTENCE_WORDS = new Set<string>(STUDIO.sentence_words);

const span = (start: number, end: number, category: Category, confidence: number, detector: string): Span => ({ start, end, category, confidence, detector });

function skipSentenceWords(text: string, start: number, end: number): number | null {
  for (const w of text.slice(start, end).matchAll(/\S+/gu)) if (!SENTENCE_WORDS.has(w[0])) return start + w.index!;
  return null;
}

export class HeuristicRecognizer implements Recognizer {
  name = "heuristics";
  kind = "heuristics" as const;

  analyze(text: string): Span[] {
    const out: Span[] = [];
    const g = (m: RegExpMatchArray, n: number) => m.indices![n]!;
    for (const m of text.matchAll(H._CIVILITY)) out.push(span(...g(m, 1), "PER", 0.8, "heuristic.civility"));
    for (const m of text.matchAll(H._INITIAL)) out.push(span(...g(m, 0), "PER", 0.75, "heuristic.initial"));
    for (const m of text.matchAll(H._FIRST_LAST))
      if (FIRST_NAMES.has(m[1]!) && !SENTENCE_WORDS.has(m[2]!.split(/\s+/u)[0]!)) out.push(span(g(m, 1)[0], g(m, 2)[1], "PER", 0.8, "heuristic.first_name"));
    for (const m of text.matchAll(H._LEGAL)) {
      const start = skipSentenceWords(text, ...g(m, 1));
      if (start !== null) out.push(span(start, g(m, 0)[1], "ORG", 0.85, "heuristic.legal_form"));
    }
    for (const m of text.matchAll(H._ORG_AFTER)) out.push(span(...g(m, 0), "ORG", 0.7, "heuristic.org_noun"));
    for (const m of text.matchAll(H._ORG_BEFORE)) if (!SENTENCE_WORDS.has(m[1]!)) out.push(span(...g(m, 0), "ORG", 0.7, "heuristic.org_noun"));
    for (const m of text.matchAll(H._ORG_PREFIX)) out.push(span(...g(m, 1), "ORG", 0.65, "heuristic.org_prefix"));
    for (const m of text.matchAll(H._PROJECT)) out.push(span(...g(m, 1), "PRJ", 0.75, "heuristic.project"));
    for (const m of text.matchAll(H._ADDRESS)) out.push(span(...g(m, 0), "LOC", 0.8, "heuristic.address"));
    for (const m of text.matchAll(H._POSTCODE_CITY)) out.push(span(...g(m, 0), "LOC", 0.7, "heuristic.postcode"));
    for (const m of text.matchAll(H._SITE)) out.push(span(...g(m, 1), "LOC", 0.65, "heuristic.site"));
    return out;
  }
}
