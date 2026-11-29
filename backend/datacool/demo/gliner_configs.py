"""Compare GLiNER configurations on the reserved sets B, C and D, model alone.

Measurement only: the reserved sets must never be used to tune the detectors.
Rules, heuristics and propagation are left out on purpose, to isolate what the
model brings on unknown names. Prints measured numbers only (JSON on stdout).

    uv run --extra ner python -m datacool.demo.gliner_configs <models_dir>
"""

import json
import sys
from pathlib import Path

# name, model, labels, minimum score per label. "pasteguard" = PasteGuard's
# documented defaults (labels person/location/address, floors 0.99/0.80/0.80).
CONFIGS = [
    ("datacool_v2.1", "gliner_multi-v2.1", ["person", "organization", "project"],
     {"person": .5, "organization": .5, "project": .5}),
    ("datacool_pii", "gliner_multi_pii-v1", ["person", "organization", "project"],
     {"person": .5, "organization": .5, "project": .5}),
    ("pasteguard_pii", "gliner_multi_pii-v1", ["person", "location", "address"],
     {"person": .99, "location": .8, "address": .8}),
    ("pasteguard_v2.1", "gliner_multi-v2.1", ["person", "location", "address"],
     {"person": .99, "location": .8, "address": .8}),
    ("pii_person_0.5", "gliner_multi_pii-v1", ["person", "location", "address"],
     {"person": .5, "location": .8, "address": .8}),
]


def run(models_dir: Path) -> dict:
    from datacool.demo.benchmark import _match
    from datacool.demo.holdout import HOLDOUT
    from datacool.demo.holdout_c import HOLDOUT_C
    from datacool.demo.holdout_en import HOLDOUT_EN
    from datacool.ner.worker import _load, isolate

    isolate()  # hub offline, outgoing connections refused
    sets = {"B_fr": HOLDOUT, "C_fr": HOLDOUT_C, "D_en": HOLDOUT_EN}
    models: dict = {}
    out = {}
    for name, model_name, labels, floors in CONFIGS:
        if model_name not in models:
            models[model_name] = _load(str(models_dir / model_name), None)
        model = models[model_name]
        r = {"per_found": 0, "per_total": 0, "extra": 0, "missed_per": [], "person_scores": []}
        for set_name, items in sets.items():
            for text, expected in items:
                preds = [p for p in model.predict_entities(text, labels, threshold=min(floors.values()))
                         if p["score"] >= floors[p["label"]]]
                for cat, value in expected:
                    if cat != "PER":
                        continue
                    r["per_total"] += 1
                    if any(_match(value, p["text"]) for p in preds):
                        r["per_found"] += 1
                    else:
                        r["missed_per"].append(f"{set_name}: {value}")
                r["extra"] += sum(not any(_match(v, p["text"]) for _, v in expected) for p in preds)
                r["person_scores"] += [round(p["score"], 3) for p in model.predict_entities(text, ["person"], threshold=.3)]
        out[name] = r
    return out


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), ensure_ascii=False, indent=1))
