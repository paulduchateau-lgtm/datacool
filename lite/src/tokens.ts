/**
 * Pseudonyms, same format as Datacool Studio: `[[PER_7F2A91]]`, 6 upper-case hex digits,
 * random (never derived from the value). To avoid collisions between independent generators
 * (Studio, a server, each device), each Lite generator owns one value of the first hex digit.
 */
import { STUDIO } from "./generated/studio.js";
import { compile } from "./pyre.js";
import type { Category } from "./types.js";

const CATS = STUDIO.categories.join("|");
export const TOKEN_RE = new RegExp(`\\[\\[(${CATS})_([0-9A-F]{6})\\]\\]`, "gu");
/** Tolerant form used by restoration (Studio `restoration/service.py`). */
export const ALTERED_RE = compile(STUDIO.altered_token);
export const DELETED = "[supprimé]";

export function isToken(s: string) {
  return new RegExp(`^${TOKEN_RE.source}$`, "u").test(s);
}

/** `generator`: 0–15, the first hex digit of every token this generator creates. */
export function newToken(category: Category, generator: number): string {
  if (!Number.isInteger(generator) || generator < 0 || generator > 15) throw new RangeError("generator must be 0–15");
  const bytes = crypto.getRandomValues(new Uint8Array(3));
  const rest = (((bytes[0]! << 16) | (bytes[1]! << 8) | bytes[2]!) & 0xfffff).toString(16).padStart(5, "0");
  return `[[${category}_${(generator.toString(16) + rest).toUpperCase()}]]`;
}
