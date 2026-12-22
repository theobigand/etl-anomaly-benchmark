from tools import isolated_latency as il


def test_plan_has_one_warm_up_and_three_measured_runs_per_cell():
    runs = il.plan()
    cells = {(r["table"], r["cell"]) for r in runs}
    assert len(cells) == 2 * 2 * 5 and len(runs) == 4 * len(cells)
    assert sum(r["warmup"] for r in runs) == len(cells)


def test_summary_drops_the_warm_up_and_counts_failures():
    measure = {
        "initial_fit_seconds": 1,
        "latency_ms_p50": 2,
        "latency_ms_p99": 3,
        "rows_per_second": 4,
        "peak_memory_mb": 5,
    }
    base = {"table": "ibm", "cell": "stream:knn", "unstable": False, "measurement": measure}
    warm = base | {"status": "ok", "warmup": True, "measurement": measure | {"latency_ms_p50": 99}}
    rows = il.summarise(
        [
            warm,
            base | {"status": "ok", "warmup": False},
            base | {"status": "failed", "warmup": False},
        ]
    )
    assert rows[0]["repetitions"] == 1 and rows[0]["failed"] == 1
    assert rows[0]["latency_ms_p50"] == 2
