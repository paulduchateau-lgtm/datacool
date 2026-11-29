"""The suggestion indexes give exactly what comparing every pair gave
(same candidates, same order), without the quadratic cost on large tables."""

import random

from datacool.entity_resolution.keys import AbbreviationIndex, PeopleIndex, is_abbreviation, person_form

WORDS = ["a", "aq", "aquitaine", "ind", "industrie", "h", "horizon", "ho", "nova", "n", "logidis", "log", ""]
FIRST = ["claire", "hugo", "c", "h", "lea"]
LAST = ["moreau", "martin", "durand", "moreau dupont"]


def _brute_people(form, full_people):  # type: ignore[no-untyped-def]
    out = []
    for entity_id, full in full_people.items():
        if form.kind == "surname" and full.last == form.last:
            out.append(entity_id)
        elif form.kind == "initial" and full.last == form.last and full.first and full.first[0] == form.first:
            out.append(entity_id)
        elif form.kind == "first_name" and full.first == form.first:
            out.append(entity_id)
    return out


def test_people_index_matches_every_pair():
    rng = random.Random(3)
    keys = [" ".join(rng.choice(FIRST + LAST) for _ in range(rng.randint(1, 3))) for _ in range(400)]
    forms = {f"e{n}": person_form(k) for n, k in enumerate(keys)}
    full = {eid: f for eid, f in forms.items() if f.kind == "full"}
    index = PeopleIndex(full)
    partial = [f for f in forms.values() if f.kind != "full"]
    assert partial
    for form in partial:
        assert index.candidates(form) == _brute_people(form, full)


def test_abbreviation_index_matches_every_pair():
    rng = random.Random(5)
    keyed = [(f"o{n}", " ".join(rng.choice(WORDS) for _ in range(rng.randint(0, 3))).strip()) for n in range(400)]
    index = AbbreviationIndex(keyed)
    found = 0
    for eid, k in keyed:
        brute = [oid for oid, ok in keyed if oid != eid and is_abbreviation(k, ok)]
        assert index.candidates(eid, k) == brute
        found += len(brute)
    assert found  # the data does contain abbreviations
