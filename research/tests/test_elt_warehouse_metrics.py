"""Warehouse metrics (#354): exact exposition text, and 503 rather than zeros."""

import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import elt_warehouse_metrics as wm  # noqa: E402

RESULTS = {
    "metadata": {"generated_at": "1970-01-01T00:01:40Z"},
    "results": [{"status": "success"}, {"status": "pass"}, {"status": "success"}],
}


def marts(path):
    con = duckdb.connect(str(path))
    con.execute(
        "create table mart_job_reliability as select 'b\"1' as batch, 3 as jobs,"
        " 2 as jobs_succeeded, 1 as jobs_retried, 4 as attempts, 5 as deferrals"
    )
    con.execute(
        "create table mart_failure_episode as select 'b' as batch, 'timeout' as failure_class,"
        " 6 as failed_attempts"
    )
    con.execute("create table mart_job_recovery as select 'b' as batch, 2.5 as seconds_to_recover")
    con.execute("create table mart_scn_quarantine (reason varchar)")
    con.execute(
        "create table mart_scn_failure as select 'x' as scenario, false as recovered,"
        " null::double as recovery_seconds union all select 'y', true, 0.5"
    )
    con.close()


def test_every_family_names_its_evidence_class_and_keeps_numerators_and_denominators(tmp_path):
    marts(tmp_path / "w.duckdb")
    (tmp_path / "run_results.json").write_text(json.dumps(RESULTS))
    lines = wm.scrape(tmp_path / "w.duckdb", tmp_path).splitlines()
    assert lines[:3] == [
        "# HELP etl_warehouse_batch_jobs Jobs of a job batch",
        "# TYPE etl_warehouse_batch_jobs gauge",
        'etl_warehouse_batch_jobs{batch="b\\"1",evidence_class="project_operational"} 3.0',
    ]
    samples = [line for line in lines if not line.startswith("#")]
    project = 'evidence_class="project_operational"'
    synthetic = 'evidence_class="synthetic operational scenario"'
    assert samples[1:] == [
        f'etl_warehouse_batch_jobs_succeeded{{batch="b\\"1",{project}}} 2.0',
        f'etl_warehouse_batch_jobs_retried{{batch="b\\"1",{project}}} 1.0',
        f'etl_warehouse_batch_attempts{{batch="b\\"1",{project}}} 4.0',
        f'etl_warehouse_batch_deferrals{{batch="b\\"1",{project}}} 5.0',
        f'etl_warehouse_failed_attempts{{batch="b",failure_class="timeout",{project}}} 6.0',
        f'etl_warehouse_recovery_seconds_max{{batch="b",{project}}} 2.5',
        f'etl_warehouse_scenario_recovered{{scenario="x",{synthetic}}} 0.0',
        f'etl_warehouse_scenario_recovered{{scenario="y",{synthetic}}} 1.0',
        f'etl_warehouse_scenario_recovery_seconds{{scenario="y",{synthetic}}} 0.5',
        f'etl_warehouse_dbt_nodes{{status="pass",{project}}} 1.0',
        f'etl_warehouse_dbt_nodes{{status="success",{project}}} 2.0',
        f"etl_warehouse_built_timestamp_seconds{{{project}}} 100.0",
    ]
    assert "# TYPE etl_warehouse_quarantined_events gauge" in lines
    assert wm._label('a\\b"c\nd') == 'a\\\\b\\"c\\nd'


def test_the_server_answers_metrics_and_refuses_to_report_zeros(tmp_path):
    db = tmp_path / "w.duckdb"
    marts(db)
    httpd = wm.server(db, tmp_path, "127.0.0.1", 0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        for path, code, reason in (
            ("/metrics", 503, "FileNotFoundError"),
            ("/other", 404, "Not Found"),
        ):
            with pytest.raises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(url + path, timeout=5)
            assert (caught.value.code, caught.value.reason) == (code, reason)
        (tmp_path / "run_results.json").write_text(json.dumps(RESULTS))
        with urllib.request.urlopen(url + "/metrics", timeout=5) as answer:
            assert answer.headers["Content-Type"] == "text/plain; version=0.0.4"
            assert answer.read().decode() == wm.scrape(db, tmp_path)
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_the_command_serves_on_the_loopback_until_interrupted(tmp_path, monkeypatch, capsys):
    served = []

    class Fake:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            served.append("closed")

        def serve_forever(self):
            raise KeyboardInterrupt

    monkeypatch.setattr(wm, "server", lambda *args: served.append(args) or Fake())
    assert wm.main(["--db", "w", "--target", "t"]) == 0
    assert wm.main(["--db", "w", "--target", "t", "--host", "h", "--port", "7"]) == 0
    assert served == [
        (Path("w"), Path("t"), "127.0.0.1", 9108),
        "closed",
        (Path("w"), Path("t"), "h", 7),
        "closed",
    ]
    monkeypatch.setenv("COLUMNS", "200")
    with pytest.raises(SystemExit):
        wm.main(["--help"])
    text = capsys.readouterr().out
    assert "Publish the warehouse's operational marts as Prometheus metrics" in text
    assert "--target TARGET  dbt target directory\n" in text
    for missing in (["--db", "w"], ["--target", "t"]):
        with pytest.raises(SystemExit):
            wm.main(missing)
