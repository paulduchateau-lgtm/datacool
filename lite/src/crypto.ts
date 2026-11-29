/**
 * Cryptography through Web Crypto only (browser and Node ≥ 20): no hand-written primitives.
 *
 * - Sealed values use Studio's format: 0x01 ‖ nonce(12) ‖ AES-256-GCM(ciphertext ‖ tag), with an
 *   AAD binding the value to its project and row, so a sealed value cannot be moved elsewhere.
 * - Blind index: HMAC-SHA256(lookup key, "CAT:resolution key"), as in Studio.
 * - Project keys are derived from a 256-bit master key with HKDF-SHA256. Keys are imported as
 *   non-extractable CryptoKeys: they can be used but never read back.
 */
const enc = new TextEncoder();
const dec = new TextDecoder();
const subtle = () => {
  const s = globalThis.crypto?.subtle;
  if (!s) throw new Error("Web Crypto indisponible (contexte non sécurisé ?)");
  return s;
};

export interface ProjectKeys {
  projectId: string;
  lookup: CryptoKey;
  data: CryptoKey;
}

export function hexToBytes(hex: string): Uint8Array<ArrayBuffer> {
  if (!/^([0-9a-f]{2})+$/i.test(hex)) throw new Error("clé hexadécimale invalide");
  return new Uint8Array(hex.match(/../g)!.map((b) => parseInt(b, 16)));
}

const toHex = (buf: ArrayBuffer) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");

/** Derives the lookup and data keys of a project from a 32-byte master key. */
export async function deriveProjectKeys(master: Uint8Array<ArrayBuffer>, projectId: string): Promise<ProjectKeys> {
  if (master.byteLength !== 32) throw new Error("la clé maîtresse doit faire 256 bits");
  const base = await subtle().importKey("raw", master, "HKDF", false, ["deriveKey"]);
  const derive = (purpose: string, algo: HmacImportParams | AesKeyGenParams, usages: KeyUsage[]) =>
    subtle().deriveKey({ name: "HKDF", hash: "SHA-256", salt: enc.encode("datacool-lite/v1"), info: enc.encode(`${purpose}:${projectId}`) }, base, algo, false, usages);
  return {
    projectId,
    lookup: await derive("lookup", { name: "HMAC", hash: "SHA-256", length: 256 }, ["sign"]),
    data: await derive("data", { name: "AES-GCM", length: 256 }, ["encrypt", "decrypt"]),
  };
}

export async function hmacHex(key: CryptoKey, message: string): Promise<string> {
  return toHex(await subtle().sign("HMAC", key, enc.encode(message)));
}

export async function seal(key: CryptoKey, plaintext: string, aad: string): Promise<Uint8Array> {
  const nonce = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await subtle().encrypt({ name: "AES-GCM", iv: nonce, additionalData: enc.encode(aad) }, key, enc.encode(plaintext)));
  const out = new Uint8Array(1 + 12 + ct.byteLength);
  out[0] = 1;
  out.set(nonce, 1);
  out.set(ct, 13);
  return out;
}

export async function open(key: CryptoKey, sealed: Uint8Array, aad: string): Promise<string> {
  if (sealed[0] !== 1 || sealed.byteLength < 13 + 16) throw new Error("valeur scellée invalide");
  const pt = await subtle().decrypt({ name: "AES-GCM", iv: sealed.slice(1, 13), additionalData: enc.encode(aad) }, key, sealed.slice(13));
  return dec.decode(pt);
}
