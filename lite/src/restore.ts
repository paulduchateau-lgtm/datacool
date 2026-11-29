/**
 * Deterministic restoration (port of Studio `restoration/service.py`). Exact pseudonyms are
 * replaced. Everything else is reported, never guessed: unknown tokens, altered tokens (missing
 * brackets, lower case…), generalised amounts and deleted values.
 */
import { RANGE_RE } from "./amounts.js";
import { ALTERED_RE, DELETED } from "./tokens.js";

export type IssueCode = "unknown_token" | "altered_token" | "non_restorable_amount" | "deleted_value";

export interface Issue {
  code: IssueCode;
  start: number;
  end: number;
  token?: string;
  suggestion?: string;
}

export interface Restored {
  text: string;
  replaced: number;
  issues: Issue[];
}

export type Lookup = (token: string) => Promise<string | undefined>;

export async function restoreText(text: string, lookup: Lookup, opts: { acceptAltered?: boolean } = {}): Promise<Restored> {
  const issues: Issue[] = [];
  let out = "";
  let cursor = 0;
  let replaced = 0;
  for (const m of text.matchAll(ALTERED_RE)) {
    const token = `[[${m[1]!.toUpperCase()}_${m[2]!.toUpperCase()}]]`;
    const exact = m[0] === token;
    const start = m.index!;
    const end = start + m[0].length;
    const value = await lookup(token);
    if (value === undefined) {
      if (exact) issues.push({ code: "unknown_token", start, end, token: m[0] });
      continue;
    }
    if (!exact) {
      issues.push({ code: "altered_token", start, end, token: m[0], suggestion: token });
      if (!opts.acceptAltered) continue;
    }
    out += text.slice(cursor, start) + value;
    cursor = end;
    replaced++;
  }
  out += text.slice(cursor);
  for (const m of out.matchAll(RANGE_RE)) issues.push({ code: "non_restorable_amount", start: m.index!, end: m.index! + m[0].length });
  for (let i = out.indexOf(DELETED); i >= 0; i = out.indexOf(DELETED, i + 1)) issues.push({ code: "deleted_value", start: i, end: i + DELETED.length });
  return { text: out, replaced, issues };
}

/**
 * Restores a streamed answer chunk by chunk. A token can be split across chunks, so the text
 * from an unclosed "[" is held back until it closes, or until it is clearly not a token.
 */
export class StreamRestorer {
  private pending = "";
  private chain: Promise<void> = Promise.resolve();
  readonly issues: Issue[] = [];
  private offset = 0;

  constructor(
    private lookup: Lookup,
    private emit: (text: string) => void,
    private opts: { acceptAltered?: boolean } = {},
  ) {}

  push(delta: string) {
    this.pending += delta;
    let open = this.pending.lastIndexOf("[");
    while (open > 0 && this.pending[open - 1] === "[") open--; // hold the whole "[[" run
    const holdFrom = open >= 0 && !this.pending.includes("]]", open) && this.pending.length - open < 32 ? open : this.pending.length;
    const cut = holdFrom;
    const ready = this.pending.slice(0, cut);
    this.pending = this.pending.slice(cut);
    if (ready) this.process(ready);
  }

  private process(segment: string) {
    this.chain = this.chain.then(async () => {
      const r = await restoreText(segment, this.lookup, this.opts);
      for (const i of r.issues) this.issues.push({ ...i, start: i.start + this.offset, end: i.end + this.offset });
      this.offset += r.text.length;
      this.emit(r.text);
    });
  }

  async end(): Promise<void> {
    if (this.pending) this.process(this.pending);
    this.pending = "";
    await this.chain;
  }
}
