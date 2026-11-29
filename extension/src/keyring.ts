/**
 * Master key from a passphrase (PBKDF2-SHA256, Web Crypto). Nothing secret is written to disk:
 * the extension keeps only a random salt and a verifier (HMAC of a fixed label under a key
 * derived from the master key). Once unlocked, the master key lives in `chrome.storage.session`
 * (memory only, cleared when the browser closes, not readable by content scripts) so the service
 * worker can restart without asking again.
 */
const enc = new TextEncoder();
export const PBKDF2_ITERATIONS = 600_000;
export const MIN_PASSPHRASE = 12;

const hex = (b: ArrayBuffer | Uint8Array) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");

export async function deriveMaster(passphrase: string, salt: Uint8Array<ArrayBuffer>, iterations = PBKDF2_ITERATIONS): Promise<Uint8Array<ArrayBuffer>> {
  const base = await crypto.subtle.importKey("raw", enc.encode(passphrase.normalize("NFC")), "PBKDF2", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations }, base, 256));
}

export async function verifierOf(master: Uint8Array<ArrayBuffer>): Promise<string> {
  const k = await crypto.subtle.importKey("raw", master, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", k, enc.encode("datacool-extension/verifier/v1")));
}

export interface KeyRecord {
  salt: string; // hex
  verifier: string; // hex
  iterations: number;
}

export async function createKeyRecord(passphrase: string, iterations = PBKDF2_ITERATIONS): Promise<{ record: KeyRecord; master: Uint8Array<ArrayBuffer> }> {
  if (passphrase.length < MIN_PASSPHRASE) throw new Error("passphrase_too_short");
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const master = await deriveMaster(passphrase, salt, iterations);
  return { record: { salt: hex(salt), verifier: await verifierOf(master), iterations }, master };
}

/** Constant-time comparison of two hex strings of equal length. */
function same(a: string, b: string) {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

export async function unlockWith(record: KeyRecord, passphrase: string): Promise<Uint8Array<ArrayBuffer> | null> {
  const salt = new Uint8Array(record.salt.match(/../g)!.map((b) => parseInt(b, 16)));
  const master = await deriveMaster(passphrase, salt, record.iterations);
  return same(await verifierOf(master), record.verifier) ? master : null;
}

export const toHex = hex;
