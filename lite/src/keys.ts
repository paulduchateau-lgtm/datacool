/**
 * Resolution keys (port of Studio `entity_resolution/keys.py`): which written forms are the same
 * value for sure. Only lossless normalisations; anything needing judgment is not merged.
 */
import { foldKey } from "./fold.js";
import type { Category } from "./types.js";

const CIVILITY = /^(m|mm|mme|mlle|monsieur|madame|mademoiselle|maitre|me|dr|docteur|pr|professeur)\s+/u;
const LEGAL = new Set(["sas", "sarl", "sa", "sasu", "eurl", "sci", "snc", "scop", "scm", "selarl", "gie", "gmbh", "ltd", "llc", "inc"]);
const PROJECT_WORDS = new Set(["projet", "operation", "programme", "chantier", "code", "name"]);

export function resolutionKey(category: Category, value: string): string {
  if (category === "MAIL") return value.trim().toLowerCase();
  if (category === "TEL") {
    let digits = value.replace(/\D/g, "");
    if (digits.startsWith("0033")) digits = "0" + digits.slice(4);
    else if (digits.startsWith("33") && digits.length === 11) digits = "0" + digits.slice(2);
    return digits;
  }
  if (category === "REF") return value.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  const k = foldKey(value);
  if (category === "PER") return k.replace(CIVILITY, "");
  if (category === "ORG") return k.split(" ").filter((t) => t && !LEGAL.has(t)).join(" ");
  if (category === "PRJ") return k.split(" ").filter((t) => t && !PROJECT_WORDS.has(t)).join(" ");
  return k;
}
