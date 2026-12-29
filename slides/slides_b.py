"""Slides 17 to 36: platform, evidence, verification, executor, status, limitations, conclusion."""
from kit import *
from slides_c import table
import math


def build(deck, d):
    R, F = d.R, d.F
    n_g = R["groups_acquired"]
    A2 = F["aiops_v2"]
    FUS, FT = A2["fusion_domain_recall"], A2["fusion_test"]
    RE = A2["reassessment"]

    # ---------------------------------------------------------------- section platform
    body = ('<div class="abs" style="left:80px;top:150px;font:700 300px/.9 var(--head);letter-spacing:-.04em">03</div>'
            '<div class="abs" style="left:80px;top:540px;width:1350px"><div style="font:700 78px/1.03 var(--head)">The platform and the evidence that exists</div>'
            '<div class="lead" style="margin-top:26px">One architecture around the benchmark, then each piece of evidence with its scope.</div></div>')
    deck.add("sec3", "sun", "Part three", None, body, ["Third part: the platform around the benchmark. I show the architecture first, then each piece of evidence with its scope. All platform evidence is on synthetic fixtures."], layout="section", kicker="Part three", status=False)

    # ---------------------------------------------------------------- architecture layers
    lay = [("Data engineering", "ETL and ELT", ["DuckDB ELT", "Spark", "dbt", "PostgreSQL", "contract checks"], "data"),
           ("Orchestration", "scheduled, retried runs", ["Airflow DAG", "retry policy", "run state"], "fault"),
           ("MLOps", "fit, score, lineage", ["protocol engine", "unit executor", "MLflow (pipeline runs)"], "ok"),
           ("Observability", "logs, traces, metrics", ["OpenTelemetry", "Loki", "Tempo", "Prometheus", "Grafana"], "alt"),
           ("AIOps", "incidents, fusion", ["incident correlation", "multimodal fusion", "root cause"], "data"),
           ("Analytics", "KPIs, dashboards", ["KPI catalog", "dashboards"], "fg")]
    sv = ""
    for i, (nm, sub, comps, role) in enumerate(lay):
        y = i * 90
        fillc = {"data": "#ffcf33", "fault": "#ff6f4f", "ok": "#46dcae", "alt": "#c9a0ff", "fg": "#ffffff"}[role]
        band = f'<rect x="0" y="{y}" width="1600" height="86" fill="{fillc}"/>' + shape(["c", "t", "s", "h", "d", "c"][i], 110, y + 46, 20, "bg") if False else f'<rect x="0" y="{y}" width="1600" height="86" fill="{fillc}"/>'
        band += T(80, y + 40, nm, 34, "t-ink", w=700, extra='style="fill:#0d0f3a"') + T(80, y + 70, sub, 22, "tx", extra='style="fill:#0d0f3a"')
        cx = 520
        for c in comps:
            w = 22 + len(c) * 12.5
            band += f'<rect x="{cx}" y="{y+19}" width="{w:.0f}" height="48" rx="24" fill="#0d0f3a"/><text x="{cx+w/2:.0f}" y="{y+50}" font-size="22" text-anchor="middle" class="tx" style="fill:#fff">{esc(c)}</text>'
            cx += w + 14
        sv += G(band, i + 1, "left" if i % 2 == 0 else "right")
    body = svg(1600, 540, sv, "Six architecture layers from data engineering to analytics", 0, 230)
    body += D('<span class="tag" style="font-size:20px;color:var(--mut)">Platform path on synthetic data: engineering behaviour, not detection quality.</span>', 6, "fade", style="position:absolute;left:80px;top:790px")
    deck.add("arch", "ink", "Integrated architecture", "One data path through six layers", body, [
        "This is the engineering platform built around the benchmark: one data path through six layers. Its data path runs on synthetic operational data on one machine; the protocol engine and unit executor listed under MLOps belong to the benchmark. Its evidence is an end-to-end run with injected failures and recovery, so it supports claims about engineering behaviour, not about detection quality.",
        "[step 1] Data engineering: ELT in DuckDB, Spark, dbt and PostgreSQL, with contract checks.",
        "[step 2] Orchestration: an Airflow DAG with retries and recorded run state.",
        "[step 3] MLOps: the protocol engine and the unit executor, which fit and score detectors, and MLflow, which records the runs of the synthetic pipeline and links them to their output digests.",
        "[step 4] Observability: OpenTelemetry signals from the code, collected into Loki for logs, Tempo for traces, Prometheus for metrics and Grafana for dashboards.",
        "[step 5] AIOps: correlating signals into incidents, fusing modalities and proposing a root cause.",
        "[step 6] Analytics: a KPI catalog and dashboards. All components are free software running on one laptop in containers, so the whole platform is reproducible without paid services. Grafana, Loki and Tempo are AGPL, used unmodified for academic purposes; any hosted or redistributed use would need a licence review.",
    ], steps=6, frames=(3,), layout="layer bands")

    # ---------------------------------------------------------------- data flow animation
    nodes = {
        "src": (80, 480, 170, 84, "Source", "synthetic orders", "fg"),
        "ing": (300, 480, 170, 84, "Ingest", "snapshot, digest", "data"),
        "val": (520, 480, 190, 84, "Validate", "Great Expectations", "alt"),
        "etl_t": (790, 330, 190, 84, "Transform", "Spark", "data"),
        "etl_l": (1030, 330, 190, 84, "Write", "Parquet mart", "ok"),
        "elt_l": (790, 630, 190, 84, "Load raw", "DuckDB", "ok"),
        "elt_t": (1030, 630, 190, 84, "Transform", "dbt models", "data"),
        "gate": (1290, 480, 200, 84, "Quality gate", "detector guard", "fault"),
    }
    sv = ""
    sv += G(f'<rect x="60" y="210" width="1460" height="56" rx="28" class="k s-mut dash" style="stroke-width:3"/>' + T(790, 247, "Orchestrator: schedule, retry, record run state", 26, "", "middle"), 1, "fade")
    for k, (x, y, w, h, t, sub, role) in nodes.items():
        stp = {"src": 1, "ing": 1, "val": 2, "etl_t": 3, "etl_l": 3, "elt_l": 3, "elt_t": 3, "gate": 5}[k]
        sv += G(pill(x, y, w, h, t, role, 24, sub=sub, fill=(role != "fg")), stp, "rise")
    conn = [(250, 522, 300, 522, 1), (470, 522, 520, 522, 1), (710, 506, 790, 372, 2), (710, 538, 790, 672, 2), (980, 372, 1030, 372, 3), (980, 672, 1030, 672, 3), (1220, 672, 1290, 538, 4)]
    for x1, y1, x2, y2, st in conn:
        sv += G(arrow(x1, y1, x2, y2, "fg", 4), st, "draw", extra='pathLength="1"')
    sv += G(T(1005, 466, "ETL: transform, then write", 22, "tx m", "middle") + T(884, 766, "ELT: load, then transform in the warehouse", 22, "tx m", "middle"), 3, "fade")
    tokA = G(f'<g class="tr" {tr({1: (165, 454), 2: (615, 454), 3: (885, 304), 4: (1125, 304)})}><circle r="20" class="f-fg" style="stroke:var(--bg);stroke-width:4"/></g>', 1, "pop", u=6)
    tokB = G(f'<g class="tr" {tr({3: (885, 604), 4: (1125, 604), 5: (1262, 542)})}><rect x="-17" y="-17" width="34" height="34" class="f-alt" style="stroke:var(--bg);stroke-width:4"/></g>', 3, "fade", u=6)
    bad = G(f'<g class="tr" {tr({6: (600, 400), 7: (1262, 522)})}>' + shape("d", 0, 0, 22, "fault") + cross(0, 0, 9, "bg", 4) + '</g>', 6, "pop")
    stop = G(T(1520, 424, "refused,", 26, "t-fault", "end") + T(1520, 456, "alert recorded", 26, "t-fault", "end"), 7, "rise")
    sv += tokA + tokB + bad + stop
    body = svg(1600, 800, sv, "A batch moves from source through ingestion, validation, ETL and ELT lanes to a quality gate under an orchestrator", 0, 20)
    deck.add("dataflow", "blue", "Data engineering", "A dataset moves from ingestion to a quality gate", body, [
        "Here is what happens to one dataset, as it moves through the data-engineering layers. The orchestrator on top schedules the run, retries failed tasks and records state.",
        "[step 1] A source table is snapshotted and its digest recorded at ingestion.",
        "[step 2] Validation checks expectations on the ingested batch.",
        "[step 3] The path forks. ETL transforms first, in Spark, and writes the mart to Parquet; this job runs in its own container and its mart is checked against the DuckDB one. ELT loads the raw data into DuckDB first and transforms inside the warehouse with dbt models. Both are in the platform because the choice changes where a fault can enter.",
        "[step 4] Both lanes write their output.",
        "[step 5] The pipeline lane arrives at the quality gate, which is where the detector guard sits.",
        "[step 6] A faulty batch arrives in a later run; the clean batches have landed.",
        "[step 7] The guard refuses it, and the refusal is recorded as telemetry. In the live run, the guard refused a non-synthetic input to a detector drill, which is the behaviour I want from it.",
    ], steps=7, frames=(3, 5), layout="flow animation")

    # ---------------------------------------------------------------- observability collection
    sv = ""
    stg = ["ingest", "validate", "transform", "load"]
    for i, s_ in enumerate(stg):
        sv += G(pill(0, 20 + i * 100, 190, 72, s_, "fg", 26, fill=False), 1, "left", d=i * 60)
    sv += G(T(95, 430, "one run id on", 22, "tx", "middle") + T(95, 458, "every signal", 22, "tx", "middle"), 1, "fade")
    sig = [("Logs", "data", "solid", 130, 0), ("Traces", "alt", "dash", 230, 1), ("Metrics", "ok", "dot", 330, 2)]
    for nm, role, st, y0, i in sig:
        dsh = {"solid": "", "dash": "stroke-dasharray:14 9", "dot": "stroke-dasharray:3 12"}[st]
        sv += G(f'<path d="M190 {y0} C 330 {y0}, 330 {200+i*50}, 480 {200+i*50}" class="k s-{role}" style="stroke-width:5;{dsh}"/>', 2 + i, "fade")
    sv += G(f'<rect x="480" y="150" width="190" height="250" rx="16" class="k s-fg f-none"/>' + T(575, 270, "Collector", 28, "", "middle") + T(575, 304, "Alloy", 22, "tx m", "middle"), 2, "rise")
    st_ = [("Loki", "logs", "data", 80), ("Tempo", "traces", "alt", 230), ("Prometheus", "metrics", "ok", 380)]
    for i, (nm, what, role, y0) in enumerate(st_):
        sv += G(pill(780, y0 - 40, 230, 84, nm, role, 28, sub=what), 2 + i, "rise")
        sv += G(arrow(670, 200 + i * 50, 780, y0 + 2, role, 4), 2 + i, "draw", extra='pathLength="1"')
        sv += G(arrow(1010, y0 + 2, 1120, 275, "fg", 4), 5, "draw", extra='pathLength="1"')
    sv += G(f'<rect x="1120" y="130" width="320" height="290" rx="16" class="f-panel"/>' + T(1280, 200, "Grafana", 36, "", "middle") +
            TL(1280, 252, ["one dashboard", "log to trace to metric", "alert with runbook"], 23, 32, "tx", "middle"), 5, "rise")
    sv += G(T(0, 530, "Line style carries identity as well as colour: solid logs, dashed traces, dotted metrics.", 24, "tx m"), 5, "fade")
    body = svg(1440, 560, sv, "Pipeline stages emit logs, traces and metrics through a collector into Loki, Tempo and Prometheus, read in Grafana", 80, 240)
    deck.add("collect", "ink", "Observability", "Every stage emits logs, traces and metrics", body, [
        "How telemetry is collected. Each pipeline stage emits structured logs, spans and metrics through OpenTelemetry, and every signal carries the pipeline run id.",
        "[step 1] The four stages of a run.",
        "[step 2] Logs flow through the collector into Loki. They are the readable story of what happened.",
        "[step 3] Traces go to Tempo. A span tree shows which stage called which and where an error occurred.",
        "[step 4] Metrics go to Prometheus: runs, stage durations, failures, schema drift and freshness.",
        "[step 5] Grafana reads all three stores. Because the run id and trace id are shared, a log line links to its trace, and an alert carries a runbook and a dashboard link.",
    ], steps=5, frames=(3,), layout="signal flow")

    # ---------------------------------------------------------------- incident investigation
    sv = ""
    stg = ["ingest", "validate", "transform", "detector guard", "load"]
    xs = [0, 290, 580, 870, 1160]
    sv += G(T(0, 20, "Pipeline run, stage by stage", 24, "tag m"), 1, "fade")
    for i, s_ in enumerate(stg):
        sv += G(pill(xs[i], 40, 250, 84, s_, "ok", 25), 1, "rise", d=i * 50, u=(2 if i >= 3 else None))
        if i == 3:
            sv += G(pill(xs[i], 40, 250, 84, s_, "fault", 25), 2, "pop")
        if i == 4:
            sv += G(pill(xs[i], 40, 250, 84, "load skipped", "fg", 25, fill=False), 2, "pop")
        if i < 4:
            sv += G(arrow(xs[i] + 252, 82, xs[i + 1] - 4, 82, "fg", 4), 1, "fade")
    sv += G(T(1440, 164, "failure starts at the guard and propagates downstream", 24, "t-fault", "end"), 2, "rise")
    sv += G(shape("t", 30, 232, 26, "data") + T(30, 242, "!", 30, "t-ink", "middle", extra='style="fill:#0d0f3a"') + T(80, 232, "Alert fires", 32) + T(80, 266, "Pipeline run failed; webhook with runbook and dashboard link", 24, "tx m"), 3, "left")
    ev = [("Log line", "stage.failed, failure_class data_quality, stage detector_guard", "data", 330),
          ("Trace", "span with error status, same trace id", "alt", 396),
          ("Metric", "failure counter moves, same run", "ok", 462)]
    for nm, tx_, role, y in ev:
        sv += G(shape("s" if role == "data" else ("t" if role == "alt" else "c"), 30, y, 14, role) + T(70, y + 8, nm, 28, "t-" + role) + T(240, y + 8, tx_, 24, "tx"), 4, "left", d=(y - 330) // 2)
    sv += G(f'<path d="M-6 306V490" class="k s-fault" style="stroke-width:6"/>' + T(1150, 380, "same run id", 28, "t-fault") + T(1150, 418, "same trace id", 28, "t-fault"), 4, "rise")
    sv += G(f'<rect x="0" y="510" width="1440" height="80" rx="14" class="f-panel"/>' + TW(24, 562, "Root cause: the detector guard refused a non-synthetic input. One click from alert to trace.", 28, 100), 5, "rise")
    body = svg(1440, 620, sv, "Failure at the detector guard propagates; alert, log, trace and metric correlate by run id; root cause is read from the span", 80, 236)
    deck.add("incident", "blue", "Observability", "From an alert to the failing stage in a few clicks", body, [
        "An incident investigation, step by step, taken from the live run. It is on a synthetic fixture.",
        "[step 1] A normal run: five stages in a chain.",
        "[step 2] A fault enters at the detector guard. That stage fails and the next one is skipped. Failure propagates along the data path.",
        "[step 3] An alert fires in Grafana: pipeline run failed, with a webhook payload carrying a runbook and a dashboard link.",
        "[step 4] Three signals correlate through the same run id and trace id: a structured log line naming the failure class and the stage, an error span in Tempo, and a failure counter in Prometheus.",
        "[step 5] The root cause is readable in seconds: in this drill, the guard refused a non-synthetic input. This shows the observability path works on a fixture. It says nothing about detection quality on real data.",
    ], steps=5, frames=(2, 4), layout="incident animation")

    # ---------------------------------------------------------------- e2e steps
    titles = ["Orchestrated run", "Ingestion and validation", "Multi-backend load", "Controlled faults", "Logs to Loki", "Traces to Tempo", "Metrics to Prometheus", "Alert in Grafana", "Cross-signal navigation", "Recovery and idempotency", "Offline archive"]
    grp = [1, 1, 1, 2, 2, 2, 2, 3, 3, 4, 4]
    sv = ""
    for i in range(11):
        r, c = divmod(i, 4)
        x, y = c * 360, r * 170
        foc = i == 3
        ls = wrap(titles[i], 17)
        node = (f'<rect x="{x}" y="{y}" width="330" height="140" rx="14" class="k s-{"fault" if foc else "fg"} f-none" style="stroke-width:{5 if foc else 3}"/>' +
                T(x + 20, y + 56, f"{i+1:02d}", 40, "t-fault" if foc else "t-data") + TL(x + 100, y + 48, ls, 24, 30) + rect(x + 290, y + 100, 24, 24, "ok"))
        sv += G(node, grp[i], "rise", d=(i % 4) * 60)
    sv += G(TW(0, 526, f"{F['observability']['alerts_received']} alert received. The recovery run exited cleanly after the outage. The schema drift counter moved as expected.", 26, 86, w=600), 4, "rise")
    sv += G(T(0, 600, "Filled green square: step ran and was verified with artifacts. Synthetic fixture only.", 22, "tx m"), 1, "fade")
    body = svg(1440, 620, sv, "Eleven verified steps of the live observability demonstration", 80, 236)
    deck.add("e2e", "paper", "Evidence: observability", f"{F['observability']['e2e_steps_verified']} verified steps, from a run to an archive", body, [
        "This is the first platform question as a runbook. Eleven steps, each checked by the end-to-end report. All of it runs on a synthetic fixture.",
        "[step 1] An orchestrated run with a flaky retry and a permanent failure; ingestion and validation; loading through DuckDB, dbt, Spark and PostgreSQL.",
        "[step 2] Controlled fault injection, where the platform is made to fail on purpose: a missing dbt model, a flaky retry, a schema drift with stale freshness, and a detector guard refusal. Then logs in Loki, traces in Tempo and metrics in Prometheus.",
        "[step 3] An operational alert in Grafana, and navigation from log to trace to MLflow.",
        "[step 4] Recovery after a collector outage with idempotent loads, and an offline archive that can be read back. One alert was received, the recovery run exited cleanly, and the schema drift counter moved as expected. The platform can observe a failing pipeline; this is not a claim about how often real pipelines fail.",
    ], steps=4, layout="step grid")

    # ---------------------------------------------------------------- screenshot
    body = ('<div class="abs" style="left:80px;top:230px;width:760px;height:475px;overflow:hidden;border:3px solid var(--line)"><img src="assets/grafana_pipeline_reliability_alerting.png" alt="Grafana reliability dashboard from the end-to-end run" style="width:760px;display:block"></div>'
            + D('<div style="width:700px;height:475px;overflow:hidden;border:4px solid var(--data)"><img src="assets/grafana_pipeline_reliability_alerting.png" alt="Enlarged crop of the bottom-left log panel" style="width:2250px;margin-left:-64px;margin-top:-876px;display:block"></div>', 2, "right", style="position:absolute;left:860px;top:230px")
            + D('<div class="txt" style="font-size:24px;width:1440px">Left: the reliability dashboard from the run. Right: the same pixels enlarged, a log record with failure class <b>data quality</b>, stage <b>detector guard</b>, a run id and a trace id.</div>', 1, "fade", style="position:absolute;left:80px;top:730px")
            + D('<div class="txt mut" style="font-size:22px;width:1440px">Captured 2026-11-29 with headless Chromium, Grafana 13.3.2. Synthetic fixture; the scientific freeze was active.</div>', 3, "fade", style="position:absolute;left:80px;top:810px"))
    deck.add("grafana", "paper", "Evidence: observability", "A failed detector guard, read from the log line", body, [
        "A real render from the live platform, captured by headless Chromium on the 29th of November. It is the reliability dashboard from the end-to-end run.",
        "[step 1] Counters for failed runs and failed stage attempts, two time series, and at the bottom a structured log record.",
        "[step 2] The enlarged crop is the same pixels magnified, not a separate capture. The record names the failure class, the stage, a pipeline run id and a trace id. In Grafana you can click from this log line into the matching trace in Tempo. That linkage is what the telemetry question asks about.",
        "[step 3] Scope matters. The fixture is synthetic and the guard refused a non-synthetic input. The screenshot proves the observability path works end to end on the fixture; it says nothing about detection quality on real data.",
    ], steps=3, layout="screenshot")

    # ---------------------------------------------------------------- recovery
    sv = ""
    sv += T(0, 20, "Orchestration: task retry", 26, "tag m")
    sv += G(pill(0, 44, 200, 76, "attempt 1", "fault", 24, sub="FAILED"), 1, "rise") + G(arrow(204, 82, 280, 82, "fg", 4), 2, "draw", extra='pathLength="1"') + \
          G(pill(284, 44, 200, 76, "retry", "data", 24, sub="backoff"), 2, "rise") + G(arrow(488, 82, 564, 82, "fg", 4), 3, "draw", extra='pathLength="1"') + \
          G(pill(568, 44, 200, 76, "attempt 2", "ok", 24, sub="FINISHED"), 3, "rise")
    sv += T(0, 190, "Telemetry: collector outage", 26, "tag m")
    sv += '<path d="M0 270H1440" class="k2 s-mut" style="stroke-width:2"/>'
    sv += G('<path d="M0 270H520" class="k s-ok" style="stroke-width:7"/>', 1, "draw", extra='pathLength="1"')
    sv += G('<path d="M520 270H820" class="k s-fault dash" style="stroke-width:7"/>' + T(670, 244, "collector down", 24, "t-fault", "middle"), 2, "rise")
    sv += G('<path d="M820 270H1440" class="k s-ok" style="stroke-width:7"/>' + T(1130, 244, "restart, backlog flushed", 24, "t-ok", "middle"), 3, "draw", extra='pathLength="1"')
    sv += G("".join(shape("c", 540 + i * 50, 312, 9, "fault", hollow=True) for i in range(6)), 2, "pop", u=3) + G("".join(shape("c", 540 + i * 50, 312, 9, "ok") for i in range(6)), 3, "pop")
    sv += G(T(540, 358, "signals buffered, then delivered", 22, "tx m"), 3, "fade")
    sv += T(0, 400, "Load: idempotent and atomic", 26, "tag m")
    sv += G(pill(0, 424, 220, 76, "run 1", "data", 24, sub="load batch"), 1, "rise") + G('<rect x="300" y="424" width="320" height="76" rx="14" class="k s-fg f-none"/>' + T(460, 472, "table: N rows", 28, "", "middle"), 1, "rise")
    sv += G(pill(0, 512, 220, 76, "run 2", "alt", 24, sub="same batch again"), 3, "rise") + G(arrow(224, 550, 296, 498, "fg", 4), 3, "draw", extra='pathLength="1"')
    sv += G(T(660, 476, "still N rows", 34, "t-ok") + T(660, 512, "no duplicates after the rerun", 24, "tx"), 3, "rise")
    body = svg(1440, 640, sv, "Retry from FAILED to FINISHED; collector outage with backlog; idempotent reload keeps the row count", 80, 232)
    deck.add("recovery", "ink", "Evidence: observability", "Retry, outage and rerun stay consistent", body, [
        "Step ten of the live run is recovery, and I want to show it on its own because it is where platforms usually disappoint.",
        "[step 1] A task fails on its first attempt, a flaky task by design, and the telemetry line is healthy up to that point. A batch is loaded once.",
        "[step 2] The orchestrator retries. Meanwhile the collector goes down, and the signals queue up.",
        "[step 3] The retry finishes. The collector restarts and the backlog is delivered, so the gap closes. Loading the same batch again leaves the same row count, because DuckDB and PostgreSQL loads are atomic and idempotent.",
        "All of this is a synthetic fixture run; it shows the mechanisms work, not how often they are needed.",
    ], steps=3, frames=(2,), layout="three timelines")

    # ---------------------------------------------------------------- incident correlation
    a1 = F["aiops_v1"]
    sv = ""
    import random
    rr = random.Random(9)
    pts = [(rr.random() * 620, rr.random() * 340) for _ in range(46)]
    sv += G("".join(shape("c", x + 10, y + 30, 8, "fg", hollow=True) for x, y in pts) + T(0, 400, "log errors: many lines, no incident yet", 24, "tx m"), 1, "rise")
    sv += G(arrow(660, 200, 780, 200, "fg", 5) + T(720, 170, "group by", 22, "tx m", "middle") + T(720, 240, "run and time", 22, "tx m", "middle"), 2, "draw", extra='pathLength="1"')
    inc = a1["incidents_total"]
    cov = a1["incidents_covered"]
    cells_ = ""
    for i in range(inc):
        c, r = i % 7, i // 7
        x, y = 830 + c * 84, 60 + r * 100
        if i < cov:
            cells_ += shape("d", x + 30, y + 30, 22, "fault") + cross(x + 30, y + 30, 8, "bg", 4)
        else:
            cells_ += shape("d", x + 30, y + 30, 22, "fault", hollow=True)
    sv += G(cells_ + T(830, 330, f"{cov} of {inc} injected incidents covered", 28), 3, "pop")
    sv += G(T(830, 372, "hollow: not covered", 22, "tx m"), 3, "fade")
    sv += G(T(0, 520, f"Root-cause precision {a1['root_cause_precision']:.2f} over diagnosed incidents; coverage {a1['root_cause_coverage']:.2f}.", 30) +
            T(0, 560, "A log error is not an independent incident. Counts come from a seeded synthetic collection, every fault kind twice.", 24, "tx m"), 4, "rise")
    body = svg(1440, 620, sv, f"Many log errors grouped into {inc} incidents of which {cov} are covered", 80, 250)
    deck.add("correlation", "paper", "Evidence: AIOps, synthetic data", "Correlation groups log errors into incidents", body, [
        "Incident correlation, on the seeded synthetic scenario collection of the platform. It is a documented small collection, not real operations.",
        "[step 1] A pipeline under fault produces many log errors. A log error is not an independent incident.",
        "[step 2] Correlation groups the signals by run and time.",
        f"[step 3] The collection injects {inc} incidents, every fault kind twice. {cov} are covered, and two are not. I show the two uncovered ones as hollow.",
        f"[step 4] Root-cause precision is {a1['root_cause_precision']:.2f} over the incidents that were diagnosed, and the coverage is {a1['root_cause_coverage']:.2f}. The two numbers are always read together: a high precision with low coverage would hide the incidents that were skipped.",
    ], steps=4, layout="cluster animation")

    # ---------------------------------------------------------------- failure prediction
    po = RE["pre_onset_prediction"]
    sv = ""
    sv += T(0, 20, "Progressive degradation", 26, "tag m") + '<path d="M0 230H640" class="k2 s-mut" style="stroke-width:2"/>'
    sv += G('<path d="M0 200 C 100 196, 200 190, 270 170 S 390 120, 450 80 S 540 40, 600 30" class="k s-data" style="stroke-width:6"/>', 1, "draw", extra='pathLength="1"')
    sv += G('<path d="M0 150H640" class="k2 s-fault dash" style="stroke-width:3"/>' + T(0, 136, "warning level", 22, "t-fault"), 1, "fade")
    sv += G(shape("t", 340, 150, 15, "fault") + T(230, 112, "early warning", 24, "t-fault", "middle"), 2, "pop")
    sv += G('<path d="M600 0V240" class="k s-fg" style="stroke-width:4"/>' + T(600, 262, "onset", 24, "", "middle"), 2, "rise")
    sv += T(0, 330, "Sudden fault", 26, "tag m") + '<path d="M0 520H640" class="k2 s-mut" style="stroke-width:2"/>'
    sv += G('<path d="M0 480H590 L600 350" class="k s-data" style="stroke-width:6"/><path d="M600 290V540" class="k s-fg" style="stroke-width:4"/>' + T(600, 562, "onset", 24, "", "middle") + T(250, 440, "no designed precursor", 24, "tx m", "middle"), 3, "rise")
    nums = G(T(780, 70, f"{po['progressive_degradation_recall']:.2f}", 90, "t-ok") + T(780, 116, "recall, progressive degradation", 24, "tx"), 2, "rise") + \
           G(T(780, 260, f"{po['sudden_fault_recall']:.2f}", 90, "t-fault") + T(780, 306, "recall, sudden fault", 24, "tx"), 3, "rise") + \
           G(T(780, 420, f"AUPRC {po['test_auprc']:.2f}   F1 {po['test_f1_at_10pct_val_fpr']:.2f}", 30) + T(780, 456, "F1 at 10% validation false-positive rate", 22, "tx m") + T(780, 496, f"benign runs flagged: {po['normal_benign_fpr']:.2f}", 24, "tx") +
             TW(780, 540, "Pre-onset prediction is scored separately from detection after onset.", 22, 52, "tx m"), 4, "rise")
    body = svg(1440, 640, sv + nums, "Recall before onset is low for progressive degradation and lower for sudden faults", 80, 236)
    deck.add("preonset", "blue", "Evidence: AIOps, synthetic data", "Early warning was limited for both kinds of fault", body, [
        "Failure prediction, on the synthetic AIOps corpus. It is exploratory.",
        "[step 1] A progressive degradation: a signal drifts upward towards a failure.",
        f"[step 2] The warning level is crossed before the onset, so a warning is raised early. Recall for this kind of fault is {po['progressive_degradation_recall']:.2f}.",
        f"[step 3] A sudden fault has no designed precursor. Recall here is {po['sudden_fault_recall']:.2f}. Most faults of both kinds were not flagged before onset.",
        f"[step 4] Overall on the test split: AUPRC {po['test_auprc']:.2f} and F1 {po['test_f1_at_10pct_val_fpr']:.2f} at ten percent validation false-positive rate; benign runs are flagged at {po['normal_benign_fpr']:.2f}. Prediction before onset is scored separately from detection after onset so the two cannot flatter each other.",
    ], steps=4, frames=(2, 4), layout="timeline animation")

    # ---------------------------------------------------------------- fusion
    sigs = [("data_only", "Data only"), ("logs_only", "Logs only"), ("metrics_traces", "Metrics and traces"), ("all_telemetry", "All telemetry"), ("hybrid", "Hybrid")]
    doms = [("silent_data_quality", "Silent data quality"), ("infra_ops", "Infrastructure"), ("transform_relational", "Transform"), ("complex_multi_stage", "Multi-stage")]
    sv = ""
    for ci, (_, dn) in enumerate(doms):
        sv += T(360 + ci * 190, 30, dn, 20, "tx m", "middle")
    sv += T(1180, 30, "false alerts / 100", 20, "tx m")
    for ri, (k, nm) in enumerate(sigs):
        y = 86 + ri * 96
        row = T(0, y + 10, nm, 28, "t-data" if k == "hybrid" else "")
        for ci, (dk, _) in enumerate(doms):
            v = FUS[k][dk]
            x = 360 + ci * 190
            r_ = 12 + 33 * math.sqrt(v)
            if round(v + 1e-9, 2) < .15:
                row += shape("c", x, y, 22, "fault", hollow=True) + cross(x, y, 9, "fault", 4)
            else:
                row += shape("c", x, y, r_, "data" if k == "hybrid" else "alt") + T(x, y + 8, f"{v:.2f}", 22, "t-ink", "middle", extra='style="fill:#0d0f3a"')
        row += T(1180, y + 10, f"{FT[k]['false_alert_burden_per_100']:.1f}", 34, "t-fault" if FT[k]["false_alert_burden_per_100"] > 50 else "")
        sv += G(row, ri + 1, "rise")
    sv += G(T(0, 580, "Cross: recall below 0.15. 5% validation false-positive target; hybrid 56% on test. Always alert: recall 1.00, 100 false/100.", 22, "tx m"), 1, "fade")
    body = svg(1440, 680, sv, "Recall by signal configuration and fault domain on synthetic episodes, with false alerts per hundred", 80, 236)
    deck.add("fusion", "ink", "Evidence: AIOps, synthetic data", "On synthetic episodes, no single signal source covers every fault domain", body, [
        f"Multimodal fusion, the exploratory AIOps evaluation. The corpus is synthetic: {A2['episodes_total']} episodes, split {A2['episodes']['train']} train, {A2['episodes']['val']} validation, {A2['episodes']['test']} test, with a leakage audit. The evidence file labels it exploratory synthetic.",
        f"[step 1] Data-only signals catch silent data-quality faults completely but almost none of the infrastructure faults, {FUS['data_only']['infra_ops']:.2f}.",
        f"[step 2] Logs alone cover the infrastructure and transform domains well and silent data faults only partly, {FUS['logs_only']['silent_data_quality']:.2f}.",
        "[step 3] Metrics and traces catch infrastructure faults but score zero on silent data faults, and they raise no false alerts.",
        f"[step 4] All telemetry without data signals still reaches only {FUS['all_telemetry']['silent_data_quality']:.2f} on silent data quality.",
        f"[step 5] The hybrid configuration reaches full recall in every domain. A policy that always alerts also reaches full recall, so read this against the price in the last column: {FT['hybrid']['false_alert_burden_per_100']:.1f} false alerts per hundred, against {FT['data_only']['false_alert_burden_per_100']:.1f} for data-only. Because the corpus is synthetic, this shows the machinery can fuse modalities. It does not predict performance on real pipelines.",
    ], steps=5, layout="bubble matrix")

    # ---------------------------------------------------------------- nlp + abstention
    seen, unseen, allw = A2["nlp_seen_macro_f1"], A2["nlp_unseen_macro_f1"], A2["nlp_word_logreg_macro_f1"]
    sv = ""
    sv += T(0, 20, "Text classifier on log templates (macro-F1)", 26, "tag m")
    for i, (lab, v, role, st) in enumerate([("templates seen in training", seen, "ok", 1), ("templates never seen", unseen, "fault", 2)]):
        y = 60 + i * 120
        sv += G(rect(0, y, 700 * v, 74, role) + T(700 * v + 20, y + 52, f"{v:.2f}", 52, "t-" + role) + T(0, y + 108, lab, 24, "tx m"), st, "gx" if False else "rise")
    sv += G(TW(0, 330, f"All test episodes: {allw:.2f}. TF-IDF with logistic regression, no language model.", 24, 48, "tx"), 2, "fade")
    # waffle
    nt, nd = RE["root_cause_abstention"]["test_incidents"], RE["root_cause_abstention"]["diagnosed"]
    sv += G(T(900, 20, f"Root cause on {nt} test incidents", 26, "tag m"), 3, "fade")
    wf = ""
    for i in range(nt):
        c, r = i % 12, i // 12
        x, y = 900 + c * 38, 50 + r * 36
        wf += shape("s", x + 13, y + 13, 13, "ok") if i < nd else f'<rect x="{x}" y="{y}" width="26" height="26" class="k s-fg" style="stroke-width:3;fill:url(#hatch-ink)"/>'
    sv += G(wf, 3, "pop")
    sv += G(T(900, 536, f"{nd} diagnosed, precision {RE['root_cause_abstention']['top1_precision_over_diagnosed']:.2f}", 30, "t-ok") + T(900, 572, f"{RE['root_cause_abstention']['abstained']} abstained (hatched): coverage {RE['root_cause_abstention']['coverage']:.2f}", 26, "tx"), 4, "rise")
    sv += G(TW(0, 440, "A negative result, shown with the same weight as the positive ones. A model that memorises templates degrades when a log line is reworded.", 26, 44, w=600), 2, "rise")
    body = svg(1440, 640, sv, f"Macro-F1 on seen versus unseen log templates, and root-cause abstention on {nt} incidents", 80, 236)
    deck.add("nlp", "paper", "Evidence: AIOps, synthetic data", f"Text model: {seen:.2f} seen, {unseen:.2f} unseen templates", body, [
        "A negative result, shown with the same weight as the positive ones. A local text classifier, TF-IDF with logistic regression and no language model, classifies fault episodes from log text.",
        f"[step 1] On templates it saw during training it scores a macro-F1 of {seen:.2f}.",
        f"[step 2] On templates it has never seen, {unseen:.2f}. Over all test episodes, {allw:.2f}. The corpus has an explicit unseen-template split for exactly this. A system that memorises message templates degrades the day a developer rewords a log line.",
        f"[step 3] The right side is about abstention. The root-cause module declines to diagnose {RE['root_cause_abstention']['abstained']} of {nt} test incidents, the hatched squares.",
        f"[step 4] Where it does diagnose, top-one precision is {RE['root_cause_abstention']['top1_precision_over_diagnosed']:.2f}. Declining is a design choice: an honest coverage figure is better than a precision figure that hides the skipped incidents. All of this is synthetic and exploratory.",
    ], steps=4, layout="bars + waffle")

    # ---------------------------------------------------------------- analytics KPIs
    k = d.KPIS
    na = len(d.KPI_NA)
    areas = {}
    for key, v in k.items():
        areas.setdefault(v["area"], []).append((key, v))
    colh = [0, 0, 0]
    cols_ = [[], [], []]
    for ar, items in sorted(areas.items(), key=lambda kv: -len(kv[1])):
        c_ = colh.index(min(colh))
        cols_[c_].append((ar, items))
        colh[c_] += len(items) * 31 + 70
    sv = ""
    n_ = 0
    for c_, lst_ in enumerate(cols_):
        x = c_ * 490
        y = 0
        for ar, items in lst_:
            blk_ = T(x, y + 34, ar, 30, "t-data") + T(x + 420, y + 34, str(len(items)), 30, "tx m", "end") + f'<path d="M{x} {y+48}H{x+420}" class="k s-data" style="stroke-width:4"/>'
            for j, (key, v) in enumerate(items):
                avail = v.get("status") != "not_available"
                blk_ += (shape("s", x + 10, y + 82 + j * 31, 8, "ok") if avail else shape("s", x + 10, y + 82 + j * 31, 8, "fault", hollow=True)) + T(x + 32, y + 89 + j * 31, wrap(key.split(".", 1)[1].replace("_", " "), 34)[0], 20, "tx")
            sv += G(blk_, 1 if n_ < 3 else 2, "rise", d=(n_ % 3) * 70)
            n_ += 1
            y += len(items) * 31 + 70
    sv += G(TW(0, 560, f"{len(k)} KPIs, each a numerator and a denominator from committed evidence. {na} not available, with the reason, never shown as zero.", 24, 100), 3, "rise")
    body = svg(1440, 620, sv, f"{len(k)} KPIs grouped by area", 80, 240)
    deck.add("analytics", "ink", "Analytics", "Every KPI has a denominator or a stated reason", body, [
        f"The analytics layer is a KPI catalog with {len(k)} indicators across {len(d.KPI_AREAS)} areas, computed from committed evidence.",
        "[step 1] Coverage, execution, faults and detector indicators come first. Each has a numerator, a denominator, a unit and a source file.",
        "[step 2] Cost, telemetry, reproducibility and AIOps indicators follow. The AIOps ones come from the seeded synthetic collection and are never presented as real operations.",
        f"[step 3] A ratio is never given without its denominator. A KPI whose source does not exist yet is marked not available, with the reason; currently {na}. A log error is not an incident, so incident indicators count incident records, not log lines.",
    ], steps=3, layout="grouped lists")

    # ---------------------------------------------------------------- verification
    V = F["verification"]
    items = [(str(V["fast_tests"]), "fast tests", None), (str(V["mutation_killed"]), f"mutants killed of {V['mutation_total']}", V["mutation_killed"] / V["mutation_total"]),
             (str(V["scientific_killed"]), f"killed of {V['scientific_total']} in scientific code", V["scientific_killed"] / V["scientific_total"]),
             (str(V["faults"]), "deliberate scientific faults in the verification set", None)]
    sv = ""
    for i, (v, lab, frac) in enumerate(items):
        y = i * 120
        row = f'<path d="M0 {y}H1440" class="k2 s-mut" style="stroke-width:2"/>' + T(0, y + 84, v, 92, "t-data") + T(320, y + 56, lab, 28)
        if frac is not None:
            row += f'<rect x="320" y="{y+70}" width="760" height="22" class="k s-fg f-none" style="stroke-width:3"/>' + f'<rect x="320" y="{y+70}" width="{760*frac:.0f}" height="22" class="f-ok"/>' + T(1100, y + 90, f"{100*frac:.1f}%", 28, "t-ok")
        sv += G(row, i + 1, "rise")
    sv += G(T(0, 520, f"{V['mutation_survived']} mutants survive. They stay visible. Thresholds are risk tiered.", 28) + T(0, 560, "Archived campaign, not rerun at the current revision. Assures code, not protocol validity.", 26, "t-fault"), 4, "rise")
    body = svg(1440, 600, sv, "Verification: tests, mutation kill rates, deliberate faults", 80, 250)
    deck.add("verify", "paper", "Evidence: verification", "Verification bounds the code, not the science", body, [
        f"This is contribution five. {V['fast_tests']} fast tests.",
        f"[step 2] Mutation testing changes the code on purpose and checks that a test notices: {V['mutation_killed']} of {V['mutation_total']} mutants killed.",
        f"[step 3] Within the scientific modules, {V['scientific_killed']} of {V['scientific_total']}.",
        f"[step 4] {V['faults']} deliberate scientific faults form a set that the verifier is run against. {V['mutation_survived']} mutants survive. They are kept visible rather than argued away, and thresholds are risk tiered: the more critical the code, the higher the kill rate required, and a failure in a critical scope is never offset by passes in lower-risk code.",
        "What this evidence is: bounded assurance that the code does what its tests say. What it is not: evidence that the benchmark design is scientifically valid. A perfect mutation score on a flawed protocol would still be a flawed protocol.",
    ], steps=4, layout="readout bars")

    # ---------------------------------------------------------------- executor lifecycle
    stages = [("Validate config", "any mode", 1), ("Bind authorisation", "real mode only", 1), ("Resolve source", "digest, real only", 1),
              ("Partition", "protocol-native", 2), ("Featurise", "train only", 2), ("Inject faults", "after the split", 2),
              ("Fit and score", "per detector", 3), ("Budget metrics", "equal volume", 3), ("Measure runtime", "time, memory", 3), ("Persist artifacts", "atomic, resumable", 4)]
    sv = ""
    tokpos = {}
    for i, (nm, sub, st) in enumerate(stages):
        r, c = divmod(i, 5)
        x, y = c * 290, 50 + r * 130
        real_only = "real" in sub
        sv += G(pill(x, y, 250, 84, nm, "fg" if real_only else ["data", "ok", "alt", "data"][st - 1], 22, sub=sub, fill=not real_only), st, "rise", d=(i % 5) * 50)
        if (i % 5) < 4:
            sv += G(arrow(x + 254, y + 42, x + 286, y + 42, "fg", 4), st, "fade")
        if i in (0, 3, 6, 9):
            tokpos[st] = (x + 28, y - 20)
    sv += G(f'<g class="tr" {tr({1: tokpos[1], 2: tokpos[2], 3: tokpos[3], 4: tokpos[4]})}><circle r="14" class="f-fg" style="stroke:var(--bg);stroke-width:4"/></g>', 1, "pop", u=4)
    sv += G(f'<rect x="0" y="320" width="1440" height="130" rx="16" class="f-panel"/>' + T(24, 366, "Synthetic mode", 30, "t-ok") + T(24, 404, "Seeded fixtures. No registered view is read. The output is software validation, never a scientific result.", 24, "tx") +
            T(24, 436, "Hollow stages belong to real mode and are skipped here.", 22, "tx m"), 4, "rise")
    sv += G(shape("s", 30, 500, 16, "fault") + T(64, 510, "Real mode is fail-closed", 30, "t-fault") + TW(64, 548, "The scope registry, the unit approval and an authorisation record bound to study, protocol, groups, detectors and configuration digest are checked before any view is opened.", 24, 100), 4, "rise")
    body = svg(1440, 640, sv, "Ten-stage lifecycle of the unit executor; synthetic mode runs, real mode is closed", 80, 236)
    deck.add("executor", "blue", "Evidence: software validation", "The unit executor is validated on synthetic fixtures; real runs are exploratory and scoped", body, [
        "This slide shows the lifecycle in synthetic mode, which is software validation and not a scientific result. The unit executor is the one entry point that runs the whole evaluation lifecycle for the five protocols; the exploratory studies on the next slides used it in real mode under scoped authorisation.",
        "[step 1] Configuration validation first. Authorisation binding and source resolution with digest checks apply to real mode only, which is why they are drawn hollow here.",
        "[step 2] Protocol-native partitioning, train-only featurisation and post-split fault injection.",
        "[step 3] Detector fit and score, alert-budget metrics and runtime measurement.",
        "[step 4] Atomic artifact persistence, and a finished run with the same configuration digest is returned as it is, so runs are resumable. Synthetic mode uses seeded fixtures and never reads a registered view. Real mode is fail-closed: the purpose scope registry, the unit approval and an authorisation record bound to the exact configuration are all checked before any view is opened. A request from a frontend is not approval.",
    ], steps=4, frames=(2, 4), layout="lifecycle")

    # ---------------------------------------------------------------- answers to the research questions
    ans = [("Families", "No family wins in general: it depends on the mechanism, on what a method reads and on the member chosen. Rules given domain knowledge lead by the widest margin."),
           ("Faults", "Mechanism and severity decide the sign. On real pipeline faults, a reference outside the table found what generic detectors missed."),
           ("Threshold", "Time order raises false alerts above the level set; in random order about 40 loads suffice. With a revised reference, no one rule suits all."),
           ("Cost", "Typical runs take about a second; nested pooled paths are the cost outlier. No claim about production scale.")]
    sv = ""
    for i, (rid, t_) in enumerate(ans):
        y = i * 130
        words = t_.split()
        l1, l2, n = [], [], 0
        cur = l1
        for w in words:
            if n + len(w) > 82 and cur is l1:
                cur = l2; n = 0
            cur.append(w); n += len(w) + 1
        sv += G(f'<path d="M0 {y-8}H1440" class="k2 s-mut" style="stroke-width:2"/>' + T(0, y + 58, rid, 34, "t-data") + T(230, y + 44, " ".join(l1), 28, "tx") + (T(230, y + 84, " ".join(l2), 28, "tx") if l2 else ""), i + 1, "rise")
    sv += G(T(0, 560, "Exploratory; injected faults except where stated. The two platform questions have synthetic evidence only.", 24, "tx m"), 4, "fade")
    body = svg(1440, 600, sv, "Answers to the four research questions", 80, 240)
    deck.add("rqanswers", "paper", "Research questions", "What the exploratory evidence answers, and what it leaves open", body, [
        "[step 1] Families. No family wins in general. The average learned detector trails the value rules on several arms, yet the best detector of a table is often a learned one, and choosing members on other tables finds no lead of rules over classical detectors. The neural runs are exploratory and secondary.",
        "[step 2] Fault types. Large multiplicative faults and spikes favour value-reading rules; small shifts mildly favour learned detectors. What the synthetic tables showed for multivariate and drift faults did not carry over to real ones. On real pipeline faults, from one producer of cell-level truth, no comparison of families is possible.",
        "[step 3] Threshold and time. The operating point alone can move recall several-fold on the same scores. With clean loads redrawn at random, 40 are enough to hold the false-alert level; in recorded order, no length up to 140 was, and on time-stamped sources slow change is a large part of the reason.",
        "[step 4] Cost. Typical runs are cheap; nested pooled paths are expensive and timed out in replay, on one machine. On the two platform questions there is evidence on synthetic data only: no single signal source covers every fault domain, and the local text model scores far lower on log templates it has not seen. None of these answers is a confirmatory estimate.",
    ], steps=4, layout="ruled rows")

    # ---------------------------------------------------------------- status: pending result
    gates = [f"Enough unexposed clusters: {d.PROG['required']} needed", "Outcome-blind acquisition or an amended design", "Owner authorisation of the confirmatory purpose", "One sealed run on the confirmatory cohort"]
    sv = ""
    sv += T(0, 140, f"0 of {d.PROG['reserved_cap']}", 130, "t-data") + TW(0, 222, f"reserve clusters evaluated, yet {d.PROG['required']} are needed and only {d.PROG['usable_cap']} are unexposed. {d.EVALUATED} groups were evaluated exploratorily.", 32, 64, lh=40)
    for i, g_ in enumerate(gates):
        x = i * 365
        ls = wrap(g_, 19)
        sv += G(rect(x, 290, 340, 150, "fg", hollow=True, rx=14, dash=True, sw=3) + T(x + 18, 346, f"{i+1}", 44, "t-data") + TL(x + 66, 332, ls, 24, 30), i + 1, "rise")
        if i < 3:
            sv += G(arrow(x + 343, 365, x + 362, 365, "fg", 3, dash=True), i + 1, "fade")
    sv += G(TW(0, 520, f"Shortfall: {d.PROG['required'] - d.PROG['usable_cap']} counting all {d.PROG['usable_cap']} unexposed clusters (optimistic), {d.PROG['required'] - d.PROG['strict_cap']} counting the {d.PROG['strict_cap']} strictly eligible. Confirmation is not feasible or authorised.", 26, 100), 4, "rise")
    sv += G(TW(0, 612, "Expected: one figure per protocol, recall at a given alert budget for each detector family, with uncertainty.", 24, 110, "tx m"), 4, "rise")
    body = svg(1440, 680, sv, "No reserve cluster evaluated; four conditions stand before a sealed confirmatory run", 80, 196)
    deck.add("status", "ink", "Scientific status", "No confirmatory result yet, by design", body, [
        f"This is the one slide where I state the status in full. Exploratory studies evaluated {d.EVALUATED} of {n_g} groups. None of the {d.PROG['reserved_cap']} reserve clusters was evaluated; {d.PROG['reserved_cap'] - d.PROG['usable_cap']} of them are outcome-exposed and excluded, leaving {d.PROG['usable_cap']} unexposed clusters against the {d.PROG['required']} that the registered sizing needs. The deficit is {d.PROG['required'] - d.PROG['usable_cap']}. Recorded alerts awaiting a later release are a prospective test, not a confirmatory one.",
        "Four conditions stand before a confirmatory result, and the first two are about data, not code.",
        f"[step 1] Enough unexposed clusters: {d.PROG['required']} are needed and {d.PROG['usable_cap']} remain, because the exploratory studies exposed the rest.",
        "[step 2] Outcome-blind acquisition under an authorisation record, or a prospectively amended design approved by the owner. The sizing and the protocol have not been changed.",
        "[step 3] The owner authorises the confirmatory purpose. It is not scopable in the executor until the sizing is satisfied.",
        "[step 4] One sealed run on the confirmatory cohort. Until then every finding is exploratory.",
    ], steps=4, layout="statement + chain")

    # ---------------------------------------------------------------- conditions of detection
    rows = [
        ["How the fault is made", "kind, size, share, persistence", "which family leads changes with the kind"],
        ["What is read", "at fitting, calibration, scoring", "clean-table rules read what others lack"],
        ["What escaped the fault", "a reference or a relation it did not move", "history fails on errors it already holds"],
        ["How a decision is taken", "representation, detector, operating point", "a nominal false-alert level is not held"],
        ["What is claimed", "state, onset or wrong value", "a violated identity does not name the value"],
    ]
    deck.add("detectability", "paper", "Synthesis", "Five conditions, in order, before a fault is detected",
             table(["Condition", "Ask", "Seen in this work"], rows, "l")
             + '<div class="abs" style="left:80px;top:700px;font-size:24px">A later step cannot restore a difference an earlier one removed. Not a validated model.</div>', [
                 "This orders the evidence; it does not predict a detection rate. Some difference has to survive in what is read, the thing that shows it must not have moved with the fault, and the decision rule has to hold its operating point. Each row is backed by exploratory studies, some by one producer only.",
             ], layout="table")

    # ---------------------------------------------------------------- limitations
    lim = [(f"Detector results are exploratory: {d.EVALUATED} of {n_g} groups, none confirmatory.", 1), (f"{R['clusters_outcome_exposed']} clusters exposed to earlier outcomes are excluded from the confirmatory claim.", 1),
           ("Natural faults: several producers, one dominating the count, all read after the fact.", 2),
           ("Platform evidence is synthetic: one fixture and one synthetic corpus.", 2), ("The effective sample is the source group, and groups with declared shared lineage form one cluster.", 2),
           ("Some detector and protocol pairs do not fit; neural detectors ran untuned, on CPU only.", 3),
           ("Mutation testing assures code, not design.", 3), ("All measurements come from a single laptop.", 3)]
    sv = ""
    for i, (t_, st) in enumerate(lim):
        y = i * 78
        words = t_.split()
        l1, l2, n = [], [], 0
        cur = l1
        for w in words:
            if n + len(w) > 100 and cur is l1:
                cur = l2; n = 0
            cur.append(w); n += len(w) + 1
        sv += G(f'<path d="M0 {y-8}H1440" class="k2 s-mut" style="stroke-width:2"/>' + T(0, y + 48, str(i + 1), 44, "t-fault") + T(80, y + 34, " ".join(l1), 26, "tx") + (T(80, y + 64, " ".join(l2), 26, "tx") if l2 else ""), st, "rise", d=(i % 2) * 70)
    body = svg(1440, 640, sv, "Eight limitations", 80, 240)
    deck.add("limits", "paper", "Limitations", "Eight limits I would put in front of you myself", body, [
        "These limits are why the claims on the next slide are narrow.",
        f"[step 1] One: detector results are exploratory, on part of the corpus, and none is confirmatory. Two: {R['clusters_outcome_exposed']} clusters were exposed to earlier outcomes, so they are excluded from the confirmatory claim.",
        "[step 2] Three: natural faults come from several producers, one of which supplies most incidents, all read after the fact. Four: platform evidence is synthetic. Five: the effective sample is the source group, and groups with declared shared lineage form one cluster.",
        "[step 3] Six: some detector and protocol pairs do not fit, and the neural detectors run out of the box on CPU, so I draw no general conclusion about neural methods; tuning can reorder detectors. Seven: mutation testing assures code, not design. Eight: all measurements come from one laptop.",
    ], steps=3, layout="ruled rows")

    # ---------------------------------------------------------------- conclusion
    body = (svg(1600, 900, G('<circle cx="1420" cy="560" r="250" style="fill:#0d0f3a"/>', 1, "pop") + G('<circle cx="1420" cy="560" r="135" style="fill:#ff6f4f"/>', 2, "pop") + G('<circle cx="1420" cy="560" r="50" style="fill:#2326c9"/>', 3, "pop"), "Concentric ink, coral and blue circles", 0, 0) +
            '<div class="abs" style="left:80px;top:160px;width:1400px">'
            + 
            D('<div style="font:700 70px/1.06 var(--head);width:1300px">The load, not only the row, is a unit of fault detection.</div>', 1, "rise") +
            D(f'<div class="lead" style="margin-top:44px;width:1000px">The corpus of {n_g} groups, the protocol engine and the platform are built, checked and documented.</div>', 2, "rise") +
            D(f'<div class="lead" style="margin-top:20px;width:1000px">Which family leads depends on the fault, on the information read and on how a member is chosen. Exploratory: no confirmatory run.</div>', 3, "rise") + '</div>')
    deck.add("conclusion", "sun", "Conclusion", None, body, [
        "To conclude, three statements.",
        "[step 1] First, the thesis argues that the load, not only the row, is a unit of fault detection, and that the evaluation unit must follow the data shape. That is why tables, time series, sequences, related records, nested records and whole loads are each scored as their own unit.",
        f"[step 2] Second, the main finding: rules lead classical detectors by 18.8 points on family averages, by nothing measurable when members are chosen on other tables, and trail by 4.7 when the best member is picked afterwards. The corpus of {n_g} groups, the engine and the platform behind it are built and checked. On real pipeline faults, what found them was a reference from outside the table.",
        f"[step 3] Third, the sealed confirmatory run has not been taken: the corpus has {d.PROG['usable_cap']} usable unexposed clusters against {d.PROG['required']} required, and it has not been authorised. The instrument works and has produced exploratory evidence. It is not a ranking of detectors, and I would rather you hold me to that sentence.",
        "Thank you. I am happy to take questions; the backup slides cover the statistics, the accounting and the full inventories.",
    ], steps=3, layout="closing", kicker="Conclusion", status=False)
