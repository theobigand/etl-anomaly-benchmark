"""Volume monitors on documented Wikimedia page-view losses (issue #521).

Protocol: docs/roadmap/WIKIMEDIA_BATCH_LOSS_PROTOCOL_2026-12-27.md.

    python -m tools.wikimedia_loss_study --cache DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

API = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/aggregate/all-projects/all-access/user/"
    "hourly/{start:%Y%m%d%H}/{end:%Y%m%d%H}"
)
SERIES_START = pd.Timestamp("2015-07-01")
# incident -> (first affected hour, first hour after)
WINDOWS = {
    "kafka_upgrade_1": ("2015-08-03", "2015-08-04"),
    "kafka_upgrade_2": ("2015-08-10", "2015-08-11"),
    "ipsec_enabling": ("2015-12-15 17:00", "2015-12-15 18:00"),
    "firewall_rule": ("2015-12-18 21:00", "2015-12-18 23:00"),
    "kafka_failover": ("2019-04-01 22:00", "2019-04-01 23:00"),
    "cache_host_install": ("2021-06-04", "2022-01-28"),
    "singapore_data_centre": ("2023-01-08 08:00", "2023-01-08 15:00"),
    "silent_log_shipper": ("2025-05-11", "2025-07-24"),
}
AROUND, BASELINE, QUANTILE, FIRST = pd.Timedelta(weeks=8), 4, 0.99, 24


def fetch(start: pd.Timestamp, end: pd.Timestamp, path: Path) -> pd.Series:
    if not path.exists():
        request = urllib.request.Request(
            API.format(start=start, end=end), headers={"User-Agent": "research-script/1.0"}
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(request) as response:
            path.write_bytes(response.read())
        time.sleep(1)
    items = json.loads(path.read_text())["items"]
    index = pd.to_datetime([i["timestamp"] for i in items], format="%Y%m%d%H")
    series = pd.Series([float(i["views"]) for i in items], index=index)
    return series.reindex(pd.date_range(index.min(), index.max(), freq="h"))


def monitors(views: pd.Series) -> dict[str, pd.Series]:
    weeks = pd.concat([views.shift(168 * k) for k in range(1, BASELINE + 1)], axis=1)
    baseline = weeks.median(axis=1).where(weeks.notna().all(axis=1))
    seasonal = np.log(baseline / views.where(views > 0))
    return {"seasonal_deficit": seasonal, "sudden_deficit": seasonal - seasonal.shift(1)}


def measure(score: pd.Series, affected: pd.Series, control: pd.Series) -> dict[str, Any]:
    known = score.notna()
    hit, calm = score[affected & known], score[control & known]
    threshold = float(calm.quantile(QUANTILE))
    flagged = hit > threshold
    first = flagged.iloc[:FIRST]
    delay = int(np.argmax(flagged.to_numpy())) if flagged.any() else None
    truth = np.r_[np.ones(len(hit)), np.zeros(len(calm))]
    return {
        "affected_hours": len(hit),
        "control_hours": len(calm),
        "threshold": round(threshold, 4),
        "flagged_share": round(float(flagged.mean()), 4),
        "finds": bool(flagged.mean() >= 0.5),
        "notices": bool(first.any()),
        "chance_of_noticing": round(1 - QUANTILE ** len(first), 3),
        "delay_hours": delay,
        "auc": round(float(roc_auc_score(truth, np.r_[hit, calm])), 4),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    windows = {n: (pd.Timestamp(a), pd.Timestamp(b)) for n, (a, b) in WINDOWS.items()}
    incidents, files = {}, {}
    for name, (start, end) in windows.items():
        first = max(SERIES_START, start - AROUND - pd.Timedelta(weeks=BASELINE))
        path = args.cache / f"{name}.json"
        views = fetch(first, end + AROUND, path)
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        hours = views.index
        affected = pd.Series((hours >= start) & (hours < end), index=hours)
        near = pd.Series((hours >= start - AROUND) & (hours < end + AROUND), index=hours)
        for a, b in windows.values():
            near &= ~((hours >= a) & (hours < b))
        incidents[name] = {
            arm: measure(score, affected, near) for arm, score in monitors(views).items()
        }
        print(name, {a: (m["flagged_share"], m["notices"]) for a, m in incidents[name].items()})
    table = pd.DataFrame(incidents).T
    summary = {
        arm: {
            "mean_auc": round(float(np.mean([i[arm]["auc"] for i in incidents.values()])), 3),
            "mean_flagged_share": round(
                float(np.mean([i[arm]["flagged_share"] for i in incidents.values()])), 3
            ),
            "found": sum(i[arm]["finds"] for i in incidents.values()),
            "noticed": sum(i[arm]["notices"] for i in incidents.values()),
        }
        for arm in table.columns
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    report = {"incidents": incidents, "summary": summary, "files": files}
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
