"""Machine-readable inventory of every detector in the repository, with its evidence and gaps.

Discovery is by source: every class of ``src/etl_benchmark/quality``, ``research`` and ``tools``
that has a ``fit`` and a ``score`` (or ``decision_function``), inherited methods included. Each
class must be listed in ``CLASSIFIED`` (a registered detector, a component, a base class, a
configuration wrapper or a detector outside the benchmark registry), so a new detector cannot
appear without an entry. For registered detectors the evidence is read from the committed study
specifications and result summaries; nothing is run. The output is deterministic.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path
from typing import Any

import detector_applicability as da
import detector_registry as dr
import engine_tuning as et
import pilot_analysis as pa

ROOT = Path(__file__).resolve().parents[1]
SCAN = ("src/etl_benchmark/quality", "research", "tools")
EVIDENCE = ROOT / "verification/evidence"
#: legacy registry name -> unit-executor registry name (the former is the one of the pool studies)
LEGACY = {"isolation_forest": "iforest"}
BASE, COMPONENT, WRAPPER, OUTSIDE = (
    "base_class",
    "component",
    "configuration_wrapper",
    "outside_registry",
)
#: registered detectors the unit executor reaches as a condition of the rule baseline, not by name
EXECUTOR_ROUTES = {"great_expectations": "rule_baseline with rule_set=ge_generic"}
#: class -> (role, note) for every discovered class that is not a registered detector
CLASSIFIED: dict[str, tuple[str, str]] = {
    "LinearForecast": (
        "outside_registry",
        "one-step linear forecaster of the temporal quality study, run by its own runner",
    ),
    "DomainOracleRules": (
        COMPONENT,
        "oracle rule set of the rule baseline (rule_set=domain_oracle); reads the clean table",
    ),
    "Detector": (BASE, "abstract contract: fit, score, predict"),
    "PyODDetector": (BASE, "shared preparation of the PyOD-based detectors"),
    "TorchDetector": (BASE, "PyOD estimators that need PyTorch and a seed"),
    "ReconstructionModel": (COMPONENT, "network of the autoencoder detector"),
    "TunableReconstruction": (COMPONENT, "network of the tunable autoencoder of the engine tuning"),
    "TunableAutoencoder": (
        WRAPPER,
        "autoencoder with a learning rate and a bottleneck width as options, for the engine tuning",
    ),
    "TailProbabilityModel": (COMPONENT, "inductive tail scorer of ECOD and COPOD"),
    "PCAReconstruction": (COMPONENT, "reconstruction model of the PCA detector"),
    "PaddedAE1SVM": (COMPONENT, "estimator of the AE1SVM detector"),
    "SeededDeepSVDD": (
        WRAPPER,
        "Deep SVDD that also seeds the global generators; reproducible refits, separate class",
    ),
    "Tuned": (WRAPPER, "label-free engine tuning of a registered detector"),
    "_Neural": (WRAPPER, "label-free engine tuning of a neural detector"),
    "TemporalDriftDetector": (
        OUTSIDE,
        "opt-in temporal drift detector; needs a time column; not in the registry or the executor",
    ),
    "LSTMAutoencoder": (
        OUTSIDE,
        "sequence autoencoder of the time-series pilot and cost study; not in the registry",
    ),
    "RunningZScore": (
        OUTSIDE,
        "incremental z-score of the ordered-evaluation engine; the only incremental detector; "
        "not in the registry",
    ),
    "DuplicateDistance": (
        COMPONENT,
        "distance behind the duplicate_batch and duplicate_history rule sets of the engine",
    ),
    "FailureCount": (OUTSIDE, "operational incident baseline (AIOps layer), not a table detector"),
    "RobustZ": (OUTSIDE, "operational incident baseline (AIOps layer), not a table detector"),
    "Logistic": (OUTSIDE, "operational incident baseline (AIOps layer), not a table detector"),
}
#: unit-specific rule class -> registered rule name (the registry stores the same class)
RULE_CLASSES = {"TabularConstraints": "rule_baseline"}


def discover(root: Path = ROOT) -> dict[str, dict[str, Any]]:
    """Classes with fit and score (inherited included): file, bases and constructor defaults."""
    found: dict[str, dict[str, Any]] = {}
    for folder in SCAN:
        for path in sorted((root / folder).glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.ClassDef):
                    methods = {n.name for n in node.body if isinstance(n, ast.FunctionDef)}
                    found[node.name] = {
                        "file": str(path.relative_to(root)),
                        "bases": [ast.unparse(b).split(".")[-1] for b in node.bases],
                        "methods": methods,
                        "defaults": _defaults(node),
                    }

    def inherited(name: str, seen: tuple[str, ...] = ()) -> set[str]:
        if name not in found or name in seen:
            return set()
        out = set(found[name]["methods"])
        for base in found[name]["bases"]:
            out |= inherited(base, (*seen, name))
        return out

    return {
        n: {k: v for k, v in info.items() if k != "methods"}
        for n, info in found.items()
        if "fit" in inherited(n) and {"score", "decision_function"} & inherited(n)
    }


def _defaults(node: ast.ClassDef) -> dict[str, str]:
    for item in node.body:
        if isinstance(item, ast.FunctionDef) and item.name == "__init__":
            args = item.args
            names = [a.arg for a in args.args if a.arg != "self"]
            defaults = [None] * (len(names) - len(args.defaults)) + list(args.defaults)
            return {
                n: ast.unparse(d) for n, d in zip(names, defaults, strict=True) if d is not None
            }
    return {}


def inventory_table(root: Path = ROOT) -> dict[str, dict[str, str]]:
    """The published comparable-detector table (name -> field -> text)."""
    rows = {}
    text = (root / "verification/detector_inventory.md").read_text()
    for line in text.splitlines():
        match = re.match(r"^\| `([^`]+)` \|(.*)\|$", line)
        if match:
            cells = [c.strip() for c in match.group(2).split("|")]
            keys = ("family", "origin", "input", "preprocessing", "cap", "score", "threshold")
            rows[match.group(1)] = dict(zip(keys, cells, strict=True))
    return rows


def executor_evidence(root: Path = ROOT) -> dict[str, list[dict[str, Any]]]:
    """Registered detector -> the analysed exploratory studies that ran it on real tables."""
    out: dict[str, list[dict[str, Any]]] = {}
    for spec_path in sorted((root / "verification/evidence").glob("*/study_spec*.json")):
        spec = json.loads(spec_path.read_text())
        if "participations" not in spec or "arms" not in spec:
            continue
        folder = spec_path.parent
        if not ((folder / "analysis").is_dir() or (folder / "results_summary.json").is_file()):
            continue  # registered but not analysed: no evidence yet
        for protocol in sorted({p["protocol"] for p in spec["participations"]}):
            names = spec.get("detectors") or (*pa.RULE_FAMILY[protocol], *pa.ML_FAMILY)
            tables = sum(1 for p in spec["participations"] if p["protocol"] == protocol)
            caps = sorted({a.get("fit_cap", 0) for a in spec["arms"] if a["protocol"] == protocol})
            for name in names:
                base, _, variant = name.rpartition("_")
                known = variant in ("tuned", "extended", "lean") and base in dr.executor_table()
                out.setdefault(base if known else name, []).append(
                    {
                        "study": spec["study"],
                        "spec": spec_path.name,
                        "protocol": protocol,
                        "tables": tables,
                        "variant": variant if known else "default",
                        "fit_caps": caps,
                    }
                )
    return out


def pool_evidence(root: Path = ROOT) -> dict[str, Any]:
    """Detectors of the labelled-pool and complete-registry studies (defaults, real tables)."""
    pool = json.loads(
        (root / "verification/evidence/labelled_pool/labelled_results.json").read_text()
    )
    skipped: dict[str, int] = {}
    for names in pool["skipped"].values():
        for name in names:
            skipped[name] = skipped.get(name, 0) + 1
    return {
        "detectors": sorted(pool["median_rank_all"]),
        "problems": pool["problems"],
        "skipped": skipped,
    }


def convergence_check(root: Path = ROOT) -> dict[str, Any]:
    path = root / "verification/evidence/detector_convergence_2026-12-19/convergence.json"
    return {
        name: {"converged_at_default": v["converged_at_default"]}
        for name, v in json.loads(path.read_text()).items()
    }


def test_files(name: str, root: Path = ROOT) -> list[str]:
    needle = re.compile(rf"\b{re.escape(name)}\b")
    hits = []
    for folder in ("tests", "research/tests"):
        for path in sorted((root / folder).glob("*.py")):
            if needle.search(path.read_text()):
                hits.append(str(path.relative_to(root)))
    return hits


def build(root: Path = ROOT) -> dict[str, Any]:
    classes = discover(root)
    table = inventory_table(root)
    studies = executor_evidence(root)
    pool = pool_evidence(root)
    convergence = convergence_check(root)
    applicability: dict[str, dict[str, str]] = {}
    for cell in da.matrix():
        applicability.setdefault(cell["detector"], {})[cell["protocol"]] = cell["status"]
    registered = {}
    for name in dr.names():
        spec = dr.spec(name)
        legacy = next((k for k, v in LEGACY.items() if v == spec.executor_name), name)
        row = table.get(legacy) or table.get(name, {})
        runs = studies.get(spec.executor_name or name, [])
        real_variants = sorted({r["variant"] for r in runs})
        space = et.SPACES.get(spec.executor_name or "")
        gaps = []
        if spec.executor_name is None and not spec.unit_protocol and name not in EXECUTOR_ROUTES:
            gaps.append("not constructible in the unit executor")
        if spec.executor_name and not runs:
            gaps.append("integrated in the executor but not run in any exploratory study")
        if runs and real_variants == ["default"] and spec.kind == "learned":
            gaps.append("evaluated at library defaults only (no tuned variant on real tables)")
        if spec.kind == "learned" and space is None:
            gaps.append("no registered tuning space")
        if spec.kind == "learned" and not any(r["fit_caps"] != [0] for r in runs):
            gaps.append("never run with a fit cap in the unit executor")
        if not test_files(spec.cls, root):
            gaps.append("no test file names the class")
        if name in convergence and not convergence[name]["converged_at_default"]:
            gaps.append("not converged at its library default on the synthetic check")
        in_pool = legacy in pool["detectors"]
        if not in_pool and not spec.unit_protocol:
            gaps.append("absent from the labelled-pool study")
        registered[name] = {
            "class": spec.cls,
            "module": spec.module,
            "family": spec.family,
            "kind": spec.kind,
            "executor_name": spec.executor_name,
            "executor_route": EXECUTOR_ROUTES.get(name),
            "unit_protocol": spec.unit_protocol,
            "published_table": row,
            "applicability": applicability.get(name, {}),
            "tuning_space": space[1] if space else None,
            "constructor_defaults": classes.get(spec.cls, {}).get("defaults", {}),
            "executor_studies": runs,
            "pool_study": {
                "evaluated": in_pool,
                "datasets_skipped_by_size": pool["skipped"].get(legacy, 0),
            },
            "synthetic_convergence_check": convergence.get(name),
            "test_files": test_files(spec.cls, root),
            "gaps": gaps,
        }
    listed = {s.cls for s in map(dr.spec, dr.names())} | set(RULE_CLASSES)
    others = {}
    for cls, info in sorted(classes.items()):
        if cls in listed:
            continue
        role, note = CLASSIFIED.get(
            cls,
            (WRAPPER, "label-free tuned variant")
            if cls.startswith("Tuned")
            else ("unclassified", ""),
        )
        others[cls] = {
            "file": info["file"],
            "role": role,
            "note": note,
            "test_files": test_files(cls, root),
        }
    return {
        "registered": registered,
        "other_classes": others,
        "pool": {"detectors": pool["detectors"], "problems": pool["problems"]},
        "counts": _counts(registered, others),
    }


def _counts(registered: dict[str, Any], others: dict[str, Any]) -> dict[str, Any]:
    gaps: dict[str, int] = {}
    for entry in registered.values():
        for gap in entry["gaps"]:
            gaps[gap] = gaps.get(gap, 0) + 1
    roles: dict[str, int] = {}
    for entry in others.values():
        roles[entry["role"]] = roles.get(entry["role"], 0) + 1
    return {
        "registered": len(registered),
        "gaps": dict(sorted(gaps.items())),
        "other_roles": dict(sorted(roles.items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
