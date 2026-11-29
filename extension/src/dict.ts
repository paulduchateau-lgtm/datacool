/** Text and JSON formats of the business dictionary (no engine code: the options page imports it). */
import type { Term } from "@datacool/lite";

const CATS = new Set(["PER", "ORG", "PRJ", "LOC", "REF", "MAIL", "TEL"]);

/** Trims, drops empty and one-letter terms, removes duplicates (case-insensitive per category). */
export function normalizeTerms(terms: Term[]): Term[] {
  const seen = new Set<string>();
  const out: Term[] = [];
  for (const t of terms) {
    const term = (t.term ?? "").replace(/\s+/g, " ").trim();
    if (term.length < 2 || !CATS.has(t.category)) continue;
    const k = `${t.category}:${term.toLocaleLowerCase("fr")}`;
    if (seen.has(k)) continue;
    seen.add(k);
    out.push({ category: t.category, term });
  }
  return out;
}

/**
 * Text format of the dictionary editor: one term per line, category first.
 *   PER: Hélène Marchetti
 *   ORG: Nova Industrie
 * A line without a known prefix is a person. Lines starting with # are comments.
 */
export function parseDictionary(text: string): Term[] {
  const terms: Term[] = [];
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) continue;
    const m = line.match(/^([A-Z]{3,4})\s*:\s*(.+)$/);
    if (m && CATS.has(m[1]!)) terms.push({ category: m[1] as Term["category"], term: m[2]! });
    else terms.push({ category: "PER", term: line });
  }
  return normalizeTerms(terms);
}

export function formatDictionary(terms: Term[]): string {
  return terms.map((t) => `${t.category}: ${t.term}`).join("\n");
}
