"""Read the signals of the synthetic ELT and dbt pipeline back from the real backends (#164).

``e2e_check.sh`` starts MLflow, Prometheus, Loki, Tempo and Alloy and then runs this file. The
pipeline (``research/elt_pipeline.py``) runs in a container of its own with the OpenTelemetry
distribution, writes its JSON log to the volume that Alloy tails and exports its spans to Alloy
over OTLP. Three runs are made and each is read back through the backends' query APIs:

- a successful run: one trace in Tempo with the run and both stage spans, its events in Loki
  found by the pipeline run id, and an MLflow run that carries the same trace id and
  pipeline run id;
- a failed run (dbt cannot be started): exit code 75 (infrastructure), an error span,
  ``run.failed`` in Loki, and an MLflow run that ended FAILED;
- a run while the collector is stopped: telemetry is lost but the pipeline still succeeds.

Metrics: the pipeline exports none today; Prometheus is checked for readiness only and the gap is
printed, not hidden. Standard library only. Synthetic data only.
"""

from __future__ import annotations

import base64
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import orchestration_check as oc

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research")
)
import telemetry_archive as ta  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
COMPOSE = ["docker", "compose", "-f", os.path.join(HERE, "compose.yaml")]
NETWORK = "etl-platform_default"
LOGS = "etl-platform_etl-logs"
IMAGE = "etl-e2e-pipeline"
TEMPO = f"http://127.0.0.1:{os.environ.get('TEMPO_PORT', '53200')}"
LOKI = f"http://127.0.0.1:{os.environ.get('LOKI_PORT', '53100')}"
MLFLOW = f"http://127.0.0.1:{os.environ.get('MLFLOW_PORT', '55000')}"
PROMETHEUS = f"http://127.0.0.1:{os.environ.get('PROMETHEUS_PORT', '59090')}"
GRAFANA = f"http://127.0.0.1:{os.environ.get('GRAFANA_PORT', '53000')}"
SINK_PORT = 59999  # the webhook of platform/config/grafana/provisioning/alerting/alerting.yaml
ALERTS: list[dict] = []
UNREACHABLE = {"POSTGRES_PASSWORD": "unused", "GRAFANA_ADMIN_PASSWORD": "unused"}


def get(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return json.load(response)
    except (urllib.error.URLError, OSError, ValueError):
        return None


def wait_for(description: str, probe, seconds: int = 90):
    for _ in range(seconds // 3):
        found = probe()
        if found:
            return found
        time.sleep(3)
    raise AssertionError(f"not found in time: {description}")


def pipeline(run_id: str, dag_run_id: str, *, dbt: str = "/usr/local/bin/dbt") -> tuple[int, dict]:
    """Run the pipeline container; returns its exit code and the summary it printed."""
    env = {
        "ETL_LOG_DEST": "file",
        "ETL_LOG_FILE": f"/logs/{run_id}.log",
        "ETL_LOG_FORMAT": "json",
        "OTEL_SERVICE_NAME": "etl-elt-pipeline",
        "OTEL_TRACES_EXPORTER": "otlp",
        "OTEL_METRICS_EXPORTER": "otlp",
        "OTEL_METRIC_EXPORT_INTERVAL": "1000",
        "OTEL_LOGS_EXPORTER": "none",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_EXPORTER_OTLP_ENDPOINT": "http://alloy:4318",
        "OTEL_BSP_SCHEDULE_DELAY": "500",
    }
    command = [
        "docker", "run", "--rm", "--memory", "1g", "--network", NETWORK,
        "-v", f"{os.path.dirname(HERE)}:/repo:ro", "-v", f"{LOGS}:/logs",
        *[arg for k, v in env.items() for arg in ("-e", f"{k}={v}")],
        IMAGE, "opentelemetry-instrument", "python", "/repo/research/elt_pipeline.py",
        "--out", "/tmp/out", "--link-db", "/tmp/links.sqlite", "--seed", "3", "--rows", "300",
        "--dbt", dbt, "--mlflow-url", "http://mlflow:5000",
        "--pipeline-run-id", run_id, "--dag-run-id", dag_run_id,
    ]  # fmt: skip
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    try:
        summary = json.loads(done.stdout)
    except ValueError:
        summary = {}
    return done.returncode, summary


def loki_lines(run_id: str) -> list[dict]:
    """Every log line of a pipeline run as JSON, found by the pipeline run id, oldest first."""
    query = f'{{job="etl-pipeline"}} | pipeline_run_id="{run_id}"'
    end = int(time.time() * 1e9)
    url = f"{LOKI}/loki/api/v1/query_range?" + urllib.parse.urlencode(
        {"query": query, "limit": 200, "start": end - int(3600e9), "end": end + int(60e9)}
    )
    found = get(url)
    lines = []
    for stream in (found or {}).get("data", {}).get("result", []):
        lines += [(int(stamp), json.loads(line)) for stamp, line in stream["values"]]
    return [body for _, body in sorted(lines, key=lambda item: item[0])]


def loki_events(run_id: str) -> dict[str, dict]:
    """Events of a run: name -> the last log line of that name."""
    return {body["event"]: body for body in loki_lines(run_id)}


def tempo_spans(trace_id: str) -> list[dict]:
    found = get(f"{TEMPO}/api/traces/{trace_id}")
    spans = []
    for batch in (found or {}).get("batches", []):
        for scope in batch.get("scopeSpans", []):
            spans += scope.get("spans", [])
    return spans


def mlflow_run(run_id: str) -> dict:
    run = get(f"{MLFLOW}/api/2.0/mlflow/runs/get?run_id={run_id}")["run"]
    return {
        "status": run["info"]["status"],
        "tags": {t["key"]: t["value"] for t in run["data"].get("tags", [])},
    }


def prometheus(query: str) -> float | None:
    """The sum of an instant query, or None when the series does not exist (yet)."""
    found = get(f"{PROMETHEUS}/api/v1/query?" + urllib.parse.urlencode({"query": query}))
    result = (found or {}).get("data", {}).get("result", [])
    return sum(float(item["value"][1]) for item in result) if result else None


class Sink(http.server.BaseHTTPRequestHandler):
    """The action of the alert rules: records what Grafana posts to the operations webhook."""

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        ALERTS.append(json.loads(body))
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


def grafana(path: str, body: dict | None = None) -> dict | list | None:
    """A Grafana API call as the admin of this run; None when it fails."""
    login = base64.b64encode(f"admin:{os.environ['GRAFANA_ADMIN_PASSWORD']}".encode()).decode()
    headers = {"Authorization": f"Basic {login}", "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(GRAFANA + path, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response)
    except (urllib.error.URLError, OSError, ValueError):
        return None


def rule_state(title: str) -> str | None:
    found = grafana("/api/prometheus/grafana/api/v1/rules") or {}
    for group in found.get("data", {}).get("groups", []):
        for rule in group["rules"]:
            if rule["name"] == title:
                return rule["state"]
    return None


def grafana_provisioning() -> None:
    sources = {s["uid"]: s["type"] for s in grafana("/api/datasources") or []}
    check(
        sources == {"prometheus": "prometheus", "loki": "loki", "tempo": "tempo"},
        "Grafana provisioned the Prometheus, Loki and Tempo data sources from files",
    )
    for uid in sources:
        health = grafana(f"/api/datasources/uid/{uid}/health")
        check(
            health is not None and health.get("status") == "OK", f"the {uid} data source is healthy"
        )
    found = {d["uid"] for d in grafana("/api/search?type=dash-db") or []}
    check(
        {"pipeline-overview", "pipeline-reliability", "data-observability"} <= found,
        "Grafana provisioned the three dashboards from files",
    )
    check(
        rule_state("Pipeline run failed") in ("inactive", "normal"),
        "the failure alert rule is provisioned and quiet before any failure",
    )


def dashboard_queries() -> None:
    """Run the real queries of the dashboards through Grafana's data source proxy."""
    for uid in ("pipeline-overview", "pipeline-reliability", "data-observability"):
        panels = grafana(f"/api/dashboards/uid/{uid}")["dashboard"]["panels"]
        stats = [p for p in panels if p["type"] == "stat"]
        for panel in stats:
            query = {
                "refId": "A",
                "datasource": panel["datasource"],
                "expr": panel["targets"][0]["expr"],
                "instant": True,
            }
            result = grafana("/api/ds/query", {"queries": [query], "from": "now-1h", "to": "now"})
            frame = ((result or {}).get("results", {}).get("A", {}) or {}).get("frames")
            check(
                bool(frame),
                f"{uid}: the query of '{panel['title']}' returns a frame from the live backend",
            )
    prometheus_query = {
        "refId": "A",
        "datasource": {"type": "prometheus", "uid": "prometheus"},
        "expr": "sum(etl_pipeline_runs_total)",
        "instant": True,
    }
    runs = grafana("/api/ds/query", {"queries": [prometheus_query], "from": "now-1h", "to": "now"})
    values = runs["results"]["A"]["frames"][0]["data"]["values"][1]
    check(
        values[0] >= 2, "the Pipeline Overview 'Runs ended' query sees the runs made by this check"
    )
    lines = grafana(
        "/api/ds/query",
        {"queries": [{"refId": "A", "datasource": {"type": "loki", "uid": "loki"},
                      "expr": '{job="etl-pipeline", event="run.failed"}', "queryType": "range"}],
         "from": "now-1h", "to": "now"},
    )  # fmt: skip
    check(
        bool(lines["results"]["A"]["frames"]),
        "the Reliability log panel finds the run.failed lines in Loki",
    )


STAGE_FAILED = '{job="etl-pipeline"} | pipeline_run_id="e2e-fail" | json | event="stage.failed"'


def grafana_navigation() -> None:
    """From the failing log line to its trace and the failing stage, through Grafana only."""
    sources = {s["uid"]: s for s in grafana("/api/datasources") or []}
    loki_json = grafana("/api/datasources/uid/loki")["jsonData"]
    tempo_json = grafana("/api/datasources/uid/tempo")["jsonData"]
    fields = loki_json.get("derivedFields") or []
    check(
        any(f.get("datasourceUid") == "tempo" and f.get("matcherRegex") for f in fields),
        "Grafana links a Loki log line to its trace in Tempo (a derived field on the trace id)",
    )
    check(
        (tempo_json.get("tracesToLogsV2") or {}).get("datasourceUid") == "loki",
        "Grafana links a Tempo span back to its Loki lines",
    )
    check(set(sources) == {"prometheus", "loki", "tempo"}, "the three data sources are present")
    now = int(time.time() * 1e9)
    found = grafana(
        "/api/ds/query",
        {"queries": [{"refId": "A", "datasource": {"type": "loki", "uid": "loki"},
                      "expr": STAGE_FAILED,
                      "queryType": "range"}],
         "from": str((now - int(3600e9)) // 10**6), "to": str((now + int(60e9)) // 10**6)},
    )  # fmt: skip
    frames = ((found or {}).get("results", {}).get("A", {}) or {}).get("frames") or []
    lines = [json.loads(v) for f in frames for v in f["data"]["values"][2]]
    check(bool(lines), "Grafana's Loki query finds the failing stage event of the failed run")
    stage = lines[0]
    check(stage.get("stage") == "dbt", "the line names the failing stage (dbt)")
    spans = grafana(f"/api/datasources/proxy/uid/tempo/api/traces/{stage['trace_id']}")
    names = {
        s["name"]: s.get("status", {}).get("code")
        for b in (spans or {}).get("batches", [])
        for sc in b.get("scopeSpans", [])
        for s in sc.get("spans", [])
    }
    check(
        names.get("elt_pipeline.dbt") in (2, "STATUS_CODE_ERROR"),
        "through Grafana's Tempo proxy the trace of that line shows the dbt stage span in error",
    )
    search = urllib.request.Request(
        f"{MLFLOW}/api/2.0/mlflow/runs/search",
        data=json.dumps(
            {
                "experiment_ids": [e["experiment_id"] for e in experiments()],
                "filter": f"tags.`etl.trace_id` = '{stage['trace_id']}'",
            }
        ).encode(),
        headers={"Content-Type": "application/json"},
    )  # fmt: skip
    found = json.load(urllib.request.urlopen(search, timeout=10))["runs"]
    tags = found[0]["data"]["tags"] if found else []
    by_key = {t["key"]: t["value"] for t in tags}
    check(
        len(found) == 1 and by_key.get("etl.pipeline_run_id") == "e2e-fail",
        "the trace id of the failing line finds exactly one run record, the failed MLflow run",
    )


def alert_fires() -> None:
    state = wait_for(
        "the failure alert to fire",
        lambda: rule_state("Pipeline run failed") == "firing" or None,
        seconds=120,
    )
    check(bool(state), "the 'Pipeline run failed' alert rule fires after the controlled failure")
    names = wait_for(
        "the webhook to receive the alert",
        lambda: (
            [a["labels"]["alertname"] for body in ALERTS for a in body.get("alerts", [])] or None
        ),
        seconds=120,
    )
    check("Pipeline run failed" in names, "the operations webhook received the alert (the action)")
    sent = ALERTS[-1]["alerts"][0]
    check(
        sent["labels"]["severity"] == "critical"
        and sent["annotations"]["runbook"].startswith("docs/roadmap/RUNBOOKS.md")
        and sent["annotations"]["dashboard"] == "pipeline-reliability",
        "the alert carries its severity, dashboard and runbook",
    )


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"ok: {message}")


OK_RUN: dict = {}


def success() -> None:
    code, summary = pipeline("e2e-ok", "dag-e2e-ok")
    OK_RUN.update(summary)
    check(
        code == 0 and summary.get("trace_id"), "the successful run exits 0 and reports its trace id"
    )
    trace = summary["trace_id"]
    spans = wait_for(
        "the three spans in Tempo", lambda: len(tempo_spans(trace)) >= 3 and tempo_spans(trace)
    )
    names = sorted(span["name"] for span in spans)
    check(
        names == ["elt_pipeline.dbt", "elt_pipeline.elt", "elt_pipeline.run"],
        f"Tempo returns the run and both stage spans of one trace ({', '.join(names)})",
    )
    events = wait_for(
        "the run events in Loki", lambda: "run.completed" in (e := loki_events("e2e-ok")) and e
    )
    check(
        {"run.started", "stage.started", "stage.completed", "run.completed"} <= set(events),
        "Loki returns the lifecycle events found by the pipeline run id",
    )
    check(
        all(e["trace_id"] == trace and e["dag_run_id"] == "dag-e2e-ok" for e in events.values()),
        "every logged event carries the trace id and the DAG run id",
    )
    run = mlflow_run(summary["mlflow_run_id"])
    check(
        run["status"] == "FINISHED" and run["tags"]["etl.trace_id"] == trace
        and run["tags"]["etl.pipeline_run_id"] == "e2e-ok",
        "the MLflow run is FINISHED and carries the same trace id and pipeline run id",
    )  # fmt: skip


def archive_telemetry() -> None:
    """Archive the logs, trace and metrics of the successful run; use them without the services."""
    import tempfile

    now = time.time()
    window = (now - 3600, now)
    query = '{job="etl-pipeline"} | pipeline_run_id="e2e-ok"'
    sources = [
        ta.loki(LOKI, query, int(window[0] * 1e9), int((window[1] + 60) * 1e9)),
        ta.tempo(TEMPO, [OK_RUN["trace_id"]]),
        ta.prometheus(PROMETHEUS, "etl_pipeline_runs_total", window[0], window[1], 15),
    ]
    target = os.path.join(tempfile.mkdtemp(), "archive")
    manifest = ta.archive(sources, target, window)
    rows = {name: entry["rows"] for name, entry in manifest["sources"].items()}
    check(all(rows.values()), f"the archive holds logs, spans and samples of the run ({rows})")
    check(
        ta.verify(target) == [],
        "the archive verifies from its files alone (digests, counts, schemas)",
    )
    check(
        all(
            e["drops"] == 0 and not e["sampling"]["truncated"] for e in manifest["sources"].values()
        ),
        "nothing was dropped or truncated and no ground truth entered the archive",
    )
    events = {r["line"] for r in ta.load(target, "loki")}
    check(
        any('"run.completed"' in line for line in events),
        "the archived log lines show the completed run offline",
    )
    export_dataset(target)
    shutil.rmtree(os.path.dirname(target), ignore_errors=True)


def export_dataset(target: str) -> None:
    """Export the archived run as a per-run table and read it back with the standard library."""
    import csv

    import operational_features as of

    events = [
        {**json.loads(r["line"]), "timestamp": r["timestamp"]} for r in ta.load(target, "loki")
    ]
    rows = of.snapshot(events, max(e["timestamp"] for e in events))
    path = os.path.join(os.path.dirname(target), "runs.csv")
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with open(path, newline="") as handle:
        read = list(csv.DictReader(handle))
    mine = [r for r in read if r["run_key"] == "dag-e2e-ok"]
    check(
        len(mine) == 1 and mine[0]["attempts"] == "1" and mine[0]["failures"] == "0",
        "the archived run exports as one analytical row (one attempt, no failure), without the services",
    )
    check(
        mine[0]["available_at_ns"] <= mine[0]["decision_ns"] and mine[0]["open"] == "False",
        "the exported row carries its availability time and says the run is closed",
    )


def success_metrics() -> None:
    runs = wait_for(
        "the success counter in Prometheus",
        lambda: prometheus('sum(etl_pipeline_runs_total{outcome="success"})'),
    )
    check(runs >= 1, "Prometheus counts the successful pipeline run")
    rows = wait_for("processed rows", lambda: prometheus("sum(etl_rows_processed_total)"))
    check(rows == 300, "Prometheus holds the 300 rows the ELT stage processed")
    stages = wait_for(
        "stage durations", lambda: prometheus("sum(etl_stage_duration_seconds_count)")
    )
    check(stages == 2, "Prometheus holds one duration observation for each of the two stages")
    nodes = wait_for("dbt nodes", lambda: prometheus("sum(etl_dbt_nodes_total)"))
    check(nodes >= 9, "Prometheus counts the dbt nodes by status")
    timed = wait_for(
        "dbt node durations",
        lambda: prometheus('sum(etl_dbt_node_duration_seconds_count{resource_type="test"})'),
    )
    check(timed >= 8, "Prometheus holds the execution time dbt reported for each of its tests")
    measured = wait_for(
        "the data observability histograms",
        lambda: prometheus('sum({__name__=~"etl_data_schema_drift.*_count"})'),
    )
    check(measured >= 1, "Prometheus holds the schema drift reading of the raw stage")
    drift = prometheus('sum({__name__=~"etl_data_schema_drift.*_sum"})')
    check(drift == 0, "the clean synthetic stage matches its declared schema (a measured zero)")
    check(
        prometheus('sum({__name__=~"etl_data_rows.*_count"})') >= 1,
        "Prometheus holds the data observability row count of the raw stage",
    )


def failure() -> None:
    code, summary = pipeline("e2e-fail", "dag-e2e-fail", dbt="/nonexistent/dbt")
    check(code == 75, "a run whose dbt cannot start exits 75 (infrastructure failure)")
    events = wait_for(
        "run.failed in Loki", lambda: "run.failed" in (e := loki_events("e2e-fail")) and e
    )
    failed = events["run.failed"]
    check(
        (failed["failure_class"], failed["transient"]) == ("infrastructure", False),
        "Loki shows run.failed with its failure class and that it is not transient",
    )
    trace = failed["trace_id"]
    spans = wait_for("the error span in Tempo", lambda: tempo_spans(trace))
    errors = [s for s in spans if s.get("status", {}).get("code") in (2, "STATUS_CODE_ERROR")]
    check(bool(errors), "Tempo shows the failed stage with an error status")
    search = urllib.request.Request(
        f"{MLFLOW}/api/2.0/mlflow/runs/search",
        data=json.dumps(
            {
                "experiment_ids": [e["experiment_id"] for e in experiments()],
                "filter": "tags.`etl.pipeline_run_id` = 'e2e-fail'",
            }
        ).encode(),
        headers={"Content-Type": "application/json"},
    )  # fmt: skip
    found = json.load(urllib.request.urlopen(search, timeout=10))["runs"]
    check(len(found) == 1 and found[0]["info"]["status"] == "FAILED", "the MLflow run ended FAILED")
    failed = wait_for(
        "the failure counter in Prometheus",
        lambda: prometheus(
            'sum(etl_pipeline_runs_total{outcome="failure",failure_class="infrastructure"})'
        ),
    )
    check(failed == 1, "Prometheus counts the failed run under its failure class")
    check(
        prometheus('sum(etl_pipeline_runs_total{outcome="success"})') == 1,
        "the failed run did not add a success",
    )


def experiments() -> list[dict]:
    request = urllib.request.Request(
        f"{MLFLOW}/api/2.0/mlflow/experiments/search",
        data=json.dumps({"max_results": 50}).encode(),
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(request, timeout=10))["experiments"]


def mlflow_statuses(pipeline_run_id: str) -> list[str]:
    request = urllib.request.Request(
        f"{MLFLOW}/api/2.0/mlflow/runs/search",
        data=json.dumps(
            {
                "experiment_ids": [e["experiment_id"] for e in experiments()],
                "filter": f"tags.`etl.pipeline_run_id` = '{pipeline_run_id}'",
                "order_by": ["attributes.start_time ASC"],
            }
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    runs = json.load(urllib.request.urlopen(request, timeout=10)).get("runs", [])
    return [run["info"]["status"] for run in runs]


def dag_run(jwt: str, mode: str) -> tuple[str, str, dict[str, dict]]:
    """Trigger the pipeline DAG in a mode; return its run id, final state and task instances."""
    run = oc.call(
        "POST", "/api/v2/dags/elt_pipeline/dagRuns", jwt,
        {"logical_date": None, "conf": {"dbt_mode": mode}},
    )  # fmt: skip
    run_id = run["dag_run_id"]
    state = "queued"
    for _ in range(150):
        state = oc.call("GET", f"/api/v2/dags/elt_pipeline/dagRuns/{run_id}", jwt)["state"]
        if state in ("success", "failed"):
            break
        time.sleep(3)
    instances = oc.call("GET", f"/api/v2/dags/elt_pipeline/dagRuns/{run_id}/taskInstances", jwt)
    tasks = {t["task_id"]: t for t in instances["task_instances"]}
    if mode == "real" and state != "success":
        for name, task in tasks.items():
            print(
                f"diagnostic: {name} is {task['state']} after {task['try_number']} attempt(s)",
                file=sys.stderr,
            )
            attempt = task["try_number"] or 1
            path = f"/api/v2/dags/elt_pipeline/dagRuns/{run_id}/taskInstances/{name}/logs/{attempt}"
            if task["state"] == "failed":
                content = oc.call("GET", path + "?full_content=true", jwt)["content"]
                text = "\n".join(
                    i.get("event", "") if isinstance(i, dict) else str(i) for i in content
                )
                print(text[-3000:], file=sys.stderr)
    return run_id, state, tasks


def airflow() -> None:
    jwt = oc.token()
    oc.call("PATCH", "/api/v2/dags/elt_pipeline", jwt, {"is_paused": False})
    wait_for("the DAG in Airflow", lambda: get_dag(jwt))
    before = prometheus('sum(etl_pipeline_runs_total{outcome="success"})') or 0

    run_id, state, tasks = dag_run(jwt, "real")
    pipeline_run = "elt-" + re.sub(r"[^A-Za-z0-9._+=-]", "-", run_id)
    check(
        state == "success" and {t["state"] for t in tasks.values()} == {"success"},
        "Airflow ran the pipeline DAG: both tasks succeeded in order and the DAG run succeeded",
    )
    check(tasks["run_pipeline"]["try_number"] == 1, "the pipeline task needed one attempt")
    events = wait_for(
        "Airflow events in Loki", lambda: "run.completed" in (e := loki_events(pipeline_run)) and e
    )
    check(
        all(e["dag_run_id"] == run_id for e in events.values()),
        "every event of the run carries the DAG run id Airflow exported (adopted, not passed)",
    )
    trace = events["run.completed"]["trace_id"]
    check(
        len(
            wait_for(
                "the Airflow trace in Tempo",
                lambda: len(tempo_spans(trace)) >= 3 and tempo_spans(trace),
            )
        )
        == 3,
        "Tempo holds the three spans of the Airflow-run pipeline under the logged trace id",
    )
    check(
        mlflow_statuses(pipeline_run) == ["FINISHED"],
        "MLflow has exactly one run for the pipeline run and it is FINISHED",
    )
    grown = wait_for(
        "the success counter after the Airflow run",
        lambda: (
            (prometheus('sum(etl_pipeline_runs_total{outcome="success"})') or 0) > before or None
        ),
    )
    check(bool(grown), "Prometheus counts the Airflow-run pipeline as one more success")

    run_id, state, tasks = dag_run(jwt, "flaky")
    pipeline_run = "elt-" + re.sub(r"[^A-Za-z0-9._+=-]", "-", run_id)
    check(
        state == "success" and tasks["run_pipeline"]["try_number"] == 2,
        "a task that fails once is retried by Airflow and the DAG run recovers (attempt 2)",
    )
    wait_for("the retry in Loki", lambda: "run.completed" in loki_events(pipeline_run) or None)
    names = [line["event"] for line in loki_lines(pipeline_run) if line["event"].startswith("run.")]
    check(
        names == ["run.started", "run.failed", "run.started", "run.completed"],
        f"Loki shows the failed attempt and the recovery in order ({', '.join(names)})",
    )
    check(
        mlflow_statuses(pipeline_run) == ["FAILED", "FINISHED"],
        "MLflow keeps one FAILED and one FINISHED run: no misleading duplicate success",
    )

    run_id, state, tasks = dag_run(jwt, "missing")
    pipeline_run = "elt-" + re.sub(r"[^A-Za-z0-9._+=-]", "-", run_id)
    check(
        state == "failed" and tasks["run_pipeline"]["state"] == "failed"
        and tasks["check_artifacts"]["state"] == "upstream_failed"
        and tasks["run_pipeline"]["try_number"] == 2,
        "a permanent failure exhausts the retry, fails the task and the DAG run, skips the check",
    )  # fmt: skip
    wait_for(
        "both failures in Loki",
        lambda: (
            len([x for x in loki_lines(pipeline_run) if x["event"] == "run.failed"]) == 2 or None
        ),
    )
    check(
        {x["failure_class"] for x in loki_lines(pipeline_run) if x["event"] == "run.failed"}
        == {"infrastructure"},
        "Loki classifies both failed attempts as infrastructure",
    )
    check(mlflow_statuses(pipeline_run) == ["FAILED", "FAILED"], "MLflow ends both attempts FAILED")


def get_dag(jwt: str) -> bool:
    try:
        return bool(oc.call("GET", "/api/v2/dags/elt_pipeline", jwt))
    except (urllib.error.URLError, OSError):
        return False


def airflow_native_metrics() -> None:
    """Airflow's own metrics (not the pipeline's) are in Prometheus after the DAG runs."""
    names = wait_for(
        "Airflow's native metrics in Prometheus",
        lambda: (
            [
                n
                for n in (get(f"{PROMETHEUS}/api/v1/label/__name__/values") or {}).get("data", [])
                if n.startswith("airflow_")
            ]
            or None
        ),
        seconds=120,
    )
    print("airflow metrics:", ", ".join(sorted(names)))
    wanted = {"scheduler": "heartbeat", "task instance": "ti_", "DAG run": "dagrun"}
    for what, part in wanted.items():
        check(any(part in n for n in names), f"Prometheus holds Airflow's native {what} metrics")


def otel_env(service: str) -> list[str]:
    values = {
        "OTEL_SERVICE_NAME": service,
        "OTEL_TRACES_EXPORTER": "otlp",
        "OTEL_METRICS_EXPORTER": "otlp",
        "OTEL_LOGS_EXPORTER": "none",
        "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
        "OTEL_EXPORTER_OTLP_ENDPOINT": "http://alloy:4318",
        "OTEL_METRIC_EXPORT_INTERVAL": "1000",
        "OTEL_BSP_SCHEDULE_DELAY": "500",
    }
    return [arg for k, v in values.items() for arg in ("-e", f"{k}={v}")]


COMPONENTS = """
import obs_events, obs_logging, obs_redaction, obs_tracing, os
from pathlib import Path
import elt_duckdb, ge_validation, pg_relational
obs_logging.configure(); obs_events.attach(); obs_redaction.attach()
with obs_events.bind(pipeline_run_id="e2e-components"), obs_tracing.span("components.run"):
    elt_duckdb.run_elt(Path("/tmp/out"), 1, 300)
    ge_validation.validate_stage(Path("/tmp/out"), fail=False)
    pg_relational.experiment(os.environ["PG_DSN"], 1, 5)
"""


def components() -> None:
    """GE and PostgreSQL in the pipeline image, Spark in its own: spans, events, metrics."""
    dsn = f"postgresql://etl:{os.environ['POSTGRES_PASSWORD']}@postgres:5432/etl"
    subprocess.run(
        ["docker", "run", "--rm", "--memory", "1g", "--network", NETWORK,
         "-v", f"{os.path.dirname(HERE)}:/repo:ro", "-v", f"{LOGS}:/logs",
         "-e", "PYTHONPATH=/repo/research", "-e", "ETL_LOG_DEST=file",
         "-e", "ETL_LOG_FILE=/logs/e2e-components.log", "-e", "ETL_LOG_FORMAT=json",
         "-e", f"PG_DSN={dsn}", *otel_env("etl-components"),
         IMAGE, "opentelemetry-instrument", "python", "-c", COMPONENTS],
        check=True, capture_output=True,
    )  # fmt: skip
    events = wait_for(
        "the component events in Loki",
        lambda: (
            {e["stage"] for e in loki_lines("e2e-components") if "stage" in e}
            >= {"pg_load", "pg_integrity"}
            and loki_lines("e2e-components")
        ),
    )
    stages = {e["stage"] for e in events if "stage" in e}
    check(
        {"pg_load", "pg_integrity"} <= stages and any(s.startswith("ge.") for s in stages),
        "Loki holds the stage events of the GX contract and of the PostgreSQL experiment",
    )
    failed = [e for e in events if e.get("event") == "stage.failed"]
    check(not failed, "no expectation of the clean synthetic stage failed")
    trace = wait_for(
        "the component trace",
        lambda: next((e["trace_id"] for e in events if e.get("trace_id")), None),
    )
    names = {
        s["name"]
        for s in wait_for(
            "component spans in Tempo", lambda: len(tempo_spans(trace)) >= 4 and tempo_spans(trace)
        )
    }
    check(
        {
            "components.run",
            "ge_validation.validate",
            "pg_relational.experiment",
            "pg_relational.load",
        }
        <= names,
        "Tempo holds the GX and PostgreSQL spans in one trace",
    )
    passed = wait_for(
        "the expectation counter",
        lambda: prometheus('sum(etl_dq_expectations_total{outcome="passed"})'),
    )
    check(passed >= 5, "Prometheus counts the passed expectations by type and outcome")
    rejected = wait_for(
        "the PostgreSQL rows", lambda: prometheus('sum(etl_pg_rows_total{outcome="rejected"})')
    )
    check(rejected == 2, "Prometheus counts the two rows the foreign key rejected")
    check(
        prometheus('sum(etl_pg_integrity_total{outcome="key_refused"})') == 1,
        "Prometheus counts the integrity experiment whose key refused the orphans",
    )

    import tempfile

    data = tempfile.mkdtemp()
    os.chmod(data, 0o777)
    subprocess.run(
        ["docker", "run", "--rm", "--memory", "1g", "-v", f"{REPO}:/repo:ro", "-v", f"{data}:/data",
         IMAGE, "python", "/repo/research/elt_duckdb.py", "--out", "/data/elt", "--rows", "300"],
        check=True, capture_output=True,
    )  # fmt: skip
    subprocess.run(
        ["docker", "run", "--rm", "--memory", "2g", "--network", NETWORK,
         "-v", f"{REPO}:/repo:ro", "-v", f"{data}:/data", "-v", f"{LOGS}:/logs",
         "-e", "ETL_LOG_DEST=file", "-e", "ETL_LOG_FILE=/logs/e2e-spark.log",
         "-e", "ETL_LOG_FORMAT=json", "-e", "ETL_CORR_PIPELINE_RUN_ID=e2e-spark",
         *otel_env("etl-spark"),
         "etl-spark-otel", "sh", "-c",
         "cd /repo/research && opentelemetry-instrument python spark_elt.py "
         "--elt-out /data/elt --out /data/out"],
        check=True, capture_output=True,
    )  # fmt: skip
    runs = wait_for(
        "the Spark run counter", lambda: prometheus('sum(etl_spark_runs_total{outcome="success"})')
    )
    check(runs == 1, "Prometheus counts the Spark run")
    traceql = urllib.parse.urlencode({"q": '{ resource.service.name = "etl-spark" }', "limit": 20})
    found = wait_for(
        "the Spark trace in Tempo",
        lambda: (get(f"{TEMPO}/api/search?{traceql}") or {}).get("traces") or None,
    )
    check(bool(found), "Tempo holds the Spark span under its own service name")
    spark_events = wait_for(
        "the Spark events in Loki",
        lambda: [e for e in loki_lines("e2e-spark") if e.get("event") == "stage.completed"] or None,
    )
    check(
        spark_events[0]["stage"] == "spark_mart"
        and spark_events[0]["trace_id"] in {t["traceID"] for t in found},
        "the Spark event in Loki carries the trace id of the Spark trace in Tempo",
    )
    rows = prometheus('sum(etl_rows_processed_total{stage="spark"})')
    check(rows is not None and rows >= 4, "Prometheus holds the rows the Spark mart produced")
    shutil.rmtree(data, ignore_errors=True)


def outage() -> None:
    subprocess.run([*COMPOSE, "--profile", "observability", "stop", "alloy"], check=True,
                   capture_output=True, env={**os.environ, **UNREACHABLE})  # fmt: skip
    code, summary = pipeline("e2e-outage", "dag-e2e-outage")
    check(
        code == 0 and summary.get("elt_run_id"),
        "with the collector stopped the pipeline still succeeds",
    )


def main() -> int:
    with urllib.request.urlopen(f"{PROMETHEUS}/-/ready", timeout=10) as ready:
        check(ready.status == 200, "Prometheus is ready")
    subprocess.run(
        ["docker", "run", "--rm", "--user", "0", "-v", f"{LOGS}:/logs", IMAGE]
        + ["chmod", "1777", "/logs"],
        check=True,
        capture_output=True,
    )  # fmt: skip
    server = http.server.ThreadingHTTPServer(("127.0.0.1", SINK_PORT), Sink)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    wait_for("Grafana", lambda: grafana("/api/health") or None)
    if os.environ.get("E2E_ONLY") == "components":  # iterate on one scenario against the live stack
        components()
        print("PASS (components only)")
        return 0
    grafana_provisioning()
    success()
    success_metrics()
    archive_telemetry()
    failure()
    grafana_navigation()
    dashboard_queries()
    alert_fires()
    airflow()
    airflow_native_metrics()
    components()
    outage()
    print("NOTE: Spark's metrics sink and a PostgreSQL exporter are not configured")
    print("PASS: traces, logs and the MLflow run are retrievable and correlated")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
