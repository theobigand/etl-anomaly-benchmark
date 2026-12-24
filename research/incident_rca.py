"""Diagnosis and prediction over simulated periods, one task at a time (#361).

Diagnosis reads the runs around the serving detector's alert, ``WAIT`` runs after it at most. Fault
type, initiating component, affected components, propagation edges and several causes are scored
separately. The dependency graph and the signatures are given in advance: nothing here discovers a
cause. Prediction uses only runs before the service onset.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import incident_detect as idt
import incident_world as iw
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

WAIT = 12
FAR = 5.0  # |z| beyond which a signal counts as anomalous
MARGIN = 0.1
#: what a cause on each component is expected to move: (own signals, consequences)
SIGNATURES = {
    "host": (
        {"host.cpu_pct": 1, "host.mem_pct": 1},
        {"processor.latency_ms": 1, "warehouse.latency_ms": 1, "broker.backlog": 1,
         "processor.rate": -1, "marts.freshness_s": 1},
    ),
    "source": (
        {"source.rate": 0, "source.errors": 1, "source.latency_ms": 1,
         "marts.bad_fraction": 1, "marts.duplicate_fraction": 1},
        {"processor.rate": 0, "marts.freshness_s": 1},
    ),
    "broker": ({"broker.errors": 1}, {"processor.rate": -1, "marts.freshness_s": 1,
                                      "broker.backlog": 1}),
    "processor": (
        {"processor.restarts": 1, "processor.errors": 1, "processor.latency_ms": 1},
        {"processor.rate": -1, "broker.backlog": 1, "marts.freshness_s": 1},
    ),
    "warehouse": (
        {"warehouse.lock_wait_ms": 1, "warehouse.errors": 1, "warehouse.latency_ms": 1},
        {"processor.latency_ms": 1, "processor.rate": -1, "broker.backlog": 1,
         "marts.freshness_s": 1},
    ),
}  # fmt: skip
#: handwritten fault-type rules, first match ranks first: (type, signal, limit)
TYPE_RULES = (
    ("contention:host", "host.cpu_pct", 80.0),
    ("lock:warehouse", "warehouse.lock_wait_ms", 100.0),
    ("crash:processor", "processor.restarts", 0.5),
    ("bad:source", "marts.bad_fraction", 0.05),
    ("duplicates:source", "marts.duplicate_fraction", 0.04),
    ("outage:broker", "broker.errors", 2.5),
    ("outage:source", "source.errors", 2.5),
    ("slow:source", "source.latency_ms", 60.0),
    ("slow:warehouse", "warehouse.latency_ms", 100.0),
    ("slow:processor", "processor.latency_ms", 120.0),
    ("slow:broker", "broker.backlog", 500.0),
)
ROOTS = tuple(SIGNATURES)


def evidence(
    observed: np.ndarray, ref: Mapping[str, Any], alert: int, persist: str = "consecutive"
) -> dict[str, Any]:
    """What is known ``WAIT`` runs after the alert.

    A signal moved when it is far from healthy on two of three consecutive runs, or with
    ``persist="anywhere"`` on any two runs of the window.
    """
    a, b = max(0, alert - 3), min(len(observed), alert + WAIT + 1)
    z = idt.zscores(observed, ref)[a:b]
    raw = observed[a:b]
    filled = np.nan_to_num(z)
    peak = filled[np.abs(filled).argmax(0), np.arange(filled.shape[1])]
    hot = np.abs(filled) > FAR
    if persist == "anywhere":
        hot = hot & (hot.sum(0) >= 2)
    else:
        hot = hot & (np.vstack([np.zeros((1, hot.shape[1])), hot[:-1]]) + hot
                     + np.vstack([hot[1:], np.zeros((1, hot.shape[1]))]) >= 2)  # fmt: skip
    first = np.where(hot.any(0), hot.argmax(0), len(z))
    moved = {name: int(np.sign(peak[i])) for i, name in enumerate(iw.NAMES) if hot[:, i].any()}
    components: dict[str, dict[str, float]] = {}
    for i, (component, name, *_) in enumerate(iw.SIGNALS):
        if f"{component}.{name}" in moved:
            c = components.setdefault(component, {"first": len(z), "peak": 0.0})
            c["first"] = min(c["first"], int(first[i]))
            c["peak"] = max(c["peak"], float(abs(peak[i])))
    highest = {
        n: float(np.nanmax(raw[:, i])) if not np.isnan(raw[:, i]).all() else 0.0
        for i, n in enumerate(iw.NAMES)
    }
    lost = {c: [i for i, s in enumerate(iw.SIGNALS) if s[0] == c] for c in iw.COMPONENTS}
    blind = [c for c, own in lost.items() if np.isnan(raw[:, own]).all()]
    vector = np.concatenate([filled.max(0), filled.min(0), first])
    return {
        "moved": moved,
        "components": components,
        "highest": highest,
        "blind": blind,
        "vector": vector,
    }


def decide(scores: Mapping[str, float], margin: float = MARGIN) -> dict[str, Any]:
    """Candidates in order; abstain when nothing scores or the two best are too close."""
    order = sorted((k for k, v in scores.items() if v > 0), key=lambda k: (-scores[k], k))
    clear = bool(order) and (
        len(order) == 1 or round(scores[order[0]] - scores[order[1]], 9) >= margin
    )
    return {"order": order, "named": clear, "scores": {k: float(scores[k]) for k in order}}


def graph_scores(seen: Mapping[str, Any]) -> dict[str, float]:
    """How much of what moved each component explains, and how much it leaves unexplained."""
    out = {}
    moved = seen["moved"]
    for root, (own, consequences) in SIGNATURES.items():
        hit = [s for s, d in own.items() if s in moved and (not d or d == moved[s])]
        follow = [s for s, d in consequences.items() if s in moved and (not d or d == moved[s])]
        if not hit and root not in seen["blind"]:
            continue
        unexplained = len(moved) - len(hit) - len(follow)
        out[root] = (2 * len(hit) + len(follow) - unexplained) / (2 + len(moved))
    return out


def component_methods(seen: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    found = {c: v for c, v in seen["components"].items() if c in ROOTS or c == "marts"}
    return {
        "first_observed": decide({c: 100 - v["first"] + v["peak"] / 1000 for c, v in found.items()},
                                 0.5),
        "most_anomalous": decide({c: v["peak"] / 30 for c, v in found.items()}),
        "most_upstream": decide({c: 1.0 - 0.15 * iw.COMPONENTS.index(c) for c in found}),
        "graph_explanation": decide(graph_scores(seen)),
    }  # fmt: skip


def type_rules(seen: Mapping[str, Any]) -> dict[str, Any]:
    matched = [t for t, signal, limit in TYPE_RULES if seen["highest"][signal] > limit]
    return decide({t: 1.0 - 0.2 * i for i, t in enumerate(matched)})


class Learned:
    """Nearest centroid and boosted trees, trained on training incidents with one cause."""

    def __init__(self, samples: Sequence[tuple[np.ndarray, str]]) -> None:
        x = np.array([v for v, _ in samples])
        y = np.array([k for _, k in samples])
        self.mean = x.mean(0)
        self.std = np.where(x.std(0) > 1e-9, x.std(0), 1.0)
        z = (x - self.mean) / self.std
        self.classes = sorted(set(y))
        self.centres = np.array([z[y == k].mean(0) for k in self.classes])
        own = [np.linalg.norm(z[i] - self.centres[self.classes.index(k)]) for i, k in enumerate(y)]
        self.radius = float(np.quantile(own, 0.95))
        self.trees = HistGradientBoostingClassifier(max_iter=80, max_depth=3, random_state=0)
        self.trees.fit(x, y)

    def centroid(self, vector: np.ndarray) -> dict[str, Any]:
        d = np.linalg.norm((vector - self.mean) / self.std - self.centres, axis=1)
        w = np.exp(-d)
        result = decide(dict(zip(self.classes, (w / w.sum()).tolist(), strict=True)))
        result["named"] &= bool(d.min() <= self.radius)  # far from everything seen: abstain
        return result

    def forest(self, vector: np.ndarray) -> dict[str, Any]:
        p = self.trees.predict_proba(vector[None])[0]
        result = decide(dict(zip(self.trees.classes_.tolist(), p.tolist(), strict=True)))
        result["named"] &= bool(p.max() >= 0.6)
        return result


def cases(
    periods: Sequence[iw.Period],
    model: Mapping[str, Any],
    ref: Mapping[str, Any],
    persist: str = "consecutive",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """One case per incident (seen or missed) and one per false alert."""
    found, false = [], []
    for p in periods:
        raised = idt.alerts(idt.score(model, p.observed) > model["threshold"])
        for incident in p.incidents:
            hit = next(
                (a for a, b in raised if a <= incident["end"] and b >= incident["start"]), None
            )
            case = {"period": p.pid, "family": p.family, "truth": incident, "seen": None}
            if hit is not None:
                alert = max(hit, incident["start"])
                case["alert"] = alert
                case["seen"] = evidence(p.observed, ref, alert, persist)
                until = alert + WAIT
                case["active"] = sorted(
                    {r for i in p.incidents if i["start"] <= until and i["end"] >= alert
                     for r in i["roots"]}
                )  # fmt: skip
            found.append(case)
        y = idt.labels(p)
        false += [
            {"period": p.pid, "seen": evidence(p.observed, ref, a, persist)}
            for a, b in raised
            if not y[a : b + 1].any()
        ]
    return found, false


def _ranking(results: Sequence[tuple[dict[str, Any], set[str]]]) -> dict[str, Any]:
    """Accuracy of ranked answers; ``results`` pairs an answer with the accepted truths."""
    n = max(1, len(results))
    named = [(d, t) for d, t in results if d["named"]]
    ranks = [
        next((i + 1 for i, c in enumerate(d["order"]) if c in t), None) for d, t in results
    ]  # fmt: skip
    return {
        "incidents": len(results),
        "coverage": len(named) / n,
        "top1_when_named": sum(d["order"][0] in t for d, t in named) / max(1, len(named)),
        "correct_of_all": sum(d["order"][0] in t for d, t in named) / n,
        "top3": sum(r is not None and r <= 3 for r in ranks) / n,
        "mean_reciprocal_rank": sum(1 / r for r in ranks if r) / n,
        "confident_wrong": sum(d["order"][0] not in t for d, t in named) / n,
    }


def _chain(seen: Mapping[str, Any]) -> set[tuple[str, str]]:
    order = sorted(seen["components"], key=lambda c: (seen["components"][c]["first"],
                                                      iw.COMPONENTS.index(c)))  # fmt: skip
    return set(zip(order, order[1:], strict=False))


def _spread(seen: Mapping[str, Any], root: str) -> tuple[set[str], set[tuple[str, str]]]:
    """Components reachable from ``root`` through anomalous neighbours, and the edges used."""
    reached, edges = [root], set()
    order = sorted(seen["components"], key=lambda c: (seen["components"][c]["first"],
                                                      iw.COMPONENTS.index(c)))  # fmt: skip
    for component in order:
        if component in reached:
            continue
        for a, b in iw.EDGES:
            other = a if b == component else b if a == component else None
            if other in reached:
                edges.add((other, component))
                reached.append(component)
                break
    return set(reached), edges


def _sets(pairs: Sequence[tuple[set, set]]) -> dict[str, float]:
    hit = sum(len(p & t) for p, t in pairs)
    return {
        "precision": hit / max(1, sum(len(p) for p, _ in pairs)),
        "recall": hit / max(1, sum(len(t) for _, t in pairs)),
        "exact": sum(p == t for p, t in pairs) / max(1, len(pairs)),
    }


def diagnosis(
    train: Sequence[iw.Period],
    periods: Sequence[iw.Period],
    model: Mapping[str, Any],
    ref: Mapping[str, Any],
) -> dict[str, Any]:
    training, _ = cases(train, model, ref)
    single = [c for c in training if c["seen"] and len(c["truth"]["modes"]) == 1
              and c["truth"]["identifiable"]]  # fmt: skip
    component = Learned([(c["seen"]["vector"], c["truth"]["roots"][0]) for c in single])
    kind = Learned([(c["seen"]["vector"], c["truth"]["modes"][0]) for c in single])
    tested, false = cases(periods, model, ref)
    empty = {"order": [], "named": False, "scores": {}}

    def answers(seen: Mapping[str, Any] | None) -> tuple[dict, dict]:
        if seen is None:
            return dict.fromkeys(
                ("first_observed", "most_anomalous", "most_upstream", "graph_explanation",
                 "trees"), empty
            ), dict.fromkeys(("rules", "centroid", "trees"), empty)  # fmt: skip
        return component_methods(seen) | {"trees": component.forest(seen["vector"])}, {
            "rules": type_rules(seen),
            "centroid": kind.centroid(seen["vector"]),
            "trees": kind.forest(seen["vector"]),
        }

    known = [(c, answers(c["seen"])) for c in tested if c["truth"]["identifiable"]]
    hidden = [(c, answers(c["seen"])) for c in tested if not c["truth"]["identifiable"]]
    noise = [answers(c["seen"]) for c in false]
    out: dict[str, Any] = {
        "incidents": len(tested),
        "undetected": sum(c["seen"] is None for c in tested),
        "unidentifiable": len(hidden),
        "false_alerts": len(false),
        "component": {},
        "type": {},
    }
    for slot, key, truth in ((0, "component", "roots"), (1, "type", "modes")):
        for name in known[0][1][slot]:
            entry = _ranking([(a[slot][name], set(c["truth"][truth])) for c, a in known])
            entry["abstains_on_unidentifiable"] = sum(
                not a[slot][name]["named"] for _, a in hidden
            ) / max(1, len(hidden))
            entry["names_a_cause_on_false_alerts"] = sum(
                a[slot][name]["named"] for a in noise
            ) / max(1, len(noise))
            if slot == 0:
                entry["named_without_anomaly"] = sum(
                    a[0][name]["named"] and a[0][name]["order"][0] not in c["seen"]["components"]
                    for c, a in known + hidden
                    if c["seen"]
                )
            by_family: dict[str, list] = {}
            for c, a in known:
                by_family.setdefault(c["family"], []).append(
                    (a[slot][name], set(c["truth"][truth]))
                )
            entry["correct_of_all_by_family"] = {
                f: _ranking(v)["correct_of_all"] for f, v in sorted(by_family.items())
            }
            out[key][name] = entry

    detected = [(c, a) for c, a in known if c["seen"]]
    until = {
        id(c): {k for k, t in c["truth"]["first_affected"].items() if t <= c["alert"] + WAIT}
        | set(c["truth"]["roots"])
        for c, _ in detected
    }
    guess = {id(c): (a[0]["graph_explanation"]["order"] or [None])[0] for c, a in detected}
    out["affected"] = {
        "every_anomalous": _sets([(set(c["seen"]["components"]), until[id(c)])
                                  for c, _ in detected]),
        "graph_reachable": _sets(
            [(_spread(c["seen"], guess[id(c)])[0] if guess[id(c)] else set(), until[id(c)])
             for c, _ in detected]
        ),
    }  # fmt: skip
    truth_edges = {
        id(c): {(a, b) for a, b in c["truth"]["edges"] if {a, b} <= until[id(c)]}
        for c, _ in detected
    }
    out["propagation"] = {
        "time_order": _sets([(_chain(c["seen"]), truth_edges[id(c)]) for c, _ in detected]),
        "graph": _sets(
            [(_spread(c["seen"], guess[id(c)])[1] if guess[id(c)] else set(), truth_edges[id(c)])
             for c, _ in detected]
        ),
    }  # fmt: skip
    several = [(c, a) for c, a in detected if len(c["active"]) > 1]
    out["several_causes"] = {"cases": len(several)}
    for name in ("graph_explanation", "most_anomalous", "trees"):
        out["several_causes"][name] = _sets(
            [(set(a[0][name]["order"][:2]), set(c["active"])) for c, a in several]
        )
    return out


def _forecast_rows(
    periods: Sequence[iw.Period], ref: Mapping[str, Any], horizon: int
) -> tuple[np.ndarray, np.ndarray, list[slice]]:
    """Features, labels and row ranges of the runs that precede any service onset."""
    xs, ys, parts, at = [], [], [], 0
    latency = iw.INDEX["processor.latency_ms"]
    for p in periods:
        smooth = idt.ewma(idt.zscores(p.observed, ref))
        slope = smooth - np.vstack([smooth[:10], smooth[:-10]])
        x = np.hstack([idt.features(p.observed, ref), slope])
        keep = np.ones(len(x), bool)
        y = np.zeros(len(x), int)
        for i in p.incidents:
            if i["breach"] is None:
                keep[i["start"] : i["end"] + 1] = False  # never reaches the service: not scored
                continue
            keep[i["breach"] : i["end"] + 1] = False
            y[max(0, i["breach"] - horizon) : i["breach"]] = 1
        level = np.abs(idt.zscores(p.observed, ref))
        extra = np.column_stack([np.nan_to_num(level).max(1), slope[:, latency]])
        xs.append(np.hstack([x, extra])[keep])
        ys.append(y[keep])
        parts.append(slice(at, at + int(keep.sum())))
        at += int(keep.sum())
    return np.concatenate(xs), np.concatenate(ys), parts


def prediction(
    train: Sequence[iw.Period],
    validation: Sequence[iw.Period],
    test: Sequence[iw.Period],
    ref: Mapping[str, Any],
    horizons: Sequence[int] = (5, 15, 30),
    resamples: int = 200,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for h in horizons:
        x, y, _ = _forecast_rows(train, ref, h)
        vx, vy, vparts = _forecast_rows(validation, ref, h)
        tx, ty, parts = _forecast_rows(test, ref, h)
        linear = LogisticRegression(max_iter=300, C=0.03).fit(x[:, :-2], y)
        trees = HistGradientBoostingClassifier(max_iter=80, max_depth=3, random_state=0)
        trees.fit(x[:, :-2], y)
        methods = {
            "current_level": lambda m: m[:, -2],
            "latency_trend": lambda m: m[:, -1],
            "logistic": lambda m, clf=linear: clf.predict_proba(m[:, :-2])[:, 1],
            "trees": lambda m, clf=trees: clf.predict_proba(m[:, :-2])[:, 1],
        }
        scores = {k: f(tx) for k, f in methods.items()}
        picks = np.random.default_rng(0).integers(len(parts), size=(resamples, len(parts)))
        rows = [np.concatenate([np.arange(parts[i].start, parts[i].stop) for i in pick])
                for pick in picks]  # fmt: skip
        sampled = {
            k: np.array([average_precision_score(ty[r], s[r]) for r in rows])
            for k, s in scores.items()
        }
        baseline = max(("current_level", "latency_trend"),
                       key=lambda k: average_precision_score(ty, scores[k]))  # fmt: skip
        entry: dict[str, Any] = {"base_rate": float(ty.mean()), "best_baseline": baseline}
        for name, f in methods.items():
            vs = f(vx)
            # threshold: false alarms on validation runs far from any onset stay within budget
            limit = float(np.quantile(vs[vy == 0], 1 - idt.BUDGET / 1000))
            flags = scores[name] > limit
            leads, breaching, at_fault = [], 0, 0
            for p, part in zip(test, parts, strict=True):
                keep = np.ones(iw.RUNS, bool)
                for i in p.incidents:
                    keep[
                        (i["breach"] if i["breach"] is not None else i["start"]) : i["end"] + 1
                    ] = False
                position = np.cumsum(keep) - 1 + part.start
                for i in p.incidents:
                    if i["breach"] is None:
                        continue
                    breaching += 1
                    early = [t for t in range(max(0, i["breach"] - h), i["breach"])
                             if keep[t] and flags[position[t]]]  # fmt: skip
                    if early:
                        leads.append(i["breach"] - early[0])
                        at_fault += early[0] >= i["start"]
            entry[name] = {
                "average_precision": float(average_precision_score(ty, scores[name])),
                "against_baseline": [
                    float(q) for q in np.quantile(sampled[name] - sampled[baseline], [0.025, 0.975])
                ],
                "incidents_warned": len(leads),
                "incidents": breaching,
                "median_lead_runs": float(np.median(leads)) if leads else None,
                "warned_after_the_cause_began": at_fault,
            }
        out[str(h)] = entry
    return out
