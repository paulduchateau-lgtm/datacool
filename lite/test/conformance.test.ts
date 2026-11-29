/**
 * Lite must give the same results as Datacool Studio. The vectors are produced by Studio itself
 * (scripts/export_from_studio.py); a difference here is a porting bug, never a vector to edit.
 */
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { toRange } from "../src/amounts.js";
import { consolidate } from "../src/consolidate.js";
import { TermRecognizer } from "../src/dictionary.js";
import { foldKey } from "../src/fold.js";
import { HeuristicRecognizer } from "../src/heuristics.js";
import { resolutionKey } from "../src/keys.js";
import { RuleRecognizer } from "../src/rules.js";
import { ALTERED_RE } from "../src/tokens.js";
import type { Category, Span } from "../src/types.js";
import { VALIDATORS } from "../src/validators.js";

const V = JSON.parse(readFileSync(new URL("../conformance/vectors.json", import.meta.url), "utf8"));
type VSpan = { text: string; category: string; detector: string; confidence: number; secret: boolean };

const view = (text: string, spans: Span[]) => spans.map((s) => ({ text: text.slice(s.start, s.end), category: s.category, detector: s.detector, confidence: s.confidence, secret: Boolean(s.secret) }));
const expected = (spans: VSpan[]) => spans.map(({ text, category, detector, confidence, secret }) => ({ text, category, detector, confidence, secret }));

describe("conformité avec Datacool Studio", () => {
  const cases: { text: string; spans: VSpan[] }[] = V.detect;
  it.each(cases.map((c, i) => ({ i, c })))("détection, texte $i", ({ c }) => {
    const spans = consolidate([...new RuleRecognizer().analyze(c.text), ...new HeuristicRecognizer().analyze(c.text)]);
    expect(view(c.text, spans)).toEqual(expected(c.spans));
  });

  it("dictionnaire", () => {
    const terms = V.dictionary.terms.map(([category, term]: [Category, string]) => ({ category, term }));
    const dict = new TermRecognizer(terms, { name: "dictionary", confidence: 0.95 });
    for (const c of V.dictionary.cases) expect(view(c.text, dict.analyze(c.text))).toEqual(expected(c.spans));
    const known = new TermRecognizer(terms, { name: "known_value", confidence: 0.9, minLength: 3, capitalisedSingleWords: true });
    for (const c of V.dictionary.capitalised) expect(view(c.text, known.analyze(c.text))).toEqual(expected(c.spans));
  });

  it("clés de résolution et de repli", () => {
    for (const k of V.resolution_keys) expect([k.value, resolutionKey(k.category, k.value)]).toEqual([k.value, k.key]);
    for (const k of V.fold_keys) expect([k.value, foldKey(k.value)]).toEqual([k.value, k.key]);
  });

  it("validateurs", () => {
    for (const [name, cases] of Object.entries(V.validators) as [string, { value: string; valid: boolean }[]][])
      for (const c of cases) expect([name, c.value, VALIDATORS[name]!(c.value)]).toEqual([name, c.value, c.valid]);
  });

  it("tranches de montant", () => {
    for (const r of V.ranges) expect([r.value, toRange(r.value)]).toEqual([r.value, r.range]);
  });

  it("jetons altérés", () => {
    for (const c of V.altered) {
      const got = [...c.text.matchAll(ALTERED_RE)].map((m) => ({ match: m[0], category: m[1]!.toUpperCase(), hex: m[2]!.toUpperCase(), start: m.index }));
      expect(got).toEqual(c.matches);
    }
  });
});
