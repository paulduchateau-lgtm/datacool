/**
 * Datacool Lite engine: detect, apply the policy, check the result, restore.
 *
 *   const lite = new DatacoolLite({ vault, policy: DETERMINISTIC, dictionary: terms });
 *   const { text } = await lite.pseudonymize("Point avec Hélène Marchetti (Nova Industrie)");
 *   const back = await lite.restore(answerFromLlm);
 *
 * Fail closed: a policy requiring NER without a ready NER engine throws `ner_unavailable`; a
 * protected identifier still visible after transformation throws `transmission_blocked`.
 */
import { toRange } from "./amounts.js";
import { consolidate } from "./consolidate.js";
import { TermRecognizer, type Term } from "./dictionary.js";
import { PrivacyError } from "./errors.js";
import { HeuristicRecognizer } from "./heuristics.js";
import { validatePolicy, type Policy, type Transformation } from "./policy.js";
import { restoreText, StreamRestorer, type Restored } from "./restore.js";
import { RANGE_RE } from "./amounts.js";
import { RuleRecognizer } from "./rules.js";
import { DELETED, TOKEN_RE } from "./tokens.js";
import type { Recognizer, Span } from "./types.js";
import type { Vault } from "./vault.js";
import type { EntityResolver, LinkReason } from "./resolve.js";

export interface Detection extends Span {
  value: string;
  transformation: Transformation | "delete";
  replacement: string;
  /** Set when the value was read as a variant of a known one and given that one's token. */
  link?: { canonical: string; reason: LinkReason };
}

export interface Pseudonymized {
  text: string;
  detections: Detection[];
  /** Warnings that do not block: possible names left in clear. */
  warnings: { code: "residual_possible_name"; category: string }[];
}

export interface LiteOptions {
  vault: Vault;
  policy: Policy;
  dictionary?: Term[];
  /** Extra engines, e.g. a GLiNER worker (kind: "ner"). */
  recognizers?: Recognizer[];
  /** Variants (typos, initials, partial names) linked to known entities. */
  resolver?: EntityResolver;
}

const rules = new RuleRecognizer();
const LINKABLE_CATS = new Set(["PER", "ORG", "PRJ"]);
const heuristics = new HeuristicRecognizer();

export class DatacoolLite {
  private dictionary: TermRecognizer;
  private extra: Recognizer[];

  constructor(private o: LiteOptions) {
    validatePolicy(o.policy);
    this.dictionary = new TermRecognizer(o.dictionary ?? [], { name: "dictionary", confidence: 0.95 });
    this.extra = o.recognizers ?? [];
  }

  get policy() {
    return this.o.policy;
  }

  /** Replaces the business dictionary (people, organisations, projects and their aliases). */
  setDictionary(terms: Term[]) {
    this.dictionary = new TermRecognizer(terms, { name: "dictionary", confidence: 0.95 });
  }

  private nerEngines() {
    return this.extra.filter((r) => r.kind === "ner");
  }

  /** True when the policy can be honoured right now (NER present and ready if required). */
  canRun(): boolean {
    return this.o.policy.ner !== "required" || this.nerEngines().some((r) => r.ready?.() !== false);
  }

  async analyze(text: string): Promise<Span[]> {
    const ner = this.nerEngines();
    const readyNer = ner.filter((r) => r.ready?.() !== false);
    if (this.o.policy.ner === "required" && !readyNer.length) throw new PrivacyError("ner_unavailable");
    const spans: Span[] = [];
    if (this.o.policy.ner !== "off") for (const r of readyNer) spans.push(...(await r.analyze(text)));
    spans.push(...rules.analyze(text), ...heuristics.analyze(text));
    for (const r of this.extra) if (r.kind !== "ner") spans.push(...(await r.analyze(text)));
    spans.push(...this.dictionary.analyze(text));
    if (this.o.resolver) spans.push(...this.o.resolver.recognizer().analyze(text) as Span[]);
    return consolidate(spans);
  }

  /** `separate`: values the user chose to keep apart from what they were linked to. */
  async pseudonymize(text: string, opts: { separate?: string[] } = {}): Promise<Pseudonymized> {
    const separate = new Set((opts.separate ?? []).map((v) => v.trim()));
    let spans = await this.analyze(text);
    // Names found in this very text count at once: "Pierre-Antoine … PA" in one message.
    let resolver = this.o.resolver;
    if (resolver) {
      const found = spans
        .filter((s) => (s.category === "PER" || s.category === "ORG" || s.category === "PRJ") && !s.detector.startsWith("resolver."))
        .map((s) => ({ category: s.category, value: text.slice(s.start, s.end) }))
        .filter((k) => !resolver!.link(k.category, k.value) && !resolver!.knownCategory(k.value)); // already known: nothing to learn
      // Learn only the names that are not themselves a variant of another one found here ("PA"
      // is not learnt as a person when "Pierre-Antoine" is in the same text).
      const learnt = found.filter((k, i) => !resolver!.extended(found.filter((_, j) => j !== i)).link(k.category, k.value));
      const wider = resolver.extended(learnt);
      if (wider.size > resolver.size) {
        resolver = wider;
        spans = consolidate([...spans, ...(wider.recognizer().analyze(text) as Span[])]);
      }
    }
    const detections: Detection[] = [];
    let out = "";
    let cursor = 0;
    for (const s of spans) {
      const value = text.slice(s.start, s.end);
      const t: Transformation = s.secret ? "delete" : this.o.policy.rules[s.category];
      let replacement = value;
      let link = t === "token" && !separate.has(value.trim()) ? (resolver?.link(s.category, value) ?? undefined) : undefined;
      // Same value already known under another category (a person the model calls an organisation):
      // keep the known category, hence the same token.
      if (t === "token" && !link && resolver && LINKABLE_CATS.has(s.category)) {
        const known = resolver.knownCategory(value);
        if (known && known !== s.category && LINKABLE_CATS.has(known)) {
          s.category = known;
          link = { canonical: value, reason: "known_category", category: known };
        }
      }
      if (link) s.category = link.category; // the variant is the known entity, with its category
      if (t === "token") replacement = await this.o.vault.tokenFor(s.category, link ? link.canonical : value);
      else if (t === "range") replacement = toRange(value);
      else if (t === "delete") replacement = DELETED;
      detections.push({ ...s, value, transformation: t, replacement, ...(link ? { link } : {}) });
      out += text.slice(cursor, s.start) + replacement;
      cursor = s.end;
    }
    out += text.slice(cursor);
    return { text: out, detections, warnings: this.control(out) };
  }

  /**
   * Second analysis of the result before anything leaves (port of Studio `exports/control.py`).
   * Blocking: a validated identifier, an e-mail, a phone number or a secret still visible.
   */
  private control(output: string): Pseudonymized["warnings"] {
    let masked = output;
    for (const re of [TOKEN_RE, RANGE_RE]) masked = masked.replace(re, (m) => " ".repeat(m.length));
    masked = masked.split(DELETED).join(" ".repeat(DELETED.length));
    for (const s of rules.analyze(masked)) {
      if (!s.secret && this.o.policy.rules[s.category] === "keep") continue;
      if (s.secret || s.confidence >= 0.99 || s.category === "MAIL" || s.category === "TEL") throw new PrivacyError("transmission_blocked", { category: s.category });
    }
    const leftDictionary = this.dictionary.analyze(masked).filter((s) => this.o.policy.rules[s.category] !== "keep");
    if (leftDictionary.length) throw new PrivacyError("transmission_blocked", { category: leftDictionary[0]!.category });
    return heuristics
      .analyze(masked)
      .filter((s) => this.o.policy.rules[s.category] === "token")
      .map((s) => ({ code: "residual_possible_name" as const, category: s.category }));
  }

  restore(text: string, opts: { acceptAltered?: boolean } = {}): Promise<Restored> {
    return restoreText(text, (t) => this.o.vault.valueOf(t), opts);
  }

  streamRestorer(emit: (text: string) => void, opts: { acceptAltered?: boolean } = {}) {
    return new StreamRestorer((t) => this.o.vault.valueOf(t), emit, opts);
  }
}
