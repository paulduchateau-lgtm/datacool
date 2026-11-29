/**
 * Mapping store in IndexedDB, in the extension's own origin (never the site's: a content script's
 * IndexedDB belongs to the page and the page could read it). Rows hold a blind index, a token and
 * a sealed value: never a value in clear, never a key.
 */
import type { MappingRow, MappingStore } from "@datacool/lite";

const DB = "datacool";
const STORE = "mappings";
const META = "meta";

export function openDb(name = DB): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(name, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      const s = db.createObjectStore(STORE, { keyPath: "token" });
      s.createIndex("digest", "digest", { unique: true });
      db.createObjectStore(META);
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

const done = <T>(req: IDBRequest<T>) =>
  new Promise<T>((resolve, reject) => {
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });

export class IdbMappingStore implements MappingStore {
  constructor(private db: IDBDatabase) {}

  private os(mode: IDBTransactionMode) {
    return this.db.transaction(STORE, mode).objectStore(STORE);
  }

  async byDigest(digest: string) {
    return (await done(this.os("readonly").index("digest").get(digest))) as MappingRow | undefined;
  }

  async byToken(token: string) {
    return (await done(this.os("readonly").get(token))) as MappingRow | undefined;
  }

  /** Atomic on both keys: the primary key (token) and the unique digest index. */
  async insert(row: MappingRow) {
    try {
      await done(this.os("readwrite").add({ ...row }));
      return "ok" as const;
    } catch (e) {
      if ((e as DOMException)?.name !== "ConstraintError") throw e;
      return (await this.byDigest(row.digest)) ? ("digest_taken" as const) : ("token_taken" as const);
    }
  }

  async all() {
    return (await done(this.os("readonly").getAll())) as MappingRow[];
  }

  async count() {
    return done(this.os("readonly").count());
  }

  async clear() {
    await done(this.os("readwrite").clear());
    await done(this.db.transaction(META, "readwrite").objectStore(META).clear());
  }

  /** Small sealed blobs (the dictionary), kept next to the mappings and sealed the same way. */
  async getMeta(key: string) {
    return (await done(this.db.transaction(META, "readonly").objectStore(META).get(key))) as Uint8Array | undefined;
  }

  async setMeta(key: string, value: Uint8Array) {
    await done(this.db.transaction(META, "readwrite").objectStore(META).put(value, key));
  }
}
