import { STUDIO } from "./generated/studio.js";

export type Category = (typeof STUDIO.categories)[number];
export const CATEGORIES = STUDIO.categories as readonly Category[];

/** A detected value. Offsets are JavaScript string offsets (UTF-16 code units) in the text given. */
export interface Span {
  start: number;
  end: number;
  category: Category;
  confidence: number;
  /** e.g. "rules.iban", "heuristic.civility", "dictionary", "ner.gliner" */
  detector: string;
  /** Authentication secrets are always deleted, never mapped, whatever the policy says. */
  secret?: boolean;
}

/**
 * A detection engine. It must run locally, must not perform network calls and must treat the
 * text as data. `kind: "ner"` marks a neural engine: a policy that requires NER checks that one
 * is present and ready, and never falls back silently to rules.
 */
export interface Recognizer {
  name: string;
  kind?: "rules" | "heuristics" | "dictionary" | "ner";
  /** NER only: false while the model is not loaded or cannot run on this device. */
  ready?(): boolean;
  analyze(text: string): Span[] | Promise<Span[]>;
}
