/**
 * Mappings value ↔ pseudonym, per project. The store only ever sees a blind index (HMAC), the
 * pseudonym and the sealed value: never a value in clear, never a key. The key stays with the
 * caller (a server secret, or a non-extractable CryptoKey in the browser), apart from the data.
 */
import { hmacHex, open, seal, type ProjectKeys } from "./crypto.js";
import { resolutionKey } from "./keys.js";
import { newToken } from "./tokens.js";
import type { Category } from "./types.js";

export interface MappingRow {
  token: string;
  category: Category;
  /** HMAC-SHA256(lookup key, "CAT:resolution key"), hex */
  digest: string;
  sealed: Uint8Array;
}

/** Storage for mapping rows. `insert` must be atomic on both `digest` and `token` (unique per project). */
export interface MappingStore {
  byDigest(digest: string): Promise<MappingRow | undefined>;
  byToken(token: string): Promise<MappingRow | undefined>;
  insert(row: MappingRow): Promise<"ok" | "digest_taken" | "token_taken">;
}

export class MemoryStore implements MappingStore {
  private d = new Map<string, MappingRow>();
  private t = new Map<string, MappingRow>();
  async byDigest(digest: string) {
    return this.d.get(digest);
  }
  async byToken(token: string) {
    return this.t.get(token);
  }
  async insert(row: MappingRow) {
    if (this.d.has(row.digest)) return "digest_taken" as const;
    if (this.t.has(row.token)) return "token_taken" as const;
    this.d.set(row.digest, row);
    this.t.set(row.token, row);
    return "ok" as const;
  }
  get size() {
    return this.d.size;
  }
}

export class Vault {
  private tokens = new Map<string, string>();
  private values = new Map<string, string>();

  constructor(
    private keys: ProjectKeys,
    private store: MappingStore,
    /** 0–15: first hex digit of the tokens this vault creates (one per generator). */
    private generator = 1,
  ) {}

  get projectId() {
    return this.keys.projectId;
  }

  private aad(digest: string) {
    return `${this.keys.projectId}:mapping:${digest}:value`;
  }

  /** Stable pseudonym of a value in this project: the same written forms get the same token. */
  async tokenFor(category: Category, value: string): Promise<string> {
    const digest = await hmacHex(this.keys.lookup, `${category}:${resolutionKey(category, value)}`);
    const cached = this.tokens.get(digest);
    if (cached) return cached;
    for (let attempt = 0; attempt < 32; attempt++) {
      const found = await this.store.byDigest(digest);
      if (found) {
        this.tokens.set(digest, found.token);
        return found.token;
      }
      const token = newToken(category, this.generator);
      const r = await this.store.insert({ token, category, digest, sealed: await seal(this.keys.data, value, this.aad(digest)) });
      if (r === "ok") {
        this.tokens.set(digest, token);
        this.values.set(token, value);
        return token;
      }
      // digest_taken: another writer won the race, read its token. token_taken: draw again.
    }
    throw new Error("vault: no free pseudonym after 32 attempts");
  }

  /** Original value of a token of this project, or undefined (never guessed). */
  async valueOf(token: string): Promise<string | undefined> {
    const cached = this.values.get(token);
    if (cached !== undefined) return cached;
    const row = await this.store.byToken(token);
    if (!row) return undefined;
    const value = await open(this.keys.data, row.sealed, this.aad(row.digest));
    this.values.set(token, value);
    return value;
  }
}
