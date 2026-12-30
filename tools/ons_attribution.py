"""Whether a broken relation is specific to the faulty state. Post hoc and descriptive.

python -m tools.ons_attribution --files DIR --mapping FILE --out FILE
"""

from __future__ import annotations

import argparse
import json
import warnings
from collections import Counter
from pathlib import Path

import numpy as np

from tools import ons_constraint_study as cons
from tools import ons_detector_study as det
from tools import ons_incident_study as ons
from tools import ons_mapping_study as study


def classify(faulty: np.ndarray, corrected: np.ndarray) -> dict[str, int]:
    broken = faulty == "broken"
    masks = {
        "no relation": faulty == "unavailable",
        "every relation true": faulty == "preserved",
        "broken, clears when corrected": broken & (corrected == "preserved"),
        "broken, also when corrected": broken & (corrected == "broken"),
        "broken, corrected value not testable": broken & (corrected == "unavailable"),
    }
    return {name: int(mask.sum()) for name, mask in masks.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    published = json.loads(args.mapping.read_text())["relations"]
    notices = ons.notices(args.files / "pages")
    warnings.filterwarnings("ignore")
    totals = {name: Counter() for name in study.MAPPINGS}
    for case in ons.CASES:
        tables = det.load(args.files, case)
        text = notices[case["dataset"], case["version"]][1]
        if det.describe(case, text, tables) is None:
            continue
        version = case["version"]
        faulty, right, before = tables[version], tables[version + 1], tables[version - 1]
        wrong = ons.labels(case, text, faulty, right)[-1]
        positive = det.features(faulty, before).index.intersection(det.keys(wrong))
        if not len(positive):
            continue
        paired = positive.isin(det.features(right, before).index)
        titles = cons.metadata((args.files / "raw" / f"{case['key']}.csv").read_bytes())
        found = study.mappings(case["dataset"], titles, published, before)
        for name, relations in found.items():
            now = study.status(cons.residuals(faulty, relations), positive, faulty)
            fixed = np.full(len(positive), "unavailable", dtype=now.dtype)
            fixed[paired] = study.status(cons.residuals(right, relations), positive[paired], right)
            totals[name].update(classify(now, fixed))
    out = {name: dict(counts) for name, counts in totals.items()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
