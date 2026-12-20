"""Event-window unit on real event logs: window definitions, calibration and drift (exploratory).

Registered in ``verification/studies/event_window_real_2026-12-20.md``. Real logs are cut
into windows by six definitions (fixed counts of 200, 500, 1000 and 2000 events; equal time
spans with the same average count as 1000 events; adaptive windows closed at an idle gap, 1000
events on average).
The first 400 windows in time order are kept. Faults of the pilot (partial load, duplicate load,
stale batch, schema drop) are injected into 30 percent of the test windows exactly as in
``event_window_pilot`` and the four pilot detectors are thresholded on the clean validation windows.
The same procedure is repeated with the windows in random order, which removes any trend along the
log. Nothing about the real logs' own faults is read; the real data supply natural variation only.

The run is gated by ``protocol_engine.check_unit_authorization`` for the purpose ``descriptive``
(frozen panel, exposure ledger, authorization record).

    python -m tools.event_window_real_study --views <views dir> --authorization <file> --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import protocol_engine as pe  # noqa: E402

from tools import event_window_pilot as ewp  # noqa: E402

DEFINITIONS = ("count_200", "count_500", "count_1000", "count_2000", "time_1000", "adaptive_1000")
PURPOSE = "descriptive"
MAX_WINDOWS = 400
MIN_WINDOWS = 30
MIN_EVENTS = 20
GROUPS = (
    "4tu_bpic12",
    "4tu_bpic13_incidents",
    "4tu_bpic14",
    "4tu_bpic15_m5",
    "4tu_bpic18",
    "4tu_bpic19",
    "4tu_bpic20_domestic",
    "4tu_bpic20_international",
    "4tu_road_fines",
    "4tu_sepsis",
    "austin_apd_cad",
    "cincinnati_ecc_calls",
    "cincinnati_fire_cad",
)
Detector = str


def load_log(views: Path, group: str) -> pd.DataFrame:
    """Columns case, activity, time (seconds since the first event), resource; sorted by time."""
    raw = pd.read_csv(views / group / "events.csv")
    if "timestamp" in raw:  # dispatch logs: no resource, the event type stands in for it
        raw = raw.rename(columns={"case": "case_id", "timestamp": "time", "type": "resource"})
    stamp = pd.to_datetime(raw["time"], utc=True, errors="coerce", format="mixed")
    log = pd.DataFrame(
        {
            "case": raw["case_id"],
            "activity": raw["activity"],
            "time": (stamp - stamp.min()).dt.total_seconds(),
            "resource": raw["resource"],
        }
    )
    return log.dropna(subset=["time"]).sort_values("time", kind="stable").reset_index(drop=True)


def cut(log: pd.DataFrame, definition: str) -> list[pd.DataFrame]:
    kind, size = definition.split("_")
    size = int(size)
    if kind == "count":
        edges = list(range(0, len(log) - size + 1, size))
        windows = [log.iloc[i : i + size].reset_index(drop=True) for i in edges]
    elif kind == "time":
        span = log["time"].iloc[-1] * size / len(log) if len(log) else 0.0
        index = (log["time"] // span).astype(int) if span > 0 else pd.Series(0, index=log.index)
        windows = [g.reset_index(drop=True) for _, g in log.groupby(index, sort=True)]
    elif kind == "adaptive":
        gaps = np.diff(log["time"].to_numpy(), prepend=log["time"].iloc[0])
        idle = np.quantile(gaps, 0.9)
        windows, start = [], 0
        for i in range(1, len(log)):
            held = i - start
            if (held >= size // 2 and gaps[i] > idle) or held >= 2 * size:
                windows.append(log.iloc[start:i].reset_index(drop=True))
                start = i
    else:
        raise ValueError(definition)
    return windows[:MAX_WINDOWS]


def run(windows: list[pd.DataFrame], seed: int, shuffled: bool) -> dict[str, Any]:
    """The pilot's fault injection, profiling and detection on a list of real windows."""
    rng = np.random.default_rng(seed + 1000)
    if shuffled:
        windows = [windows[i] for i in rng.permutation(len(windows))]
    n = len(windows)
    a, b = int(n * ewp.REFERENCE), int(n * (ewp.REFERENCE + ewp.VALIDATION))
    vocabulary = sorted(set(pd.concat(windows[:a])["activity"].dropna()))
    picks = rng.choice(range(b, n), int(ewp.FAULT_SHARE * (n - b)), replace=False)
    faulted = {
        i: (ewp.MECHANISMS[k % 4], int(rng.integers(3))) for k, i in enumerate(sorted(picks))
    }
    delivered, truth = [], []
    for i, w in enumerate(windows):
        if i in faulted:
            delivered.append(ewp.inject(w, *faulted[i], rng, windows[:i]))
            truth.append(faulted[i])
        else:
            delivered.append(w)
            truth.append(None)
    table = pd.DataFrame([ewp.profile(w, vocabulary) for w in delivered])
    return ewp.detect(
        table, delivered, truth, a, b, ewp.MECHANISMS, ["resource_missing", "activity_missing"]
    )


def study(views: Path, seeds: int, groups: tuple[str, ...] = GROUPS) -> dict[str, Any]:
    rows, skipped = [], []
    for group in groups:
        log = load_log(views, group)
        for definition in DEFINITIONS:
            windows = cut(log, definition)
            smallest = min((len(w) for w in windows), default=0)
            if len(windows) < MIN_WINDOWS or smallest < MIN_EVENTS:
                skipped.append(
                    {
                        "group": group,
                        "definition": definition,
                        "windows": len(windows),
                        "smallest_window": smallest,
                    }
                )
                continue
            for seed in range(seeds):
                for shuffled in (False, True):
                    for detector, cell in run(windows, seed, shuffled).items():
                        rows.append(
                            {
                                "group": group,
                                "definition": definition,
                                "seed": seed,
                                "order": "random" if shuffled else "time",
                                "windows": len(windows),
                                "detector": detector,
                                **cell,
                            }
                        )
    return {"seeds": seeds, "groups": list(groups), "skipped": skipped, "runs": rows}


def summarise(result: dict[str, Any]) -> dict[str, Any]:
    """Median over logs of the per-log mean clean false-alert rate and level-0 recall."""
    table: dict[str, Any] = {}
    frame = pd.DataFrame(result["runs"])
    for (definition, order, detector), part in frame.groupby(["definition", "order", "detector"]):
        per_log = part.groupby("group")["false_alert_rate"].mean()
        entry = {
            "logs": int(len(per_log)),
            "median_false_alert": float(per_log.median()),
            "logs_at_most_0.10": int((per_log <= 0.10).sum()),
        }
        for mech in ewp.MECHANISMS:
            cells = [r[f"{mech}_0"][0] for _, r in part.iterrows() if r[f"{mech}_0"]]
            entry[f"{mech}_level0_recall"] = float(np.mean(cells)) if cells else None
        table[f"{definition}|{order}|{detector}"] = entry
    return table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--groups", nargs="*", default=list(GROUPS))
    args = parser.parse_args()
    pe.check_unit_authorization(args.authorization, "P-SEQ", list(args.groups), purpose=PURPOSE)
    result = study(args.views, args.seeds, tuple(args.groups))
    args.out.write_text(json.dumps(result, indent=1, default=float) + "\n")
    summary = summarise(result)
    args.out.with_name(args.out.stem + "_summary.json").write_text(
        json.dumps(summary, indent=1, sort_keys=True) + "\n"
    )
    print(json.dumps({"runs": len(result["runs"]), "skipped": len(result["skipped"])}))


if __name__ == "__main__":
    main()
