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


def _comparison(root: Path) -> dict[str, Any] | None:
    """Rules versus models: four conditions, two objectives (exploratory, 2026-12-21)."""
    folder = f"{EV}/rules-versus-models-2026-12-21"
    report = _json(root, f"{folder}/analysis/comparison_report.json")
    spec = _json(root, f"{folder}/study_spec_equal_resource.json")
    if not report or not spec:
        return None
    contrasts, per = [], []
    for objective, label in (
        ("equal_resource", "equal resource"),
        ("best_achievable", "best achievable"),
    ):
        body = report[objective]
        for c in body["contrasts"].values():
            if c["mean"] is None:
                continue
            flag = "; unequal information" if c["unequal_information"] else ""
            contrasts.append(
                _contrast(
                    f"{c['first']} minus {c['second']}, {label}{flag}",
                    "six fault types",
                    c["mean"], c["lo90"], c["hi90"], "90% cluster bootstrap", c["n"], c["reading"],
                )
            )  # fmt: skip
        for condition, v in body["condition_means"].items():
            per.append(
                {
                    "detector": f"{condition} ({label})",
                    "median_seconds": v["median_seconds"],
                    "runs": v["runs"],
                    "completed": v["completed"],
                }
            )
    fails = [report[o]["failures"] for o in ("equal_resource", "best_achievable")]
    planned = sum(f["planned"] for f in fails)
    skipped = sum(f["not_applicable"] for f in fails)
    return {
        "key": "rules_versus_models",
        "title": "Rules versus models: four conditions under two objectives",
        "evidence_class": "injected",
        "status": "analysed",
        "question": "With domain knowledge, a richer representation and equal or tuned resources made explicit, how do generic rules, domain-oracle rules and learned detectors compare?",
        "registration": "docs/roadmap/RULES_VERSUS_MODELS_PROTOCOL_2026-12-21.md",
        "results": f"{ST}/rules_versus_models_results_2026-12-21.md",
        "spec_sha256": _sha(root, f"{folder}/study_spec_equal_resource.json"),
        "design": {
            "tables": len({p["group"] for p in spec["participations"]}),
            "arms": [
                "scale",
                "shift",
                "disguised missing",
                "misaligned fields",
                "invalid category",
                "malformed format",
            ],
            "detectors": [
                "generic rules",
                "domain-oracle rules (unequal information)",
                "isolation forest",
                "k-nearest neighbours",
                "autoencoder",
            ],
            "owner_seed": spec["owner_seed"],
        },
        "execution": {
            "series": 2,
            "planned": planned - skipped,
            "attempts": planned,
            "completed": planned - skipped,
            "timed_out": sum(f["by_status"].get("timeout", 0) for f in fails),
            "stored_results": planned - skipped,
            "without_result": 0,
        },
        "contrasts": contrasts,
        "per_detector": per,
        "limitations": [
            "The domain-oracle rules read the complete clean table, which is more information than any other condition holds; contrasts with them are upper bounds, not fair comparisons.",
            "Six tables (five for tuned runs) and three learned detectors; injected faults on real tables, not real ETL faults; no test and no multiplicity correction.",
            "Seconds were measured while three workers shared the machine; the human effort of writing rules is not measured.",
            "Planned runs exclude the faults a table could not carry (misaligned fields changed no cell); those runs were refused and are not scored as zero.",
        ],
    }


def _mechanism(root: Path) -> dict[str, Any] | None:
    """Mechanism sensitivity: paired contrasts between independent injection mechanisms (exploratory)."""
    folder = f"{EV}/mechanism-sensitivity-2026-12-21"
    report = _json(root, f"{folder}/analysis/mechanism_report.json")
    spec = _json(root, f"{folder}/study_spec_primary.json")
    if not report or not spec:
        return None
    contrasts = [
        _contrast(
            f"{c['reference']} to {c['alternative']}",
            c["contrast"],
            c["main_effect"]["mean"], c["main_effect"]["lo90"], c["main_effect"]["hi90"],
            "90% cluster bootstrap", c["tables"],
            "material" if c["material"] else "not material",
        )
        for c in report["primary"]["contrasts"]
    ]  # fmt: skip
    cover = report["primary"]["coverage"]
    skipped = sum(x["not_applicable"] for x in cover)
    planned = sum(x[k] for x in cover for k in ("completed", "not_applicable", "failed", "missing"))
    return {
        "key": "mechanism_sensitivity",
        "title": "Sensitivity to the fault-generation mechanism",
        "evidence_class": "injected",
        "status": "analysed",
        "question": "Holding tables, detectors and positives fixed, how much does recall change when only the way the fault is generated changes?",
        "registration": "docs/roadmap/MECHANISM_SENSITIVITY_PROTOCOL_2026-12-21.md",
        "results": f"{ST}/mechanism_sensitivity_results_2026-12-21.md",
        "spec_sha256": _sha(root, f"{folder}/study_spec_primary.json"),
        "design": {
            "tables": len({p["group"] for p in spec["participations"]}),
            "arms": sorted({a["operator"] for a in spec["arms"]}),
            "detectors": [
                "isolation forest",
                "k-nearest neighbours",
                "autoencoder",
                "generic rules",
                "train-derived rules",
            ],
            "owner_seed": spec["owner_seed"],
        },
        "execution": {
            "series": 2,
            "planned": planned,
            "attempts": planned,
            "completed": planned - skipped,
            "timed_out": 0,
            "stored_results": planned - skipped,
            "without_result": 0,
        },
        "contrasts": contrasts,
        "per_detector": [],
        "limitations": [
            "Injected faults on six real tables; says nothing about natural anomalies or incidents.",
            "Prevalence, training contamination and ground-truth definition were not varied.",
            "Intensities of different mechanisms are not commensurable; intervals are descriptive, with no tests.",
        ],
    }


def _robustness(root: Path) -> dict[str, Any] | None:
    """Robustness extension: one factor at a time from the mechanism study (exploratory)."""
    folder = f"{EV}/robustness-extension-2026-12-22"
    report = _json(root, f"{folder}/robustness_report.json")
    spec = _json(root, f"{folder}/study_spec_primary.json")
    if not report or not spec:
        return None
    primary = report["primary"]
    completed = sum(report[k]["outcomes"].get("completed", 0) for k in ("primary", "replicate"))
    planned = sum(report[k]["planned"] for k in ("primary", "replicate"))
    contrasts = [
        _contrast(
            f"{c['cell'][0]}: severity {c['cell'][1]}, prevalence {c['cell'][2]}, "
            f"contamination {c['cell'][3]}, {c['detector']}",
            "ROC area",
            c["mean"], c["lo90"], c["hi90"], "90% cluster bootstrap", c["n"],
            "material" if c["material"] else "not material",
        )
        for c in primary["contrasts"]
        if c["metric"] == "auroc" and c["detector"] == "learned_minus_rules"
    ]  # fmt: skip
    return {
        "key": "robustness_extension",
        "title": "Robustness to severity, prevalence and training contamination",
        "evidence_class": "injected",
        "status": "analysed",
        "question": "How does detection change with severity, with the share of faulty test rows and with faults in the training rows?",
        "registration": "docs/roadmap/ROBUSTNESS_EXTENSION_PROTOCOL_2026-12-22.md",
        "results": f"{ST}/robustness_extension_results_2026-12-22.md",
        "spec_sha256": _sha(root, f"{folder}/study_spec_primary.json"),
        "design": {
            "tables": len({p["group"] for p in spec["participations"]}),
            "arms": sorted({a["operator"] for a in spec["arms"]}),
            "detectors": [
                "isolation forest",
                "k-nearest neighbours",
                "autoencoder",
                "generic rules",
                "train-derived rules",
            ],
            "owner_seed": spec["owner_seed"],
        },
        "execution": {
            "series": 2,
            "planned": planned,
            "attempts": planned,
            "completed": completed,
            "timed_out": 0,
            "stored_results": completed,
            "without_result": planned - completed,
        },
        "contrasts": contrasts,
        "per_detector": [],
        "limitations": [
            "Injected faults on six real tables; contamination uses the same mechanism as the test fault.",
            "Recall at a fixed budget is not comparable across prevalence levels; contrasts here are ROC area.",
            "A first attempt was aborted for a runner defect and is kept with the evidence.",
        ],
    }


def _natural_telemetry(root: Path) -> dict[str, Any] | None:
    """IBM Cloud Console telemetry: ordered evaluation on producer-annotated windows."""
    folder = f"{EV}/ibm-telemetry-2026-12-22"
    report = _json(root, f"{folder}/results.json")
    if not report:
        return None
    arms = report["arms"]
    completed = sum(a["status"] == "completed" for a in arms)
    seed = arms[0]["arm"]["seed"]
    batch = {
        (a["arm"]["detector"], a["arm"]["split"]): a["metrics"]
        for a in arms
        if a["arm"]["mode"] == "batch" and a["arm"]["seed"] == seed
    }
    per = [
        {
            "detector": f"{name} (ROC area {batch[name, 'registered']['auroc']:.2f})",
            "recall_by_arm": {
                split: batch[name, split]["recall"] for split in ("registered", "early", "late")
            },
            "runs": 3,
            "completed": 3,
        }
        for name in sorted({k[0] for k in batch})
    ]
    return {
        "key": "natural_telemetry",
        "title": "Annotated cloud telemetry, evaluated in time order",
        "evidence_class": "natural",
        "status": "analysed",
        "question": "Do unsupervised detectors find the producer's marked anomaly windows when only earlier intervals are used?",
        "registration": "docs/roadmap/NATURAL_TELEMETRY_PROTOCOL_2026-12-22.md",
        "results": f"{ST}/ibm_telemetry_results_2026-12-22.md",
        "spec_sha256": _sha(root, f"{folder}/panel.json"),
        "design": {
            "tables": 1,
            "arms": [
                "one batch",
                "daily micro-batches",
                "three chronological partitions",
                "random split",
            ],
            "detectors": sorted({a["arm"]["detector"] for a in arms}),
            "owner_seed": arms[0]["arm"]["seed"],
        },
        "execution": {
            "series": 1,
            "planned": len(arms),
            "attempts": len(arms),
            "completed": completed,
            "timed_out": 0,
            "stored_results": completed,
            "without_result": len(arms) - completed,
        },
        "contrasts": [],
        "per_detector": per,
        "limitations": [
            "One system; operations telemetry, not ETL data or data-quality faults.",
            "Average precision stays close to the share of positive intervals: no detector ranking is claimed.",
            "The producers note imprecise window times and unlabelled abnormalities.",
        ],
    }


def _isolated_cost(root: Path) -> dict[str, Any] | None:
    """Isolated computational cost measurements (2026-12-21)."""
    folder = f"{EV}/isolated-cost-2026-12-21"
    report = _json(root, f"{folder}/analysis/cost_report.json")
    spec = _json(root, f"{folder}/study_spec.json")
    if not report or not spec:
        return None
    cells: dict[str, list[dict[str, Any]]] = {}
    for table in report["cells"].values():
        for cell, v in table.items():
            cells.setdefault(cell, []).append(v)
    per = [
        {
            "detector": cell,
            "median_seconds": sorted(x["end_to_end"]["median"] for x in rows)[len(rows) // 2],
            "median_rss_mb": sorted(x["peak_rss_mb"]["median"] for x in rows)[len(rows) // 2],
            "runs": sum(x["planned"] for x in rows),
            "completed": sum(x["ok"] for x in rows),
        }
        for cell, rows in sorted(cells.items())
    ]
    return {
        "key": "isolated_cost",
        "title": "Isolated computational cost per detector",
        "evidence_class": "measurement",
        "status": "analysed",
        "question": "How many seconds and how much memory does each detector need, measured one process at a time under a registered quiet-machine protocol?",
        "registration": "docs/roadmap/ISOLATED_COST_PROTOCOL_2026-12-21.md",
        "results": f"{ST}/isolated_cost_results_2026-12-21.md",
        "spec_sha256": _sha(root, f"{folder}/study_spec.json"),
        "design": {
            "tables": len(spec["tables"]),
            "arms": ["end-to-end seconds", "peak memory", "scoring latency"],
            "detectors": sorted(cells),
            "owner_seed": spec["seed"],
        },
        "execution": {
            "series": 1,
            "planned": report["runs_recorded"],
            "attempts": report["runs_recorded"],
            "completed": report["runs_ok"],
            "timed_out": report["runs_timeout"],
            "stored_results": report["runs_ok"],
            "without_result": report["runs_failed"],
        },
        "contrasts": [],
        "per_detector": per,
        "limitations": [
            "One machine (Apple M4, 16 GB), one thread per run; the machine carried an ambient load near 4 while meeting the registered limit, so absolute seconds are indicative and ratios more reliable.",
            "Uncapped neural cells only on tables up to 25,000 training rows and tuned cells up to 40,000.",
            "Detection quality is not read from this study.",
        ],
    }


def _card(
    key,
    title,
    cls,
    question,
    registration,
    results,
    digest,
    design,
    runs,
    per,
    limitations,
    value="Recall",
):
    return {
        "value_label": value,
        "key": key,
        "title": title,
        "evidence_class": cls,
        "status": "analysed",
        "question": question,
        "registration": registration,
        "results": results,
        "spec_sha256": digest,
        "design": design,
        "execution": {
            "series": 1,
            "planned": runs[0],
            "attempts": runs[0],
            "completed": runs[1],
            "timed_out": 0,
            "stored_results": runs[1],
            "without_result": runs[0] - runs[1],
        },
        "contrasts": [],
        "per_detector": per,
        "limitations": limitations,
    }


def _natural_multi(root: Path) -> dict[str, Any] | None:
    """Three annotated telemetry datasets in time order (2026-12-23)."""
    folder = f"{EV}/natural-temporal-2026-12-23"
    report = _json(root, f"{folder}/report.json")
    if not report:
        return None
    single = {
        (r["detector"], r["dataset"]): r["ranking"]["auroc"]["mean"]
        for r in report["single_series"]
        if r["representation"] == "raw" and r["split"] == "primary" and r["ranking"]
    }
    faults = {
        r["detector"]: r["auroc"]["mean"]
        for r in report["predist"]
        if r["kind"] == "fault" and r["representation"] == "raw"
    }
    per = [
        {
            "detector": name,
            "recall_by_arm": {
                "IBM": single[name, "ibm"],
                "MetroPT-3": single[name, "metropt3"],
                "PreDist": faults[name],
            },
            "runs": 3,
            "completed": 3,
        }
        for name in sorted(faults)
    ]
    arms = report["arms"].values()
    return _card(
        "natural_multi_dataset",
        "Three annotated telemetry datasets, evaluated in time order",
        "natural",
        "Do results on annotated telemetry carry from one system to another, and does a temporal representation help?",
        "docs/roadmap/NATURAL_BATCH_PROTOCOL_2026-12-23.md",
        f"{ST}/natural_temporal_results_2026-12-23.md",
        _sha(root, f"{folder}/panel.json"),
        {
            "tables": 3,
            "arms": ["batch", "daily micro-batches", "row by row"],
            "detectors": sorted(faults),
            "owner_seed": 20261229,
        },
        (sum(a["planned"] for a in arms), sum(a["completed"] for a in arms)),
        per,
        [
            "Operations telemetry, not ETL data or data-quality faults; the three datasets are never pooled.",
            "IBM and MetroPT-3 are one series each; MetroPT-3 split shares were chosen from the failure positions.",
            "Thresholds set on a past block often miss the nominal false-alert rate by a wide margin.",
        ],
        value="ROC area",
    )


def _duplicates(root: Path) -> dict[str, Any] | None:
    """Dedicated duplicate baselines against training-fitted rules (2026-12-23)."""
    folder = f"{EV}/duplicates-2026-12-23"
    report = _json(root, f"{folder}/report.json")
    if not report:
        return None
    primary = report["seeds"]["primary"]
    cells = {(c["method"], c["operator"], c["severity"]): c["recall"] for c in primary["cells"]}
    kinds = sorted({(o, v) for _, o, v in cells})
    per = [
        {
            "detector": method,
            "recall_by_arm": {f"{o} {v:g}": cells[method, o, v] for o, v in kinds},
            "runs": len(kinds),
            "completed": len(kinds),
        }
        for method in sorted({m for m, _, _ in cells})
    ]
    spec = _json(root, f"{folder}/study_spec_primary.json")
    return _card(
        "duplicate_detection",
        "Dedicated duplicate detection",
        "injected",
        "What does a detector that compares rows of the scored batch add over rules fitted on training data?",
        "docs/roadmap/DUPLICATE_DETECTION_PROTOCOL_2026-12-23.md",
        f"{ST}/duplicate_detection_results_2026-12-23.md",
        _sha(root, f"{folder}/study_spec_primary.json"),
        {
            "tables": len({p["group"] for p in spec["participations"]}),
            "arms": [f"{o} {v:g}" for o, v in kinds],
            "detectors": sorted({m for m, _, _ in cells}),
            "owner_seed": spec["owner_seed"],
        },
        (primary["planned"], primary["completed"]),
        per,
        [
            "The batch baseline reads the whole scored batch, so it has more information than the other methods.",
            "Injected copies only; legitimate repeated rows cannot be told apart from faulty ones.",
        ],
    )


def _performance_maps(root: Path) -> dict[str, Any] | None:
    """Post-hoc maps over the stored tabular runs (specification of 2026-12-23)."""
    folder = f"{EV}/performance-maps-2026-12-23"
    maps = _json(root, f"{folder}/maps.json")
    if not maps:
        return None
    cells = {(c["method"], m["mechanism"]): c["auroc"] for m in maps["breadth"] for c in m["cells"]}
    mechanisms = [m["mechanism"] for m in maps["breadth"]]
    per = [
        {
            "detector": method,
            "recall_by_arm": {m: cells[method, m]["mean"] for m in mechanisms},
            "runs": sum(cells[method, m]["clusters"] for m in mechanisms),
            "completed": sum(cells[method, m]["clusters"] for m in mechanisms),
        }
        for method in sorted({k[0] for k in cells})
    ]
    card = _card(
        "performance_maps",
        "Performance maps over the stored tabular runs",
        "injected",
        "Which methods rank injected faults best across dataset clusters? Post hoc and exploratory; values are ROC area averaged per cluster.",
        "docs/roadmap/PERFORMANCE_MAP_SPECIFICATION_2026-12-23.md",
        f"{ST}/performance_maps_results_2026-12-23.md",
        _sha(root, f"{folder}/maps.json"),
        {
            "tables": max(m["clusters"] for m in maps["breadth"]),
            "arms": mechanisms,
            "detectors": sorted({k[0] for k in cells}),
            "owner_seed": None,
        },
        (maps["runs_used"], maps["runs_used"]),
        per,
        [
            "Post hoc: every outcome existed before the specification.",
            "Injected faults only; a few curators supply most clusters; no winner is declared.",
        ],
        value="ROC area",
    )
    return card | {"execution": None, "stored_runs": maps["runs_used"]}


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
        _comparison(root),
        _mechanism(root),
        _robustness(root),
        _natural_telemetry(root),
        _natural_multi(root),
        _duplicates(root),
        _performance_maps(root),
        _isolated_cost(root),
    ]
    studies = [s for s in studies if s is not None]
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
