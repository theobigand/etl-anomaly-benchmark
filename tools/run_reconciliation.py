"""Reconcile planned runs, attempts, final outcomes and stored results of a campaign.

Terms (the same in every report): a *planned run* is one configuration of the expanded study spec
(one digest); an *attempt* is one line of an attempt log (a run can be attempted several times,
for example by a resumed or reverse worker); the *final status* of a run is the status of its last
logged attempt; a *stored result* is a result folder with a result file, which can exist for a run
whose last attempt timed out when the subprocess finished late.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import campaign_runner as cr  # noqa: E402


def reconcile(directory: Path, spec: dict[str, Any]) -> dict[str, Any]:
    planned = {cr.config_for(row, spec).digest(): row for row in cr.expand(spec)}
    attempts: dict[str, list[str]] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            attempts.setdefault(entry["digest"], []).append(entry["status"])
    stored = {d for d in planned if (directory / d[:16] / "result.json").is_file()}
    final = {d: attempts[d][-1] for d in planned if d in attempts}
    outside = sorted(set(attempts) - set(planned))
    never_completed = [d for d in planned if d not in stored]
    return {
        "planned_runs": len(planned),
        "attempts": sum(len(v) for v in attempts.values()),
        "attempted_runs": len(final),
        "runs_attempted_more_than_once": sum(len(v) > 1 for v in attempts.values()),
        "attempts_by_status": dict(
            sorted(Counter(s for v in attempts.values() for s in v).items())
        ),
        "final_status": dict(sorted(Counter(final.values()).items())),
        "stored_results": len(stored),
        "stored_results_whose_last_attempt_was_not_completed": sum(
            final.get(d) != "completed" for d in stored
        ),
        "runs_without_stored_result": len(never_completed),
        "runs_without_stored_result_by_last_status": dict(
            sorted(Counter(final.get(d, "not attempted") for d in never_completed).items())
        ),
        "runs_that_timed_out_at_least_once": sum("timeout" in v for v in attempts.values()),
        "runs_retried_after_a_timeout_and_stored": sum(
            "timeout" in attempts.get(d, []) and d in stored for d in planned
        ),
        "attempted_digests_outside_the_plan": len(outside),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", action="append", nargs=3, metavar=("NAME", "RESULTS", "SPEC"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    out = {
        name: reconcile(Path(results), json.loads(Path(spec).read_text()))
        for name, results, spec in args.study or []
    }
    args.output.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
