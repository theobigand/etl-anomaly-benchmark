# ruff: noqa: E501  (plain-words prose strings of the payload)
"""Explorer payload of the exploratory studies: protocols, panels, arms, contrasts, costs, failures.

Every number is read from a committed analysis, spec or reconciliation file; nothing is typed here
except plain-words titles, questions and limitations that restate the results documents.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

EV = "verification/evidence"
ST = "verification/studies"
ARM_LABEL = {
    "registered:0.0": "registered fault",
    "scale:3.0": "scale x3",
    "scale:30.0": "scale x30",
    "shift:2.0": "shift 2 SD",
    "shift:8.0": "shift 8 SD",
}


def _json(root: Path, rel: str) -> Any | None:
    path = root / rel
    return json.loads(path.read_text()) if path.is_file() else None


def _sha(root: Path, rel: str) -> str | None:
    path = root / rel
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _arm_key(arm: dict[str, Any]) -> str:
    return f"{arm['operator']}:{float(arm['severity'])}"


def _contrast(
    label: str, arm: str, mean, lo, hi, level: str, n: int | None, reading: str | None = None
):
    return {
        "label": label,
        "arm": ARM_LABEL.get(arm, arm),
        "mean": mean,
        "lo": lo,
        "hi": hi,
        "interval": level,
        "n": n,
        "reading": reading,
    }


def _design(spec: dict[str, Any], detectors: list[str] | None = None) -> dict[str, Any]:
    return {
        "tables": len({p["group"] for p in spec["participations"]}),
        "arms": list(dict.fromkeys(ARM_LABEL.get(_arm_key(a), _arm_key(a)) for a in spec["arms"])),
        "detectors": detectors if detectors is not None else spec.get("detectors", []),
        "owner_seed": spec["owner_seed"],
    }


def _execution(reconciliation: dict[str, Any] | None, *keys: str) -> dict[str, Any] | None:
    if not reconciliation:
        return None
    parts = [reconciliation[k] for k in keys if k in reconciliation]
    if not parts:
        return None
    total = lambda f: sum(p[f] for p in parts)  # noqa: E731
    return {
        "series": len(parts),
        "planned": total("planned_runs"),
        "attempts": total("attempts"),
        "completed": sum(p["final_status"].get("completed", 0) for p in parts),
        "timed_out": sum(p["final_status"].get("timeout", 0) for p in parts),
        "stored_results": total("stored_results"),
        "without_result": total("runs_without_stored_result"),
    }


def _fifth(root: Path, rec: dict[str, Any] | None) -> dict[str, Any]:
    spec = _json(root, f"{EV}/exploratory-e5-non-uci-2026-12-19/study_spec.json")
    base = f"{EV}/exploratory-e5-non-uci-2026-12-19/analysis"
    report = _json(root, f"{base}/extension_report_best_case.json")
    cost = _json(root, f"{base}/cost_per_detector.json")
    contrasts = [
        _contrast(
            "rule family minus classical family (recall at 1% budget)",
            arm.split("|")[1] + ":" + str(float(arm.split("|")[2])),
            body["new"]["analysis"]["mean"],
            body["new"]["analysis"]["t_ci95"][0],
            body["new"]["analysis"]["t_ci95"][1],
            "95% t interval over tables",
            body["new"]["analysis"]["n"],
        )
        for arm, body in report["arms"].items()
        if arm.startswith("P-TAB|")
    ]
    detectors = sorted(cost["per_detector"])
    return {
        "key": "other_sources",
        "title": "Tables from other sources: rules against classical detectors",
        "evidence_class": "injected",
        "status": "analysed",
        "question": "Does the earlier rule-versus-classical pattern hold on tables that were not in the first panel?",
        "registration": f"{ST}/exploratory_e5_non_uci_2026-12-19.md",
        "results": f"{ST}/exploratory_e5_results_2026-12-19.md",
        "spec_sha256": _sha(root, f"{EV}/exploratory-e5-non-uci-2026-12-19/study_spec.json"),
        "design": _design(spec, detectors),
        "execution": _execution(rec, "e5"),
        "contrasts": contrasts,
        "per_detector": [
            {
                "detector": d,
                "median_seconds": v["seconds_median"],
                "max_seconds": v["seconds_max"],
                "median_rss_mb": v["peak_rss_mb_median"],
                "runs": v["runs"],
            }
            for d, v in cost["per_detector"].items()
        ],
        "limitations": [
            "Injected anomalies only; 25 tables of mostly unstated origin.",
            "Timings were measured with other jobs running and are not isolated.",
            "No test, no multiplicity correction and no confirmatory claim.",
        ],
    }


def _sixth(root: Path, rec: dict[str, Any] | None) -> dict[str, Any]:
    spec = _json(root, f"{EV}/exploratory-e6-neural-2026-12-20/study_spec.json")
    base = f"{EV}/exploratory-e6-neural-2026-12-20/analysis"
    report = _json(root, f"{base}/neural_contrast_report.json")
    summary = _json(root, f"{base}/neural_study_summary.json")
    names = {
        "a": "rules minus classical (best of each family)",
        "b": "classical minus neural (best of each family)",
        "rn": "rules minus neural (best of each family)",
    }
    contrasts = [
        _contrast(names[k], arm, v[0], v[1], v[2], "90% cluster bootstrap", body["complete"])
        for arm, body in report.items()
        for k, v in body["means"].items()
    ]
    per_detector = [
        {
            "detector": d,
            "median_seconds": summary["median_seconds"][d],
            "max_seconds": summary["max_seconds"][d],
            "recall_by_arm": {ARM_LABEL[a]: m for a, (m, _n) in arms.items()},
        }
        for d, arms in summary["recall_mean_by_detector_and_arm"].items()
    ]
    return {
        "key": "neural",
        "title": "Six neural detectors against rules and classical detectors",
        "evidence_class": "injected",
        "status": "analysed",
        "question": "How do neural detectors at library defaults compare with rules and classical detectors, and does their run-to-run variation change the sizing of a confirmatory contrast?",
        "registration": f"{ST}/exploratory_e6_neural_2026-12-20.md",
        "results": f"{ST}/exploratory_e6_neural_results_2026-12-20.md",
        "spec_sha256": _sha(root, f"{EV}/exploratory-e6-neural-2026-12-20/study_spec.json"),
        "design": _design(spec),
        "execution": _execution(rec, "e6"),
        "contrasts": contrasts,
        "per_detector": per_detector,
        "sizing_ratio": {
            ARM_LABEL[a]: {
                "k": b["ratio"]["k"],
                "upper90": b["ratio"]["upper90"],
                "tables": b["complete"],
            }
            for a, b in report.items()
        },
        "limitations": [
            "Library defaults only: nothing here says what a tuned neural detector could reach.",
            "Three runs of one detector on one table timed out under heavy machine load and count as failures.",
            "Best-of-family maxima are optimistic and the families have unequal sizes (2, 7 and 6 detectors).",
        ],
    }


def _seventh(root: Path, rec: dict[str, Any] | None) -> dict[str, Any]:
    spec = _json(root, f"{EV}/exploratory-e7-tuning-2026-12-20/study_spec.json")
    report = _json(
        root, f"{EV}/exploratory-e7-tuning-2026-12-20/analysis/tuning_contrast_report.json"
    )
    contrasts = []
    for arm, body in report["contrasts_recall"].items():
        for key, label in (("d1", "tuned minus default"), ("d2", "extended minus tuned")):
            for detector in ("pooled", "iforest", "hbos", "knn", "lof"):
                c = body[key][detector]
                contrasts.append(
                    _contrast(
                        f"{label}, {'mean of four detectors' if detector == 'pooled' else detector}",
                        arm,
                        c["mean"],
                        c["lo90"],
                        c["hi90"],
                        "90% cluster bootstrap",
                        c["n"],
                        c.get("reading"),
                    )
                )
    costs = [
        {
            "detector": d,
            "median_seconds": v["median_seconds"],
            "median_rss_mb": v["median_rss_mb"],
            "runs": v["cells"],
            "completed": v["completed"],
            "configurations_tried": sum(v["configuration_statuses"].values()) or None,
        }
        for d, v in report["costs"].items()
    ]
    return {
        "key": "tuning",
        "title": "Label-free tuning of four classical detectors",
        "evidence_class": "injected",
        "status": "analysed",
        "question": "Does selecting a configuration without labels change recall, and does a larger search budget help?",
        "registration": f"{ST}/exploratory_e7_tuning_2026-12-20.md",
        "results": f"{ST}/exploratory_e7_tuning_results_2026-12-20.md",
        "spec_sha256": _sha(root, f"{EV}/exploratory-e7-tuning-2026-12-20/study_spec.json"),
        "design": _design(spec, ["iforest", "hbos", "knn", "lof"]),
        "execution": _execution(rec, "e7_main", "e7_seed2", "e7_seed3"),
        "contrasts": contrasts,
        "per_detector": costs,
        "transfer": report["transfer"],
        "limitations": [
            "Extended means the full grid of every space (10 to 12 configurations): it says nothing about larger budgets.",
            "35 timed-out runs, all of the local outlier factor on two large tables, count as recall 0; the complete-pairs sensitivity is in the analysis file.",
            "Selection on synthetic faults transfers only weakly to the benchmark's injected faults.",
        ],
    }


def _later(
    root: Path, key: str, title: str, question: str, rel: str, spec_dir: str, rec, series, build
):
    """Later studies: design always; contrasts and costs once their analysis is committed."""
    spec = _json(root, f"{EV}/{spec_dir}/study_spec.json")
    analysis_dir = root / EV / spec_dir / "analysis"
    extra = build(root, analysis_dir) if analysis_dir.is_dir() else None
    results = rel.replace(".md", "").replace("exploratory_", "exploratory_", 1)
    results_rel = f"{ST}/{results.replace('_2026-12-20', '_results_2026-12-20')}.md"
    return {
        "key": key,
        "title": title,
        "evidence_class": "injected",
        "status": "analysed" if extra else "registered, not yet analysed",
        "question": question,
        "registration": f"{ST}/{rel}",
        "results": results_rel if (root / results_rel).is_file() else None,
        "spec_sha256": _sha(root, f"{EV}/{spec_dir}/study_spec.json"),
        "design": _design(spec),
        "execution": _execution(rec, *series) if extra else None,
        "contrasts": extra["contrasts"] if extra else [],
        "per_detector": extra["per_detector"] if extra else [],
        "limitations": extra["limitations"]
        if extra
        else ["See the registration: limits are stated before any result."],
    }


def _fit_cap_extra(root: Path, analysis: Path) -> dict[str, Any]:
    report = json.loads((analysis / "fit_cap_report.json").read_text())
    contrasts = [
        _contrast(
            f"capped minus uncapped, {name.split('/')[0]} at {int(name.split('/')[1]):,} rows",
            arm,
            c["mean"],
            c["lo90"],
            c["hi90"],
            "90% cluster bootstrap",
            c["n"],
            c.get("reading"),
        )
        for arm, body in report["contrasts_recall"].items()
        for name, c in body.items()
    ]
    per = [
        {
            "detector": name,
            "median_seconds": c["median_seconds"],
            "median_rss_mb": c["median_rss_mb"],
            "runs": c["planned"],
            "completed": c["completed"],
        }
        for name, c in report["cost"]["cells"].items()
    ]
    return {
        "contrasts": contrasts,
        "per_detector": per,
        "limitations": [
            "Eight convenience tables with more than 20,000 training rows; five have 50,000 or more, so that cap level covers five tables.",
            "Two uncapped runs of the largest neural detector timed out and count as recall 0.",
            "Deep SVDD scores do not reproduce between identical reruns; its cap effects are weak evidence. Only the autoencoder reports convergence.",
        ],
    }


def _tuned_neural_extra(root: Path, analysis: Path) -> dict[str, Any]:
    report = json.loads((analysis / "tuned_neural_report.json").read_text())
    names = {
        "d1": "tuned (8) minus default",
        "l1": "lean (4) minus default",
        "d2": "tuned minus lean",
    }
    contrasts = []
    for arm, body in report["contrasts_recall"].items():
        for step, label in names.items():
            for detector, c in {
                "mean of four detectors": body[step]["pooled"],
                **body[step]["by_detector"],
            }.items():
                contrasts.append(
                    _contrast(
                        f"{label}, {detector}",
                        arm,
                        c["mean"],
                        c["lo90"],
                        c["hi90"],
                        "90% cluster bootstrap",
                        c["n"],
                        c.get("reading"),
                    )
                )
    per = [
        {
            "detector": name,
            "median_seconds": v["median_run_seconds"],
            "median_rss_mb": v["median_peak_rss_mb"],
            "runs": v["cells"],
            "completed": v["completed"],
            "configurations_tried": v["median_configurations_evaluated"],
        }
        for name, v in report["time_budget"].items()
    ]
    return {
        "contrasts": contrasts,
        "per_detector": per,
        "limitations": [
            "Sixteen small exposed tables; a search of four or eight configurations under a 300-second limit says nothing about the best achievable neural performance.",
            "LUNAR sits at the recall ceiling or floor on most registered-arm tables, so that arm cannot show a LUNAR effect.",
            "Only the autoencoder reports convergence; selection transfers weakly to the benchmark faults.",
        ],
    }


def _factorial_extra(root: Path, analysis: Path) -> dict[str, Any]:
    report = json.loads((analysis / "factorial_report.json").read_text())
    contrasts = []
    for source, label in (
        ("comparison_pooled_injected_arms", "family means"),
        ("comparison_pooled_injected_arms_best_of_family", "best detector of each family"),
    ):
        for comparison, body in report[source].items():
            for pair, c in body.items():
                contrasts.append(
                    _contrast(
                        f"{pair.replace('-', ' minus ')}, {label}, {comparison.replace('_', ' ')}",
                        "all four injected arms",
                        c["mean"],
                        c["lo90"],
                        c["hi90"],
                        "90% cluster bootstrap",
                        c["n"],
                        c["reading"],
                    )
                )
    per = [
        {
            "detector": name,
            "median_seconds": c["median_seconds"],
            "median_rss_mb": c["median_rss_mb"],
            "runs": c["planned"],
            "completed": c["completed"],
        }
        for name, c in report["denominators_and_cost"]["cells"].items()
    ]
    return {
        "contrasts": contrasts,
        "per_detector": per,
        "limitations": [
            "Twelve small exposed tables; a cap of 5,000 rows binds only mildly, so equal-resource and uncapped levels are close by construction.",
            "Rules are train-derived: no domain-informed rule suite and no human cost is measured.",
            "Two numeric fault operators; isolation forest is weak here, so the classical family mean depends on its detectors.",
        ],
    }


def studies_payload(root: Path) -> dict[str, Any]:
    reconciliation = _json(root, f"{EV}/run_reconciliation_2026-12-20/reconciliation.json")
    inventory = _json(root, f"{EV}/detector_inventory_2026-12-20/inventory.json")
    studies = [
        _fifth(root, reconciliation),
        _sixth(root, reconciliation),
        _seventh(root, reconciliation),
        _later(
            root,
            "fit_cap",
            "Training-size limits on eight large tables",
            "How much of a detector's quality, cost and ranking depends on the number of training rows it sees?",
            "exploratory_e8_fit_cap_2026-12-20.md",
            "exploratory-e8-fit-cap-2026-12-20",
            reconciliation,
            ("e8_main", "e8_seed2", "e8_seed3"),
            _fit_cap_extra,
        ),
        _later(
            root,
            "tuned_neural",
            "Label-free tuning of four neural detectors",
            "Does a label-free search under a fixed budget change what neural detectors reach, and at what cost?",
            "exploratory_e9_tuned_neural_2026-12-20.md",
            "exploratory-e9-tuned-neural-2026-12-20",
            reconciliation,
            ("e9_main", "e9_seed2", "e9_seed3"),
            _tuned_neural_extra,
        ),
        _later(
            root,
            "factorial",
            "Factorial pilot: detector families under equal and best-achievable resources",
            "Does the ranking of rules, classical and neural detectors change between an equal-resource and a best-achievable comparison?",
            "exploratory_e10_factorial_2026-12-20.md",
            "exploratory-e10-factorial-2026-12-20",
            reconciliation,
            ("e10_main", "e10_seed2"),
            _factorial_extra,
        ),
    ]
    return {
        "studies": studies,
        "inventory": None if inventory is None else _inventory(inventory),
        "reconciliation": reconciliation,
    }


def _inventory(inv: dict[str, Any]) -> dict[str, Any]:
    rows = [
        {
            "detector": name,
            "family": e["family"],
            "kind": e["kind"],
            "applicability": e["applicability"],
            "executor_studies": sorted({s["study"] for s in e["executor_studies"]}),
            "gaps": e["gaps"],
        }
        for name, e in inv["registered"].items()
    ]
    return {
        "rows": rows,
        "gap_counts": inv["counts"]["gaps"],
        "other_roles": inv["counts"]["other_roles"],
    }
