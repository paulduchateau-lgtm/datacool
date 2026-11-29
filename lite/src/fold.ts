/**
 * Length-preserving folding (port of Studio `recognizers/fold.py`): lower case, no accents,
 * one character in, one character out, so offsets found in folded text are valid in the original.
 */
import { isWord } from "./pyre.js";

export function foldChar(c: string): string {
  const base = c.normalize("NFD")[0]?.toLowerCase() ?? c;
  return base.length === 1 ? base : c;
}

/** Folds each UTF-16 code unit of the BMP; astral characters are kept as they are (as in Python). */
export function fold(text: string): string {
  let out = "";
  for (let i = 0; i < text.length; i++) {
    const code = text.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff && i + 1 < text.length) {
      out += text[i] + text[i + 1];
      i++;
    } else out += foldChar(text[i]);
  }
  return out;
}

export const normaliseSpaces = (text: string) => text.split(/\s+/u).filter(Boolean).join(" ");

/** Comparison key: folded, punctuation reduced to spaces, single spaces. */
export function foldKey(text: string): string {
  let cleaned = "";
  for (const c of fold(text)) cleaned += isWord(c) && c !== "_" ? c : " ";
  return normaliseSpaces(cleaned);
}
