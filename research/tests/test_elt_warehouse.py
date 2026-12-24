"""The warehouse loader and its report (#341): exact rows from small inputs."""

import gzip
import hashlib
import json
import sys
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import elt_warehouse as w  # noqa: E402
import elt_warehouse_report as report  # noqa: E402
import report_lineage  # noqa: E402
import scenario as sc  # noqa: E402


def write(root, name, value):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value))
    return path


def entry(cluster, **status):
    return {"cluster": cluster, "stages": {s: {"status": status.get(s, "no")} for s in w.STAGES}}


@pytest.fixture
def root(tmp_path):
    groups = {
        "b": entry("c2", acquired="yes"),
        "a": entry("c1", acquired="yes", executed="partial"),
    }
    write(tmp_path, f"{w.REGISTRY}/utilization_ledger.json", {"groups": groups})
    write(
        tmp_path,
        f"{w.REGISTRY}/exposure_inventory.json",
        {"inventory": {"outcome_exposed_clusters": ["c1"]}},
    )
    return tmp_path


def test_a_stage_is_reached_only_when_the_ledger_says_yes(root):
    assert list(w.ledger_rows(root)) == [
        ["a", "c1", "acquired", True, True],
        ["a", "c1", "structurally_compatible", False, True],
        ["a", "c1", "executable", False, True],
        ["a", "c1", "executed", False, True],
        ["b", "c2", "acquired", True, False],
        ["b", "c2", "structurally_compatible", False, False],
        ["b", "c2", "executable", False, False],
        ["b", "c2", "executed", False, False],
    ]


def test_study_arms_are_copied_with_the_hash_of_their_report(tmp_path):
    analysis = {"n": 3, "curators": 2, "mean": 0.5, "median": 0.4, "t_ci95": [0.1, 0.9]}
    arms = {"z": {"analysis": {"mean": 0.25}}, "a": {"analysis": analysis}, "no": {"analysis": {}}}
    name = "verification/evidence/study-1/analysis/report.json"
    path = write(tmp_path, name, {"arms": {**arms, "odd": 3}})
    write(tmp_path, "verification/evidence/study-1/analysis/other.json", [1])
    write(tmp_path, "verification/evidence/study-1/analysis/no_arms.json", {"arms": []})
    tail = [name, hashlib.sha256(path.read_bytes()).hexdigest()]
    assert list(w.study_rows(tmp_path)) == [
        ["study-1", "report.json", "a", 3, 2, 0.5, 0.4, 0.1, 0.9, *tail],
        ["study-1", "report.json", "z", None, None, 0.25, None, None, None, *tail],
    ]


def test_the_scenario_is_loaded_as_delivered(tmp_path):
    data = sc.generate(3, 40)
    tables = w.scenario_tables(data)
    rows = {name: found for name, (_, found) in tables.items()}
    assert len(rows["raw_scn_orders"]) == 40 and len(rows["raw_scn_products"]) == 50
    first = rows["raw_scn_orders"][0]
    placed = next(e for e in data["events"] if e["type"] == "order_placed")
    assert first == [
        placed["event_id"],
        placed["order_id"],
        placed["customer_id"],
        placed["event_time"],
    ]
    line = placed["lines"][0]
    assert rows["raw_scn_lines"][0] == [
        placed["event_id"],
        placed["order_id"],
        line["line_no"],
        line["sku"],
        line["qty"],
        line["unit_price_cents"],
    ]
    assert {r[2] for r in rows["raw_scn_status"]} == {"paid", "cancelled"}
    assert rows["raw_scn_shipments"] == [list(r) for r in data["shipments"]]
    assert rows["raw_scn_expected_revenue"] == sc.expected(data)["daily_revenue"]


def test_loading_again_replaces_snapshots_and_keeps_job_records(root, capsys):
    record = dict.fromkeys(w.CATALOG_COLUMNS)
    record.update(dataset_id="d", kind="pool_table", disposition="x", protected_reserve=True)
    catalog = write(root, "catalog.jsonl", json.dumps(record) + "\n")
    kpis = write(
        root,
        "kpis.json",
        {
            "b": {"status": "not_available"},
            "a": {"status": "computed", "numerator": 1, "denominator": 2, "source": "s"},
        },
    )
    ledger = write(root, "n.jsonl", json.dumps({"id": "j", "status": "ok", "attempt": 1}) + "\n")
    con = duckdb.connect()
    data = sc.generate(0, 5)
    first = w.load(con, catalog, kpis, data, [ledger], root, root)
    again = w.load(con, catalog, kpis, data, [ledger], root, root)
    assert (first["raw_catalog"], first["raw_group_stage"], first["raw_kpi"]) == (1, 8, 2)
    assert first["job_attempt"] == 1 and again["job_attempt"] == 0
    assert con.execute("select * from raw_catalog").fetchall() == [
        tuple(record[c] for c in w.CATALOG_COLUMNS)
    ]
    assert con.execute("select * from raw_kpi order by name").fetchall() == [
        ("a", "computed", 1.0, 2.0, "s"),
        ("b", "not_available", None, None, None),
    ]
    assert con.execute("select count(*) from raw_scn_orders").fetchone() == (5,)


def test_the_report_shows_each_mart_and_a_published_number_is_traced(tmp_path, capsys):
    db = tmp_path / "w.duckdb"
    con = duckdb.connect(str(db))
    con.execute(
        "create table mart_job_reliability as select '<b>' as batch, 1 as jobs_succeeded, "
        "2 as jobs, 0 as jobs_retried, 0 as deferrals, 2 as attempts"
    )
    con.execute(
        "create table mart_failure_episode (batch varchar, failure_class varchar, "
        "failed_attempts int, batch_attempts int, jobs_affected int, jobs_recovered int)"
    )
    con.execute(
        "create table mart_corpus_coverage as select 'k' as kpi, 1 numerator, 2 denominator"
    )
    con.execute(
        "create table mart_corpus_disposition as select 'a' as kind, 'b' as disposition, "
        "'c' as exposure, 4 as datasets"
    )
    con.execute("create table mart_scn_quarantine as select 'bad' as reason")
    con.execute(
        "create table fct_study_estimate as select 's' as study, 'r' as report, 'a' as arm, "
        "3 as n, 0.1877::double as mean, 'p' as source_path, 'h' as source_sha256"
    )
    con.execute(
        "create table fct_estimate_run as select 'p' as source_path, 'a' as arm, * from "
        "(values ('d2', 'original', 'r1'), ('d1', 'original', 'r2'), ('d1', 'original', 'r3')) "
        "t(directory, run_origin, run)"
    )
    con.close()
    page = tmp_path / "r.html"
    assert report.main(["--db", str(db), "--output", str(page)]) == 0
    text = page.read_text()
    assert "<td>&lt;b&gt;</td><td>1</td><td>2</td>" in text and "<b>" not in text
    for title, evidence, _ in report.SECTIONS:
        assert f"<h2>{title}</h2><p>Evidence class: {evidence}." in text
    assert "<th scope='col'>kpi</th>" in text and "<td>bad</td><td>1</td>" in text
    assert "Failure episodes</h2><p>Evidence class: project operational telemetry. 0 rows." in text
    assert report.main(["--db", str(db), "--trace", "0.188"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {
            "study": "s",
            "report": "r",
            "arm": "a",
            "n": 3,
            "mean": 0.1877,
            "source_path": "p",
            "source_sha256": "h",
            "source_runs": 3,
            "run_directories": "d1;d2",
            "run_origins": "original",
        }
    ]
    assert report.main(["--db", str(db), "--trace", "0.19"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_the_command_loads_the_scenario_it_is_asked_for(root, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(w, "ROOT", root)
    monkeypatch.setattr(w.load, "__defaults__", ((), root, root, None, None, None))
    catalog = write(root, "catalog.jsonl", "")
    kpis = write(root, "kpis.json", {})
    ledger = write(root, "n.jsonl", json.dumps({"id": "j", "status": "ok"}) + "\n")
    db = tmp_path / "deep" / "er" / "w.duckdb"
    command = ["--db", str(db), "--catalog", str(catalog), "--kpis", str(kpis)]
    assert (
        w.main([*command, "--orders", "7", "--seed", "4", "--jobs-root", str(root), str(ledger)])
        == 0
    )
    out = capsys.readouterr().out
    counts = json.loads(out)
    expected = w.scenario_tables(sc.generate(4, 7))
    assert {n: counts[n] for n in expected} == {n: len(rows) for n, (_, rows) in expected.items()}
    assert (counts["raw_catalog"], counts["raw_kpi"], counts["job_attempt"]) == (0, 0, 1)
    assert out.startswith('{\n "job_attempt": 1,')
    con = duckdb.connect(str(db))
    for name, (columns, rows) in expected.items():
        described = con.execute(f"describe {name}").fetchall()
        assert [f"{c[0]} {c[1].lower()}" for c in described] == columns.split(", ")
        assert sorted(con.execute(f"select * from {name}").fetchall()) == sorted(map(tuple, rows))
    con.close()
    assert w.main(command) == 0
    default = w.scenario_tables(sc.generate(0, 10_000))
    assert json.loads(capsys.readouterr().out)["raw_scn_lines"] == len(default["raw_scn_lines"][1])


def test_the_page_is_exactly_the_head_and_one_table_per_section(monkeypatch):
    monkeypatch.setattr(
        report,
        "SECTIONS",
        (("T", "E", "select 1 as a, '&' as b union all select 2, null order by 1"),),
    )
    assert report.render(duckdb.connect()) == (
        "<!doctype html><meta charset='utf-8'><title>Warehouse report</title>"
        "<style>body{font:14px system-ui;margin:2rem;max-width:70rem}"
        "table{border-collapse:collapse}"
        "th,td{border:1px solid #bbb;padding:.25rem .6rem;text-align:left}</style>"
        "<h1>Warehouse report</h1>"
        "<h2>T</h2><p>Evidence class: E. 2 rows.</p>"
        "<table><thead><tr><th scope='col'>a</th><th scope='col'>b</th></tr></thead><tbody>"
        "<tr><td>1</td><td>&amp;</td></tr><tr><td>2</td><td>None</td></tr></tbody></table>\n"
    )


def test_the_report_command_states_its_contract(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "200")
    with pytest.raises(SystemExit):
        report.main(["--help"])
    text = capsys.readouterr().out
    assert (
        "The warehouse's operator report and lineage lookup: a consumer of the marts (#341)."
        in text
    )
    assert "--output OUTPUT  write the HTML report\n" in text
    assert "--trace TRACE    a published mean, to three decimals\n" in text
    for wrong in (["--output", "r"], ["--db", "x"], ["--db", "x", "--trace", "nan?"]):
        with pytest.raises(SystemExit):
            report.main(wrong)
    calls = []
    real = duckdb.connect

    def connect(path, read_only=False):
        calls.append((path, read_only))
        return real()

    monkeypatch.setattr(duckdb, "connect", connect)
    monkeypatch.setattr(report, "render", lambda con: "page")
    assert report.main(["--db", "x.duckdb", "--output", str(tmp_path / "r")]) == 0
    assert calls == [("x.duckdb", True)] and (tmp_path / "r").read_text() == "page"
    monkeypatch.setattr(report, "trace", lambda con, value: [{"value": value}])
    capsys.readouterr()
    assert report.main(["--db", "x.duckdb", "--trace", "1"]) == 0
    assert capsys.readouterr().out == '[\n {\n  "value": 1.0\n }\n]\n'


def test_a_scenario_load_replaces_every_table_or_none():
    con = duckdb.connect()
    first, second = sc.generate(0, 5), sc.generate(1, 9)
    counts = w.load_scenario(con, first)
    assert counts == {n: len(rows) for n, (_, rows) in w.scenario_tables(first).items()}
    calls = []

    def die():
        calls.append(1)
        if len(calls) == 3:
            raise OSError("boom")

    with pytest.raises(OSError, match="boom"):
        w.load_scenario(con, second, die)
    for name, (_, rows) in w.scenario_tables(first).items():
        assert sorted(con.execute(f"select * from {name}").fetchall()) == sorted(map(tuple, rows))
    assert w.load_scenario(con, second)["raw_scn_orders"] == 9


def test_failure_scenario_rows_come_from_the_report(tmp_path):
    entry = dict.fromkeys(("scenario", "recovered", "stable", "retried", "seconds"), 1)
    entry.update(failures=[["a"], ["b"]], recovery_seconds=0.5)
    report = write(tmp_path, "failures.json", {"scenarios": [entry]})
    assert list(w.failure_rows(report)) == [[1, 1, 1, 1, 2, 1, 0.5]]
    assert list(w.failure_rows(None)) == []


def test_the_command_loads_a_failure_report_and_requires_its_inputs(
    root, tmp_path, capsys, monkeypatch
):
    monkeypatch.setattr(w.load, "__defaults__", ((), root, root, None, None, None))
    catalog = write(root, "catalog.jsonl", "")
    kpis = write(root, "kpis.json", {})
    entry = dict(scenario="s", recovered=True, stable=False, retried=True, failures=[[1]])
    entry.update(seconds=1.5, recovery_seconds=None)
    found = write(root, "failures.json", {"scenarios": [entry]})
    db = tmp_path / "w.duckdb"
    command = ["--db", str(db), "--catalog", str(catalog), "--kpis", str(kpis), "--orders", "3"]
    assert w.main([*command, "--failures", str(found)]) == 0
    assert json.loads(capsys.readouterr().out)["raw_scn_failures"] == 1
    con = duckdb.connect(str(db))
    assert con.execute("select * from raw_scn_failures").fetchall() == [
        ("s", True, False, True, 1, 1.5, None)
    ]
    assert [f"{c[0]} {c[1]}" for c in con.execute("describe raw_scn_failures").fetchall()] == [
        "scenario VARCHAR",
        "recovered BOOLEAN",
        "stable BOOLEAN",
        "retried BOOLEAN",
        "failures INTEGER",
        "seconds DOUBLE",
        "recovery_seconds DOUBLE",
    ]
    con.close()
    monkeypatch.setenv("COLUMNS", "200")
    with pytest.raises(SystemExit):
        w.main(["--help"])
    text = capsys.readouterr().out
    assert "Load the raw tables of the research and operational warehouse (#341)." in text
    assert "--failures FAILURES   report of scenario_failures\n" in text
    for name in ("--db", "--catalog", "--kpis"):
        missing = [a for i, a in enumerate(command) if name not in (a, command[i - 1])]
        with pytest.raises(SystemExit):
            w.main(missing)
    assert f"required: {name}" in capsys.readouterr().err


def test_lineage_rows_come_from_the_compressed_indexes(tmp_path):
    folder = tmp_path / "verification/evidence/report_lineage_2026-12-22"
    folder.mkdir(parents=True)
    header = ",".join(w.LINEAGE_COLUMNS)
    values = [f"v{i}" for i in range(len(w.LINEAGE_COLUMNS))]
    text = f"{header}\n{','.join(values)}\n"
    (folder / "lineage.csv.gz").write_bytes(gzip.compress(text.encode()))
    assert list(w.lineage_rows(tmp_path)) == [values]
    assert w.LINEAGE_COLUMNS == report_lineage.FIELDS


def test_the_outputs_of_make_aiops_become_three_tables(tmp_path):
    assert w.aiops_rows(None) == {name: [] for name in w.AIOPS_COLUMNS}
    names = [c.split()[0] for c in w.AIOPS_COLUMNS["raw_incident"].split(", ")]
    incident = {name: f"v-{name}" for name in names}
    (tmp_path / "incidents.jsonl").write_text(json.dumps({**incident, "extra": 1}) + "\n")
    quality = {"recall": 0.9, "false_per_1000_healthy_runs": 4.0}
    monitor = {"model": "m", "largest_input_psi": 0.5, "quality": quality}
    (tmp_path / "lifecycle.json").write_text(
        json.dumps({"windows": {"w": {"monitor": monitor, "adaptation": {"action": "kept"}}}})
    )
    method = {"coverage": 0.7, "correct_of_all": 0.6}
    diagnosis = {
        "detection": {"methods": {"cusum": {"primary": {"test": quality}}}},
        "diagnosis": {"test": {"component": {"trees": method}, "type": {"rules": method}}},
        "prediction": {"test": {"15": {"base_rate": 0.1, "trees": {"average_precision": 0.4}}}},
    }
    (tmp_path / "diagnosis.json").write_text(json.dumps(diagnosis))
    assert w.aiops_rows(tmp_path) == {
        "raw_incident": [list(incident.values())],
        "raw_model_window": [["w", "m", 0.5, 0.9, 4.0, "kept"]],
        "raw_aiops_method": [
            ["test", "detection", "cusum", None, None, None, 0.9, 4.0],
            ["test", "component", "trees", 0.7, 0.6, None, None, None],
            ["test", "type", "rules", 0.7, 0.6, None, None, None],
            ["test", "prediction_15", "trees", None, None, 0.4, None, None],
        ],
    }
