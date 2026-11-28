"""Fictitious values (spec 5.5 B), deterministic per entity.

Same entity → same fake value in every file (joins and consistency kept);
values come from a seed derived from the project lookup key and the entity
id, never from the original value. E-mail domains use the reserved
``.example`` TLD. Identifiers keep their shape (letters, separators, length)
with new digits: the result usually fails checksum validation, on purpose.
Phone numbers keep their shape too and may coincide with a real number:
no reserved fictional range is used (not verified for every country).
"""

import hmac
import random
import re
import unicodedata

from faker import Faker

FAKEABLE = {"PER", "ORG", "MAIL", "TEL", "REF", "LOC", "PRJ"}
CODENAMES = ("Albatros", "Ardoise", "Azur", "Basalte", "Boréal", "Cèdre", "Comète", "Corail", "Cyprès", "Dune",
             "Écume", "Érable", "Falaise", "Fjord", "Galet", "Givre", "Granit", "Héron", "Iris", "Jade", "Lagune",
             "Lichen", "Lynx", "Marbre", "Mistral", "Nacre", "Néréide", "Onyx", "Opale", "Orion", "Pélican",
             "Quartz", "Récif", "Saule", "Sirocco", "Tilleul", "Toundra", "Vega", "Zéphyr", "Zircon")


def seed(lookup_key: bytes, entity_id: str, attempt: int) -> int:
    return int.from_bytes(hmac.digest(lookup_key, f"datacool:fake:{entity_id}:{attempt}".encode(), "sha256")[:8], "big")


def fake_value(category: str, original: str, seed_value: int, language: str = "fr") -> str:
    faker = Faker("fr_FR" if language == "fr" else "en_US")
    faker.seed_instance(seed_value)
    rng = random.Random(seed_value)
    if category == "PER":
        return f"{faker.first_name()} {faker.last_name()}"
    if category == "ORG":
        return faker.company()
    if category == "MAIL":
        local = f"{_slug(faker.first_name())}.{_slug(faker.last_name())}"
        return f"{local}@{_slug(faker.word())}.example"
    if category == "PRJ":
        return rng.choice(CODENAMES)
    if category == "LOC":
        return faker.city() if len(original.split()) <= 2 else f"{faker.street_address()}, {faker.postcode()} {faker.city()}"
    # TEL keeps its country code or trunk prefix and the next digit ("+33 5…", "06…").
    keep = (3 if original.lstrip().startswith("+") else 2) if category == "TEL" else 0
    return _same_shape(original, rng, keep)  # REF, TEL


def _same_shape(original: str, rng: random.Random, keep_digits: int = 0) -> str:
    """Digits replaced, letters and separators kept: "CLI-1001" → "CLI-4827"."""
    seen = 0

    def repl(match: re.Match[str]) -> str:
        nonlocal seen
        seen += 1
        return match.group() if seen <= keep_digits else str(rng.randrange(10))

    return re.sub(r"\d", repl, original)


def split_person(fake: str, role: str | None) -> str:
    first, _, last = fake.partition(" ")
    return {"first_name": first, "last_name": last or first}.get(role or "", fake)


def _slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-") or "x"
