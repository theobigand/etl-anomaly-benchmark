"""When a diagnosis should name no component, compared once under a recorded plan (#492).

The candidates of ``docs/roadmap/AIOPS_RELIABILITY_PLAN.md`` are chosen on validation periods and
checked once on evaluation periods. A component is named from its own signals, never from downstream
consequences or missing telemetry alone. Simulated data only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import incident_detect as idt
import incident_rca as rca
import incident_world as iw
import numpy as np
from sklearn.linear_model import LogisticRegression

#: the rule in force before this study: any candidate with the margin is named
UNGATED = {"own": 0, "persist": "consecutive", "margin": 0.1, "score": 0.0, "probability": 0.0}
SPACE = {
    "own": (1, 2),
    "persist": ("consecutive", "anywhere"),
    "margin": (0.1, 0.2, 0.3),
    "score": (0.0, 0.25, 0.4),
    "probability": (0.0, 0.5, 0.7, 0.9),
}
MIN_COVERAGE = 0.5
#: the rule the study of 2026-12-24 adopted and its calibrated weights (intercept last); evidence
#: in verification/evidence/aiops_reliability_2026-12-24/abstention.json
ADOPTED = {"own": 1, "persist": "anywhere", "margin": 0.3, "score": 0.0, "probability": 0.7}
WEIGHTS = (
    0.5012732758014489,
    1.3209613800373599,
    0.06696544254275084,
    0.6037600974386863,
    2.3376412161039526,
    -3.6424223106918903,
)


def own_signals(seen: Mapping[str, Any], component: str) -> list[str]:
    """The signals of ``component`` itself that moved in the expected direction."""
    own = rca.SIGNATURES[component][0]
    moved = seen["moved"]
    return [s for s, d in own.items() if s in moved and (not d or d == moved[s])]


def described(seen: Mapping[str, Any], scores: Mapping[str, float]) -> list[float]:
    """What the calibrated probability reads about one answer; ``scores`` is not empty."""
    order = sorted(scores, key=lambda k: (-scores[k], k))
    second = scores[order[1]] if len(order) > 1 else 0.0
    return [
        scores[order[0]],
        scores[order[0]] - second,
        float(len(seen["moved"])),
        float(len(own_signals(seen, order[0]))),
        max((c["peak"] for c in seen["components"].values()), default=0.0) / 30.0,
    ]


def answer(
    seen: Mapping[str, Any], rule: Mapping[str, Any], weights: Sequence[float] = ()
) -> dict[str, Any]:
    """The candidates, whether one is named, and why not. ``weights`` ends with the intercept."""
    scores = rca.graph_scores(seen)
    result = rca.decide(scores, rule["margin"])
    result["probability"] = None
    if not result["order"]:
        return result | {"named": False, "reason": "insufficient evidence"}
    lead = result["order"][0]
    if weights:
        logit = float(np.dot(described(seen, scores), weights[:-1])) + weights[-1]
        result["probability"] = float(1.0 / (1.0 + np.exp(-logit)))
    reason = ""
    if len(own_signals(seen, lead)) < rule["own"]:
        reason = "unmeasured component" if lead in seen["blind"] else "only consequences observed"
    elif result["scores"][lead] < rule["score"]:
        reason = "insufficient or contradictory evidence"
    elif not result["named"]:
        reason = "ambiguous causes"
    elif rule["probability"] and result["probability"] < rule["probability"]:
        reason = "possibly a false alert"
    return result | {"named": not reason, "reason": reason}


def calibrator(incidents: Sequence[Mapping], false: Sequence[Mapping]) -> list[float]:
    """Logistic weights for "this answer is right"; any answer on a false alert is not."""
    rows, right = [], []
    for case in [*incidents, *false]:
        if case["seen"] is None or not (scores := rca.graph_scores(case["seen"])):
            continue
        rows.append(described(case["seen"], scores))
        lead = rca.decide(scores)["order"]
        right.append(bool(lead) and lead[0] in case.get("truth", {}).get("roots", ()))
    clf = LogisticRegression(max_iter=1000).fit(np.array(rows), right)
    return [*clf.coef_[0].tolist(), float(clf.intercept_[0])]


def judged(
    incidents: Sequence[Mapping],
    false: Sequence[Mapping],
    rule: Mapping[str, Any],
    weights: Sequence[float],
) -> list[tuple[str, str, bool, bool]]:
    """(period, kind of case, a name was given, the name is right) for every alert and incident."""
    used = weights if rule["probability"] else ()
    out = []
    for case in [*incidents, *false]:
        truth = case.get("truth")
        kind = "false" if truth is None else "known" if truth["identifiable"] else "hidden"
        if case["seen"] is None:
            out.append((case["period"], kind, False, False))
            continue
        a = answer(case["seen"], rule, used)
        right = a["named"] and truth is not None and a["order"][0] in truth["roots"]
        out.append((case["period"], kind, bool(a["named"]), bool(right)))
    return out


def measures(rows: Sequence[tuple[str, str, bool, bool]]) -> dict[str, Any]:
    def of(kind: str) -> list[tuple[str, str, bool, bool]]:
        return [r for r in rows if r[1] == kind]

    known, hidden, false = of("known"), of("hidden"), of("false")
    named = sum(r[2] for r in rows)
    n = max(1, len(known))
    return {
        "identifiable": len(known),
        "unidentifiable": len(hidden),
        "false_alerts": len(false),
        "coverage": sum(r[2] for r in known) / n,
        "correct_of_all": sum(r[3] for r in known) / n,
        "confident_wrong": sum(r[2] and not r[3] for r in known) / n,
        "names_on_false_alerts": sum(r[2] for r in false) / max(1, len(false)),
        "abstains_on_unidentifiable": sum(not r[2] for r in hidden) / max(1, len(hidden)),
        "right_among_names": sum(r[3] for r in rows) / max(1, named),
        "wrong_or_baseless_per_case": (named - sum(r[3] for r in rows)) / max(1, len(rows)),
    }


def gain(
    before: Sequence[tuple[str, str, bool, bool]],
    after: Sequence[tuple[str, str, bool, bool]],
    resamples: int = 2000,
) -> list[float]:
    """95 % interval of the change in the share of right names, resampling periods."""
    periods = sorted({r[0] for r in before})
    index = {p: i for i, p in enumerate(periods)}
    totals = np.zeros((len(periods), 4))
    for column, rows in ((0, before), (2, after)):
        for period, _, named, right in rows:
            totals[index[period], column : column + 2] += (named, right)
    picks = np.random.default_rng(0).integers(len(periods), size=(resamples, len(periods)))
    s = totals[picks].sum(1)
    diff = s[:, 3] / np.maximum(s[:, 2], 1) - s[:, 1] / np.maximum(s[:, 0], 1)
    return [float(q) for q in np.quantile(diff, [0.025, 0.975])]


def rules_of_the_plan() -> list[dict[str, Any]]:
    return [dict(zip(SPACE, v, strict=True)) for v in itertools.product(*SPACE.values())]


def select(table: Sequence[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, Any]:
    """Among rules naming half of the identifiable incidents: fewest bad names, then most right."""
    enough = [(r, m) for r, m in table if m["coverage"] >= MIN_COVERAGE]
    if not enough:
        return dict(UNGATED)
    best = min(
        enough, key=lambda x: (x[1]["wrong_or_baseless_per_case"], -x[1]["correct_of_all"])
    )  # fmt: skip
    return dict(best[0])


def study(seed: int = 7002, scale: float = 1.0) -> dict[str, Any]:
    base = seed * 1000

    def pool(offset: int, name: str, size: int) -> list[iw.Period]:
        return iw.generate(name, base + offset, max(10, round(size * scale)))

    train, validation = pool(1, "development", 200), pool(2, "development", 200)
    pools = {"evaluation": pool(11, "development", 300), "transfer": pool(12, "transfer", 200)}
    detector = idt.fit("rules", train, validation)
    ref = idt.reference(train)
    seen: dict[tuple[str, str], tuple] = {}
    for persist in SPACE["persist"]:
        for name, periods in (("train", train), ("validation", validation), *pools.items()):
            seen[name, persist] = rca.cases(periods, detector, ref, persist)
    weights = {p: calibrator(*seen["train", p]) for p in SPACE["persist"]}

    def rows(name: str, rule: Mapping[str, Any]) -> list[tuple[str, str, bool, bool]]:
        return judged(*seen[name, rule["persist"]], rule, weights[rule["persist"]])

    table = [(r, measures(rows("validation", r))) for r in rules_of_the_plan()]
    chosen = select(table)
    results = {}
    for name in pools:
        before, after = rows(name, UNGATED), rows(name, chosen)
        results[name] = {
            "before": measures(before),
            "after": measures(after),
            "change_in_right_among_names": gain(before, after),
            "tasks": rca.diagnosis(train, pools[name], detector, ref),
        }
        reasons: dict[str, int] = {}
        for case in [c for group in seen[name, chosen["persist"]] for c in group]:
            if case["seen"]:
                why = answer(case["seen"], chosen, weights[chosen["persist"]])["reason"]
                reasons[why or "named"] = reasons.get(why or "named", 0) + 1
        results[name]["reasons"] = reasons
    check = results["evaluation"]
    return {
        "evidence_class": "simulated operational scenario",
        "plan": "docs/roadmap/AIOPS_RELIABILITY_PLAN.md",
        "seed": seed,
        "scale": scale,
        "rules_compared": len(table),
        "selected": chosen,
        "weights": weights[chosen["persist"]] if chosen["probability"] else [],
        "validation": {"before": measures(rows("validation", UNGATED)),
                       "after": measures(rows("validation", chosen))},
        "adopted": check["change_in_right_among_names"][0] > 0
        and check["after"]["coverage"] >= MIN_COVERAGE,
        "results": results,
    }  # fmt: skip


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0, help="share of the planned periods")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    report = study(scale=args.scale)
    (args.out / "abstention.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: report[k] for k in ("selected", "adopted", "validation")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
