/** Checksum validators (port of Studio `recognizers/validators.py`). */

const digits = (v: string) => v.replace(/\D/g, "");

export function luhn(number: string): boolean {
  if (!/^\d+$/.test(number)) return false;
  let total = 0;
  for (let i = 0; i < number.length; i++) {
    let d = Number(number[number.length - 1 - i]);
    if (i % 2) d = d > 4 ? d * 2 - 9 : d * 2;
    total += d;
  }
  return total % 10 === 0;
}

export function iban(value: string): boolean {
  const v = value.replace(/\s/g, "").toUpperCase();
  if (!/^[A-Z]{2}\d{2}[A-Z0-9]{10,30}$/.test(v)) return false;
  const rearranged = v.slice(4) + v.slice(0, 4);
  let rest = 0;
  for (const c of rearranged) {
    const n = parseInt(c, 36).toString();
    for (const d of n) rest = (rest * 10 + Number(d)) % 97;
  }
  return rest === 1;
}

export const siren = (v: string) => digits(v).length === 9 && luhn(digits(v));
export const siret = (v: string) => digits(v).length === 14 && luhn(digits(v));

/** French social security number; Corsica 2A/2B mapped to 19/18. */
export function nir(value: string): boolean {
  const v = value.replace(/\s/g, "").toUpperCase();
  if (!/^[12]\d{4}(\d{2}|2A|2B)\d{6}\d{2}$/.test(v)) return false;
  const body = v.slice(0, 13).replace("2A", "19").replace("2B", "18");
  return 97 - (Number(body) % 97) === Number(v.slice(13));
}

export function vat_fr(value: string): boolean {
  const m = /^FR(\d{2})(\d{9})$/.exec(value.replace(/\s/g, "").toUpperCase());
  if (!m) return false;
  return Number(m[1]) === (12 + 3 * (Number(m[2]) % 97)) % 97;
}

/** Same as Python's ipaddress.ip_address for dotted quads: no leading zeros, each part <= 255. */
export function ipv4(value: string): boolean {
  const parts = value.split(".");
  return parts.length === 4 && parts.every((p) => /^(0|[1-9]\d{0,2})$/.test(p) && Number(p) <= 255);
}

export const VALIDATORS: Record<string, (v: string) => boolean> = { luhn, iban, siren, siret, nir, vat_fr, ipv4 };
