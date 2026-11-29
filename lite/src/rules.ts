/**
 * Deterministic detection (port of Studio `recognizers/rules.py`). Patterns come from Studio
 * (`generated/studio.ts`), never rewritten by hand. A pattern match whose checksum fails is kept
 * with a lower confidence for IBANs (a typo in an IBAN is still an IBAN), dropped otherwise.
 */
import { STUDIO } from "./generated/studio.js";
import { compile } from "./pyre.js";
import type { Category, Recognizer, Span } from "./types.js";
import { VALIDATORS } from "./validators.js";

export const RULES = STUDIO.rules.map((r) => ({
  category: r.category as Category,
  detector: r.detector as string,
  pattern: compile(r.pattern),
  validator: r.validator ? VALIDATORS[r.validator] : null,
  secret: r.secret as boolean,
}));

export class RuleRecognizer implements Recognizer {
  name = "rules";
  kind = "rules" as const;

  analyze(text: string): Span[] {
    const spans: Span[] = [];
    for (const { category, detector, pattern, validator, secret } of RULES) {
      for (const m of text.matchAll(pattern)) {
        const g = m.length > 1 && m[1] ? 1 : 0;
        const [start, end] = m.indices![g]!;
        const value = m[g]!;
        let confidence: number;
        if (!validator) confidence = secret || category === "MAIL" || category === "TEL" ? 0.95 : 0.85;
        else if (validator(value)) confidence = 0.99;
        else if (detector === "rules.iban") confidence = 0.7;
        else continue;
        spans.push({ start, end, category, confidence, detector, secret });
      }
    }
    return spans;
  }
}
