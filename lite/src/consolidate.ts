/**
 * Merges the results of every recognizer (port of Studio `recognizers/consolidate.py`).
 * Overlaps are resolved greedily by tier, then confidence, then length: checksum-validated
 * identifiers, structural patterns and secrets first, then the dictionary, then everything else
 * (model, heuristics). A secret flag is sticky.
 */
import { STUDIO } from "./generated/studio.js";
import type { Span } from "./types.js";

const STRUCTURAL = new Set<string>(STUDIO.structural);

function tier(s: Span): number {
  if (s.secret || STRUCTURAL.has(s.detector) || (s.detector.startsWith("rules.") && s.confidence >= 0.99)) return 2;
  if (s.detector === "dictionary") return 1;
  return 0;
}

export function consolidate(spans: Span[]): Span[] {
  const ordered = [...spans].sort((a, b) => tier(b) - tier(a) || b.confidence - a.confidence || b.end - b.start - (a.end - a.start) || a.start - b.start);
  const kept: Span[] = [];
  for (const span of ordered) {
    if (span.end <= span.start) continue;
    const overlapping = kept.filter((k) => k.start < span.end && span.start < k.end);
    if (!overlapping.length) kept.push(span);
    else if (span.secret) for (const k of overlapping) if (!k.secret) kept[kept.indexOf(k)] = { ...k, secret: true };
  }
  return kept.sort((a, b) => a.start - b.start);
}
