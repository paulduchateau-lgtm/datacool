/**
 * Amount generalisation into ranges (port of Studio `transformations/amounts.py`).
 * Not reversible on purpose: restoration reports it instead of guessing.
 */
import { STUDIO } from "./generated/studio.js";

const BOUNDS = STUDIO.amount_bounds as readonly number[];
const UNITS: Record<string, number> = { "k€": 1e3, "K€": 1e3, "M€": 1e6, "Md€": 1e9 };
export const RANGE_MARK = "[montant : ";
export const RANGE_RE = /\[montant : [^\]]{1,40}\]/gu;

/** Port of Studio `numbers.parse`: spaces removed, "1.234,56", decimal comma or point. */
export function parseNumber(text: string): number | null {
  let t = text.trim().replace(/[   ]/gu, "").replace("€", "").replace("EUR", "");
  const commas = (t.match(/,/g) ?? []).length;
  if (commas === 1 && t.includes(".")) t = t.replace(/\./g, "").replace(",", ".");
  else if (commas === 1) t = t.replace(",", ".");
  return /^[+-]?(\d+\.?\d*|\.\d+)$/.test(t) ? Number(t) : null;
}

export function parseAmount(value: string): number | null {
  const m = /^\s*([\d   .,]*\d)\s?(k€|K€|M€|Md€)?/u.exec(value);
  if (!m) return null;
  const n = parseNumber(m[1]!);
  return n === null ? null : n * (UNITS[m[2] ?? ""] ?? 1);
}

/** Python `f"{x:g}"` for the bounds used here. */
const g = (x: number) => String(Number(x.toPrecision(6)));

export function fmtAmount(amount: number): string {
  for (const [limit, unit] of [[1e9, "Md€"], [1e6, "M€"], [1e3, "k€"]] as const) if (amount >= limit) return `${g(amount / limit)} ${unit}`;
  return `${g(amount)} €`;
}

export function toRange(value: string): string {
  const amount = parseAmount(value);
  if (amount === null) return RANGE_MARK + "non précisé]";
  for (let i = 0; i < BOUNDS.length - 1; i++) if (BOUNDS[i]! <= amount && amount < BOUNDS[i + 1]!) return `${RANGE_MARK}entre ${fmtAmount(BOUNDS[i]!)} et ${fmtAmount(BOUNDS[i + 1]!)}]`;
  return `${RANGE_MARK}plus de ${fmtAmount(BOUNDS[BOUNDS.length - 1]!)}]`;
}
