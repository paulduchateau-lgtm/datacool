"""TermRecognizer by exact lookup finds exactly what one regular expression
per term found (same spans, same order), on texts with accents, case,
mixed whitespace and punctuation."""

import random
import re

from datacool.recognizers.dictionary import TermRecognizer
from datacool.recognizers.fold import fold
from datacool.recognizers.interfaces import Span

WORDS = ["Claire", "claire", "Moreau", "MOREAU", "Hugo", "Léa", "Lea", "Aquitaine", "Industrie", "SAS", "S.A.",
         "c.moreau@nova.fr", "Horizon", "élan", "Élan", "06 12", "IBAN", "_x", "a", "de", "l'étude", "Ça", "Nova-3"]
SEPARATORS = [" ", "  ", "\t", "\n", "  ", ", ", ". ", "-", "", "(", ")", "'"]


def _reference(terms, text, capitalised):  # type: ignore[no-untyped-def]
    """The previous implementation: every term as an anchored expression."""
    cleaned = {(cat, " ".join(t.split())) for cat, t in terms if len(t.strip()) >= 2}
    compiled = []
    for cat, term in sorted(cleaned, key=lambda ct: (-len(ct[1]), ct[0], ct[1])):
        f = fold(term)
        compiled.append((cat, " " not in term, re.compile(r"\s+".join(re.escape(w) for w in f.split()) + r"(?!\w)")))
    folded = fold(text)
    out = []
    for start in re.finditer(r"(?<!\w)\S", folded):
        i = start.start()
        for cat, single, pattern in compiled:
            m = pattern.match(folded, i)
            if m and not (single and capitalised and not text[i].isupper()):
                out.append(Span(i, m.end(), cat, 0.9, "t"))
    return out


def test_lookup_matches_one_expression_per_term():
    rng = random.Random(11)
    for _ in range(300):
        terms = [(rng.choice(["PER", "ORG", "MAIL"]),
                  rng.choice(SEPARATORS[:4]).join(rng.choice(WORDS) for _ in range(rng.randint(1, 3))))
                 for _ in range(rng.randint(1, 12))]
        text = "".join(rng.choice(WORDS) + rng.choice(SEPARATORS) for _ in range(rng.randint(1, 30)))
        capitalised = rng.random() < 0.5
        got = TermRecognizer(terms, name="t", confidence=0.9, capitalised_single_words=capitalised).analyze(text, "fr")
        assert [(s.start, s.end, s.category) for s in got] == \
               [(s.start, s.end, s.category) for s in _reference(terms, text, capitalised)], (terms, text)


def test_many_terms_stay_fast():
    import time

    terms = [("PER", f"Personne{n} Nom{n}") for n in range(100_000)] + [("MAIL", f"p{n}@nova.fr") for n in range(100_000)]
    rec = TermRecognizer(terms, name="t", confidence=0.9)
    text = " ".join(f"Contact Personne{n} Nom{n} p{n}@nova.fr" for n in range(0, 100_000, 50))
    t = time.monotonic()
    found = rec.analyze(text, "fr")
    assert len(found) == 4000
    assert time.monotonic() - t < 5
