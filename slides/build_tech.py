#!/usr/bin/env python3
"""Companion technical deck: python3 slides/build_tech.py -> slides/tech/deck.html (+ notes.md, inventory.tsv).

Explains the engineering behind the thesis; it reports no scientific result. Describes the repository at
main revision 62527931 plus the operational evaluation of 2026-12-24. Technology status is read from docs/architecture/technology_register.json.
``--check`` fails when the committed files differ from the generator. Same kit and engine as the defence deck."""
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import *  # noqa: E402,F403

REGISTER = json.loads((HERE.parent / "docs/architecture/technology_register.json").read_text())["technologies"]


def status(name):
    return next(t["status"] for t in REGISTER if t["name"] == name)


def rows(deck, key, theme, section, title, items, notes, size=25, chars=68, step=120):
    """Term on the left, why and how on the right, one step per row."""
    sv = ""
    gap = min(step, 560 // len(items))
    for i, (term, text) in enumerate(items):
        y = 30 + i * gap
        sv += G(line(0, y - 26, 1440, y - 26, "mut", sw=1) + T(0, y + 14, term, 30, w=700) +
                TW(420, y + 10, text, size, chars, "tx"), i + 1, "rise")
    deck.add(key, theme, section, title, svg(1440, 600, sv, title, 80, 215), notes, steps=len(items), layout="ruled rows")


def chain(deck, key, theme, section, title, lanes, caption, notes):
    """One or more left-to-right flows."""
    sv = ""
    for j, (label, nodes) in enumerate(lanes):
        y = 40 + j * 160
        sv += T(0, y, label, 24, "tx m")
        width = 1440 // len(nodes)
        for i, node in enumerate(nodes):
            box = rect(i * width, y + 20, width - 46, 80, "data", hollow=True) + TW(i * width + (width - 46) / 2, y + 56, node, 21, int((width - 56) / 12), "tx", "middle")
            if i:
                box += arrow(i * width - 46, y + 60, i * width, y + 60)
            sv += G(box, j + 1, "rise", d=i * 60)
    sv += TW(0, 560, caption, 24, 110, "tx m")
    deck.add(key, theme, section, title, svg(1440, 620, sv, title, 80, 215), notes, steps=len(lanes), layout="flow")


def build():
    deck = Deck()
    deck.add("title", "blue", "Companion", "", svg(1440, 600, T(0, 220, "How the benchmark and its platform work", 62, w=700) +
             T(0, 300, "Technical companion to the thesis defence", 34) +
             T(0, 380, "Engineering description. It reports no detection result.", 28, "tx m"), "Title", 80, 160),
             ["This deck answers how and why the system is built. The scientific results are in the defence deck."])
    chain(deck, "planes", "paper", "Architecture", "Two planes, and only one of them produces evidence", [
        ("Guarded scientific plane", ["Dataset registry", "Protocol engine", "Detectors and faults", "Sealed results", "Published facts"]),
        ("Platform plane, synthetic data only", ["Connectors", "Orchestrated pipeline", "Telemetry", "Incidents and models", "Console and reports"]),
    ], "A decision record fixes the boundary: the platform never reads a benchmark view, never changes a seed, partition or digest, and leaves both fingerprints unchanged.", [
        "Why two planes: an operational convenience must never be able to change a scientific result.",
        "[step 1] The scientific plane is bound by two code fingerprints.",
        "[step 2] The platform runs on seeded synthetic fixtures. A guard in the detector contract refuses any other origin.",
    ])
    rows(deck, "catalog", "ink", "Data", "Every source is pinned before it is used", [
        ("Provenance group", "All files derived from one upstream source. Linked groups form a cluster, the unit of inference."),
        ("Pinned views", "Each view carries a SHA-256 digest in a manifest; a rebuild is accepted only if the digest matches."),
        ("Licence record", "A source whose terms forbid this use is recorded as ineligible. Raw data are not redistributed."),
        ("Exposure ledger", "A cluster that a detector or injection has touched can no longer serve confirmation."),
    ], ["The catalog answers where each number came from.", "[step 1] Counting is by origin, not by file.", "[step 2] A changed file is refused.",
        "[step 3] Licences are checked per source.", "[step 4] Exposure is what protects the reserve."])
    chain(deck, "engine", "paper", "Execution", "The unit executor fails closed", [
        ("Before any data is opened", ["Validate configuration", "Check scope registry", "Check unit approval", "Match authorization digest"]),
        ("Run", ["Verify view digest", "Partition", "Inject into test", "Fit and score", "Persist once"]),
    ], "One group per run. A finished run with the same configuration digest is returned unchanged; a failed run writes a failure record. The confirmatory purpose cannot be scoped.", [
        "One entry point runs the whole lifecycle, so there is no second path that skips a gate.",
        "[step 1] A request from a front end is not an approval.",
        "[step 2] Failures stay in the attempt log and are never turned into numbers.",
    ])
    rows(deck, "contracts", "ink", "Execution", "Detectors and faults meet through two contracts", [
        ("Detector", "Fit on training units, score evaluation units, larger means more anomalous. Labels never reach fit or score."),
        ("Applicability", "A detector that cannot output a unit is recorded as not applicable, never as a low score."),
        ("Fault", "A versioned generator draws into the test partition. A precondition that fails raises an error."),
        ("Validator", "Independent code checks that the labelled units really changed; a run that changed nothing is refused."),
    ], ["Contracts are what let seventeen very different detectors share one protocol.", "[step 1] One interface.",
        "[step 2] Honest gaps.", "[step 3] Generators are part of the method, because results depend on them.", "[step 4] Truth is checked, not assumed."])
    rows(deck, "reproducibility", "paper", "Assurance", "A result can be traced and rerun", [
        ("Record per run", "Configuration, seed, code fingerprint, output digests, scores and ground truth."),
        ("Locked environment", "Python 3.11 with uv and Conda locks; platform extras sit outside the scientific set."),
        ("Reproduction", "A clean clone at the registering commit reproduced a registered study: 36 of 36 runs, scores byte identical."),
        ("Limits", "Same machine and same local data copy. Not an independent attestation."),
    ], ["Reproducibility is a property of the records, not a promise.", "[step 1] Each run is self-describing.", "[step 2] Versions are pinned.",
        "[step 3] This was done on one duplicate-detection study.", "[step 4] A second person or machine has not done it."])
    chain(deck, "pipeline", "blue", "Reference pipeline", "One industrial scenario, several ways in", [
        ("Ingestion, each with a contract and an observable failure", ["Partner files", "Paginated service", "PostgreSQL change capture", "Event log"]),
        ("Processing", ["Validate (Great Expectations)", "Parquet", "Transform (DuckDB)", "Mart", "Manifest and digests"]),
        ("Events", ["Order events", "Kafka broker", "Sink group", "DuckDB sink", "Lag monitor"]),
    ], "Replays include duplicates, late events and a killed consumer. Outputs are written to a temporary name and renamed, so a failed run leaves nothing.", [
        "The scenario is synthetic orders, chosen so that every failure can be injected on purpose.",
        "[step 1] Four connectors.", "[step 2] The batch path.", "[step 3] The streaming path.",
    ])
    rows(deck, "orchestration", "ink", "Data processing", "Orchestration runs work; it grants no permission", [
        ("Apache Airflow", f"Schedules the pipeline and job stages with bounded retries and a permanent-failure path. Register status: {status('Apache Airflow')}."),
        ("DuckDB and dbt", "DuckDB is the default engine; dbt models the research and operational warehouse with declared grains and data tests."),
        ("Spark, PostgreSQL", f"Compared on synthetic workloads under one memory limit with identical results. Status: {status('Apache Spark (local mode)')}; no automatic engine choice."),
        ("Why", "The smallest engine that fits one laptop; the larger ones are shown to work, not assumed to be needed."),
    ], ["Choice of engine is an engineering question here, not a result.", "[step 1] Airflow cannot authorize a scientific run.",
        "[step 2] The warehouse copies values and computes no scientific result.", "[step 3] Single-machine checks, not benchmarks of the engines.", "[step 4] No scale claim."])
    chain(deck, "observability", "paper", "Observability", "A failed run leads to its trace", [
        ("Signal path", ["Services", "OpenTelemetry", "Grafana Alloy", "Loki, Tempo, Prometheus", "Grafana dashboards and alerts"]),
        ("Data measurements per run and stage", ["Row count", "Null rate", "Duplicate keys", "Freshness", "Volume change", "Schema drift"]),
    ], "Logs keep an allow-list of fields and redact the vocabulary of injected-fault truth, so a detector cannot read the answer from telemetry. An undefined measurement is not recorded as zero.", [
        "Two alert rules, a failed run and a retried stage, each with a runbook.",
        "[step 1] A log line carries a run and a trace identifier.", "[step 2] Data observability sits beside service observability.",
    ])
    chain(deck, "lifecycle", "ink", "Model operations", "A model is replaced only through a gate", [
        ("Lifecycle", ["Tracked run (MLflow)", "Challenger", "Validation gate", "Deployed model"]),
        ("After deployment", ["Drift monitoring", "Retraining", "Same gate", "Rollback"]),
    ], "In simulation no detector, adaptive ones included, kept both alert limits under workload change, so the written rules serve as advisory: a person confirms each alert.", [
        "The point is traceability and reversibility, not model quality.",
        "[step 1] Promotion records its gate metrics.", "[step 2] Exercised on synthetic scenarios only; nothing is remediated automatically.",
    ])
    rows(deck, "incidents", "paper", "Incident investigation", "Root cause is a ranked candidate, never a verdict", [
        ("Correlation", "Three ordered rules group attempts, upstream-named failures and close same-class failures into incidents, marking ambiguity."),
        ("Ranking", "Ranked candidates with their evidence: rules on pipeline logs, a hand-written dependency graph on simulated incidents; both can abstain."),
        ("Console", "A read-only Grafana dashboard: timeline, candidates, advice, related lines, trace link. It runs no action."),
        ("Not established", "Simulated, by the same author as the methods: no causal discovery, no real incident, forecasting too weak to act on."),
    ], ["Built for a person to decide, not to act alone.", "[step 1] Grouping.", "[step 2] Ranking with abstention.", "[step 3] Read only.",
        "[step 4] These limits come with the feature."])
    rows(deck, "explorer", "ink", "Analytics", "Numbers reach readers only through generators", [
        ("Publication facts", "The manuscript and both decks read generated values; tests compare them with stored evidence."),
        ("KPI catalog", "Each ratio names its denominator; a missing source shows as not available."),
        ("Thesis Explorer", "A private, local, read-only view of datasets, faults, detectors, uncertainty and alert trade-offs."),
        ("Not published", "The Explorer and the decks are not deployed anywhere."),
    ], ["One path from evidence to page.", "[step 1] No hand-typed results.", "[step 2] No silent zeros.", "[step 3] Local only.", "[step 4] No hosting."])
    groups = {}
    for tech in REGISTER:
        groups.setdefault(tech["status"], []).append(tech["name"])
    rows(deck, "register", "paper", "Choices", "What is used, only demonstrated, removed or not adopted",
         [(f"{k.capitalize()} ({len(groups[k])})", ", ".join(n for n in groups[k] if len(n) < 40)) for k in ("used", "demonstrated", "removed", "candidate")],
         ["The technology register is the record; a test checks it.", "[step 1] Used by a consumer in the repository.",
          "[step 2] Shown to work, not relied on.", "[step 3] Replaced or dropped.", "[step 4] Listed so nobody thinks they are integrated."],
         size=20, chars=100, step=135)
    rows(deck, "demo", "ink", "Demonstration", "Demonstrations show engineering, not science", [
        ("make pipeline", "Runs the clean, detect and write flow on a sample table."),
        ("make aiops", "Re-evaluates detection, diagnosis and the model lifecycle on simulated incidents."),
        ("make incident-drill", "Injects faults into a temporary broker and database and watches the alerts. Needs Docker."),
        ("make warehouse", "Builds and tests the dbt warehouse. Needs the warehouse dependency group and DBT_BIN."),
        ("make explorer-check", "Checks the private local Explorer against its sources."),
    ], ["Nothing shown in a demonstration enters the thesis results.", "[step 1] Pipeline.", "[step 2] Operations.", "[step 3] Fault drill.", "[step 4] Warehouse.", "[step 5] Explorer."])
    rows(deck, "limits", "paper", "Limits", "What this engineering does not show", [
        ("Production", "One machine, synthetic scenarios, no real operator and no production load."),
        ("Science", "Tests and mutation checks bound the code, not the validity of a claim."),
        ("Security", "A local research stack; it is not hardened for exposure to a network."),
        ("Scale", "Timings are single-machine observations."),
    ], ["End on the limits.", "[step 1] No production claim.", "[step 2] Software assurance is not scientific proof.", "[step 3] Local only.", "[step 4] No scale claim."])
    return deck


def main(argv):
    check = "--check" in argv
    out = pathlib.Path(tempfile.mkdtemp(prefix="tech-check-")) if check else HERE / "tech"
    out.mkdir(exist_ok=True)
    deck = build()
    css, js = (HERE / "engine/engine.css").read_text(), (HERE / "engine/engine.js").read_text()
    html_ = deck.render(css, js, "ESILV M2 Data and AI · Technical companion").replace("<title>Thesis defence</title>", "<title>Thesis technical companion</title>")
    md = ["# Speaker notes, technical companion\n", "Generated by build_tech.py; do not edit by hand.\n"]
    tsv = ["num\tkey\ttheme\tlayout\tsteps\tframes\tsection\ttitle"]
    for s in deck.slides:
        md.append(f"## {s['num']}  {s['title'] or s['key']}\n")
        md += [p + "\n" for p in s["notes"]]
        tsv.append("\t".join(map(str, [s["num"], s["key"], s["theme"], s["layout"], s["steps"], "", s["section"], s["title"] or ""])))
    files = {"deck.html": html_, "notes.md": "\n".join(md), "inventory.tsv": "\n".join(tsv) + "\n"}
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")
    print(f"tech/deck.html: {len(deck.slides)} slides")
    if check:
        stale = [n for n in files if (out / n).read_bytes() != (HERE / "tech" / n).read_bytes()]
        return f"stale committed files (run python3 slides/build_tech.py): {', '.join(stale)}" if stale else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
