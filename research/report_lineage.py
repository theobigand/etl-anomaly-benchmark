"""Which stored runs each published arm estimate aggregates (#341).

Study reports name no run. This index is derived from the evidence ledger and the artifact store,
both read only, and leaves every report untouched. A report is indexed only if the selection
reproduces its completed-run count and, for every arm, exactly the clusters it lists; otherwise the
command fails. Metrics are not recomputed.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any, NamedTuple

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]

import pilot_analysis as pa  # noqa: E402

ROOT = HERE.parent
EVIDENCE = "verification/evidence"
LEDGER = "evidence_ledger_2026-12-23/ledger.csv.gz"
_E1 = "exploratory-e1-2026-12-04"
_E2 = "exploratory-e2-structural-2026-12-04"
_E5 = "exploratory-e5-non-uci-2026-12-19"
#: The raw runs of the first studies were lost and replayed at their registering commit.
REPLAY, ORIGINAL = "replay_reproduction", "original"


class Study(NamedTuple):
    directories: tuple[str, ...]
    mapping: str
    origin: str
    #: stored completed runs beyond the report's count, with the recorded reason
    extra: int = 0


REPORTS: dict[str, Study] = {
    f"{_E1}/analysis/report.json": Study(
        ("exploratory_e1_2026-12-04",), f"{_E1}/group_cluster_mapping.json", REPLAY
    ),
    f"{_E1}/analysis/report_e1_plus_e1b.json": Study(
        ("exploratory_e1_2026-12-04", "exploratory_e1b_2026-12-04"),
        f"{_E1}/group_cluster_mapping.json",
        REPLAY,
    ),
    # the replay completed four P-NEST runs that had timed out in the original campaign
    f"{_E2}/analysis/report.json": Study(
        ("exploratory_e2_2026-12-04",), f"{_E2}/group_cluster_mapping.json", REPLAY, extra=4
    ),
    f"{_E5}/analysis/campaign_report_best_case.json": Study(
        ("exploratory_e5_2026-12-19",), f"{_E5}/group_cluster_mapping.json", ORIGINAL
    ),
    f"{_E5}/analysis/campaign_report_worst_case.json": Study(
        ("exploratory_e5_2026-12-19",), f"{_E5}/group_cluster_mapping_worst_case.json", ORIGINAL
    ),
}
FIELDS = (
    "report_path",
    "report_sha256",
    "arm",
    "cluster",
    "group_id",
    "detector",
    "directory",
    "run_origin",
    "run",
    "digest",
    "result_sha256",
)


class LineageError(ValueError):
    """The ledger selection does not reproduce what the report says it aggregates."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _arm(run: dict[str, str]) -> str:
    """The report's arm key, "protocol|operator|severity|preprocessing"."""
    return "|".join(
        (run["protocol"], run["operator"], str(float(run["severity"])), run["preprocessing"])
    )


def select(
    report: dict[str, Any],
    runs: Iterable[dict[str, str]],
    cluster_of: dict[str, str],
    extra: int = 0,
) -> list[tuple[str, str, dict[str, str]]]:
    """(arm, cluster, run) for every run a published arm estimate aggregates."""
    runs = list(runs)
    if len(runs) != report["completed_runs"] + extra:
        raise LineageError(
            f"{len(runs)} stored runs, the report aggregates {report['completed_runs']}"
        )
    arms = {name: body for name, body in report["arms"].items() if body.get("analysis")}
    found = []
    for run in runs:
        arm = _arm(run)
        cluster = cluster_of.get(run["group"])
        family = pa.RULE_FAMILY[run["protocol"]] + pa.ML_FAMILY
        if run["detector"] in family and cluster in arms.get(arm, {}).get("differences", {}):
            found.append((arm, cluster, run))
    for arm, body in arms.items():
        got = {cluster for name, cluster, _ in found if name == arm}
        if got != set(body["differences"]):
            raise LineageError(f"{arm}: clusters {sorted(got ^ set(body['differences']))} differ")
    return found


def index(artifacts: Path, root: Path = ROOT) -> list[dict[str, str]]:
    with gzip.open(artifacts / LEDGER, "rt", newline="") as handle:
        ledger = [row for row in csv.DictReader(handle) if row["superseded"] != "True"]
    rows = []
    for name, study in REPORTS.items():
        path = root / EVIDENCE / name
        report = json.loads(path.read_text())
        clusters = json.loads((root / EVIDENCE / study.mapping).read_text())["clusters"]
        runs = [r for r in ledger if r["directory"] in study.directories]
        for arm, cluster, run in select(report, runs, clusters, study.extra):
            rows.append(
                {
                    "report_path": f"{EVIDENCE}/{name}",
                    "report_sha256": _sha256(path),
                    "arm": arm,
                    "cluster": cluster,
                    "group_id": run["group"],
                    "detector": run["detector"],
                    "directory": run["directory"],
                    "run_origin": study.origin,
                    "run": run["run"],
                    "digest": run["digest"],
                    "result_sha256": _sha256(
                        artifacts / run["directory"] / run["run"] / "result.json"
                    ),
                }
            )
    return sorted(rows, key=lambda r: tuple(r[f] for f in FIELDS))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--artifacts", type=Path, required=True, help="durable artifact store")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = index(args.artifacts)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    text = io.StringIO()
    writer = csv.DictWriter(text, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    args.out.write_bytes(gzip.compress(text.getvalue().encode(), mtime=0))
    print(json.dumps({"runs": len(rows), "reports": len(REPORTS)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
