"""Checksum validators for French and international identifiers."""

import ipaddress
import re


def digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def luhn(number: str) -> bool:
    if not number.isdigit():
        return False
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def iban(value: str) -> bool:
    v = re.sub(r"\s", "", value).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", v):
        return False
    rearranged = v[4:] + v[:4]
    return int("".join(str(int(c, 36)) for c in rearranged)) % 97 == 1


def siren(value: str) -> bool:
    d = digits(value)
    return len(d) == 9 and luhn(d)


def siret(value: str) -> bool:
    d = digits(value)
    return len(d) == 14 and luhn(d)


def nir(value: str) -> bool:
    """French social security number: 13 characters + 2-digit key (Corsica
    departments 2A/2B are mapped to their numeric equivalents)."""
    v = re.sub(r"\s", "", value).upper()
    if not re.fullmatch(r"[12]\d{4}(\d{2}|2A|2B)\d{6}\d{2}", v):
        return False
    body, key = v[:13], int(v[13:])
    body = body.replace("2A", "19").replace("2B", "18")
    return 97 - int(body) % 97 == key


def vat_fr(value: str) -> bool:
    v = re.sub(r"\s", "", value).upper()
    m = re.fullmatch(r"FR(\d{2})(\d{9})", v)
    if not m:
        return False
    return int(m.group(1)) == (12 + 3 * (int(m.group(2)) % 97)) % 97


def ipv4(value: str) -> bool:
    try:
        return isinstance(ipaddress.ip_address(value), ipaddress.IPv4Address)
    except ValueError:
        return False
