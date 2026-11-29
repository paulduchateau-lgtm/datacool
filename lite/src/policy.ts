/**
 * Privacy policies. Same categories and transformations as Studio (ADR 0014), minus `shift`
 * (date shifting needs Studio's lookup key) and the structured-data transformations.
 *
 * `ner`:
 * - "required": a neural engine must be present and ready, otherwise analysis fails with
 *   `ner_unavailable`. Never a silent fallback to rules.
 * - "optional": used when ready, otherwise rules, heuristics and dictionary only.
 * - "off": deterministic detection only, by explicit choice.
 */
import type { Category } from "./types.js";

export type Transformation = "token" | "range" | "delete" | "keep";

export interface Policy {
  rules: Record<Category, Transformation>;
  ner: "required" | "optional" | "off";
}

const base: Record<Category, Transformation> = { PER: "token", ORG: "token", PRJ: "token", MAIL: "token", TEL: "token", REF: "token", MNT: "range", LOC: "keep", DATE: "keep" };

/** Studio's "juridique-standard" template: people, organisations and projects need NER. */
export const STUDIO_STANDARD: Policy = { rules: { ...base }, ner: "required" };

/** Deterministic only: rules, heuristics and the business dictionary. Names absent from the dictionary can be missed. */
export const DETERMINISTIC: Policy = { rules: { ...base }, ner: "off" };

export function validatePolicy(p: Policy): void {
  for (const [cat, t] of Object.entries(p.rules)) {
    if (t === "range" && cat !== "MNT") throw new Error(`policy: "range" is reserved to MNT (got ${cat})`);
    if (!["token", "range", "delete", "keep"].includes(t)) throw new Error(`policy: unknown transformation ${t}`);
  }
  if (!["required", "optional", "off"].includes(p.ner)) throw new Error(`policy: unknown ner mode ${p.ner}`);
}
