/**
 * Translates a Python `re` pattern (as exported from Datacool Studio) into an equivalent
 * JavaScript RegExp. Python's `\b`, `\w` and `\d` are Unicode-aware on str; JavaScript's are
 * ASCII-only, even with the `u` flag. Without this translation "Hélène" would be cut in three
 * words (the bug found in GLiNER.js).
 */
const W = "\\p{L}\\p{N}_";
const WORD = `[${W}]`;
const BOUNDARY = `(?:(?<=${WORD})(?!${WORD})|(?<!${WORD})(?=${WORD}))`;

export function pyToJs(pattern: string): { source: string; flags: string } {
  let flags = "gud";
  let p = pattern;
  const inline = /^\(\?([aiLmsux]+)\)/.exec(p);
  if (inline) {
    if (inline[1].includes("i")) flags += "i";
    if (inline[1].includes("m")) flags += "m";
    if (inline[1].includes("s")) flags += "s";
    p = p.slice(inline[0].length);
  }
  let out = "";
  let inClass = false;
  let classStart = -1;
  for (let i = 0; i < p.length; i++) {
    const c = p[i];
    if (c === "\\") {
      const n = p[++i];
      if (n === undefined) throw new Error(`pattern ends with a backslash: ${pattern}`);
      if (inClass) {
        if (n === "w") out += W;
        else if (n === "d") out += "\\p{Nd}";
        else if (n === "W" || n === "D" || n === "b") throw new Error(`unsupported \\${n} in class: ${pattern}`);
        else if (/[A-Za-z0-9]/.test(n) || "^$\\.*+?()[]{}|/-".includes(n)) out += "\\" + n;
        else out += n; // identity escape ("\"", "\'") is a syntax error with the u flag
      } else if (n === "b") out += BOUNDARY;
      else if (n === "B") out += `(?:(?<=${WORD})(?=${WORD})|(?<!${WORD})(?!${WORD}))`;
      else if (n === "w") out += WORD;
      else if (n === "W") out += `[^${W}]`;
      else if (n === "d") out += "\\p{Nd}";
      else if (n === "D") out += "\\P{Nd}";
      else if (/[A-Za-z0-9]/.test(n) || "^$\\.*+?()[]{}|/".includes(n)) out += "\\" + n;
      else out += n; // identity escape (e.g. "\-" outside a class) is a syntax error with the u flag
      continue;
    }
    if (!inClass && c === "[") {
      inClass = true;
      classStart = out.length + 1;
      out += c;
      if (p[i + 1] === "^") out += p[++i];
      continue;
    }
    if (inClass && c === "]" && out.length > classStart) {
      inClass = false;
      out += c;
      continue;
    }
    if (!inClass && c === "(" && p.startsWith("(?P<", i)) {
      out += "(?<";
      i += 3;
      continue;
    }
    out += c;
  }
  return { source: out, flags };
}

export function compile(pattern: string): RegExp {
  const { source, flags } = pyToJs(pattern);
  return new RegExp(source, flags);
}

export const WORD_CHAR = new RegExp(WORD, "u");
export const isWord = (c: string | undefined) => c !== undefined && WORD_CHAR.test(c);
