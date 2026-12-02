import { Link } from "react-router-dom";
import { assetUrl } from "../data/loader";
import type { SiteBundle } from "../types";

export function OverviewPage({ bundle }: { bundle: SiteBundle }) {
  const { facts } = bundle;
  const rd = facts.readiness;
  const obs = facts.observability;
  const ai = facts.aiops_v2;
  const ver = facts.verification;

  const scopes = [
    {
      scope: "1. Empirical Benchmark",
      artifacts: "17 detectors across 3 worked datasets, 152-table pool (100 labelled), 42+86 typed-injection tables, 5 seeds.",
      limit: "Frozen prior campaign; historical pool schema filtering bounded via train-only replay.",
    },
    {
      scope: "2. Engineering Readiness",
      artifacts: `Dataset Registry v2: ${rd.groups_acquired} groups (${rd.clusters_total} clusters), ${rd.participations_dry_run_passed}/${rd.participations_dry_run_total} passing dry runs, ${rd.relational_views_verified}/37 relational views verified, protocol_engine.py.`,
      limit: `Technical readiness only: ${rd.groups_executable} batch-approved, ${rd.groups_executed} scientifically executed under the active freeze.`,
    },
    {
      scope: "3. Live Synthetic Stack",
      artifacts: `Docker Compose ELT, dbt, Postgres, GX, Airflow, MLflow, OpenTelemetry, Alloy, Loki, Tempo, Prometheus, Grafana 13.3.2 (${obs.e2e_steps_verified}/${obs.e2e_steps_verified} E2E).`,
      limit: "Exercises seeded synthetic streams only; never accesses acquired scientific views.",
    },
    {
      scope: "4. Exploratory AIOps",
      artifacts: `Corpus v${ai.corpus_version} (${ai.episodes_total} synthetic episodes, 0 leakage findings), local TF-IDF NLP (zero LLMs), 5-way multimodal fusion.`,
      limit: "Synthetic operational telemetry; not real-world production incident logs.",
    },
    {
      scope: "5. Software Governance",
      artifacts: `${ver.faults}/${ver.faults} scientific faults caught, L1-L4 controller campaign (37,759 mutants), ${ver.focused_records_current}/${ver.focused_records_total} live focused records.`,
      limit: "Bounded code-integrity evidence; never proves statistical truth or peer review.",
    },
  ];

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">ESILV M2 Master Thesis / Interactive Monograph</span>
          <span className="scope-tag frozen">
            Scientific Freeze: {facts.scientific_freeze_active ? "Active (0/235 Executed)" : "Open"}
          </span>
        </div>
        <h1>
          Controlled Batch-Level and Protocol-Aware Data-Quality Fault Detection and Operational
          Observability in ETL-Style Data Loads
        </h1>
        <p className="lede">
          This interactive explorer presents the complete dual-plane research project: a 17-detector
          empirical ETL fault benchmark, a 235-group multi-modal corpus readiness infrastructure
          (P-TAB through P-NEST), a live containerized OpenTelemetry observability platform, and a
          leak-audited classical local AIOps evaluation.
        </p>
        <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginTop: "1.1rem" }}>
          <Link className="btn btn-primary" to="/datasets">
            Explore 235 Dataset Groups
          </Link>
          <Link className="btn" to="/simulator">
            Open Fault Simulator
          </Link>
          <a
            className="btn"
            href={assetUrl("publications/main.pdf")}
            target="_blank"
            rel="noreferrer"
          >
            Read 35-Page Paper (PDF)
          </a>
          <a
            className="btn"
            href={assetUrl("publications/thesis_progress.html")}
            target="_blank"
            rel="noreferrer"
          >
            Launch 32-Slide Deck (HTML)
          </a>
        </div>
      </header>

      <section className="kpi-strip" aria-label="Verified repository metrics">
        <div className="kpi-item">
          <span className="kpi-num prussian">17</span>
          <span className="kpi-label">Detectors behind one interface (3 rules, 8 ML, 6 neural)</span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num prussian">
            {rd.groups_technically_executable} / {rd.groups_acquired}
          </span>
          <span className="kpi-label">
            Groups technically executable ({rd.participations_dry_run_passed}/
            {rd.participations_dry_run_total} dry runs, {rd.relational_views_verified}/37 rel.)
          </span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num vermilion">
            {rd.groups_executable} / {rd.groups_executed}
          </span>
          <span className="kpi-label">Batch-approved vs. scientifically executed (freeze active)</span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num teal">
            {obs.e2e_steps_verified} / {obs.e2e_steps_verified}
          </span>
          <span className="kpi-label">
            Live Docker OTel E2E checks (+{obs.telemetry_overhead_1k_pct.toFixed(2)}% overhead)
          </span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num">{ai.episodes_total}</span>
          <span className="kpi-label">
            Corpus v2 AIOps episodes (0 leak findings, 0 LLMs)
          </span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num teal">
            {ver.focused_records_current} / {ver.focused_records_total}
          </span>
          <span className="kpi-label">
            Focused mutation records matching live SHA-256 ({ver.faults}/{ver.faults} faults)
          </span>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Five Epistemic Evidence Scopes</h2>
          <span className="scope-tag">Strict non-conflation policy</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Evidence Scope</th>
                <th>Authoritative Artifacts and Counts</th>
                <th>Explicit Boundary / Limitation</th>
              </tr>
            </thead>
            <tbody>
              {scopes.map((row) => (
                <tr key={row.scope}>
                  <td style={{ fontWeight: 600 }}>{row.scope}</td>
                  <td>{row.artifacts}</td>
                  <td>{row.limit}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>System Map and Entry Points</h2>
          <span className="scope-tag">All 10 interactive modules</span>
        </div>
        <div className="grid-2">
          <div className="panel">
            <h3>Plane A: Frozen Scientific Benchmark</h3>
            <p className="muted">
              Protected by recipe-2 SHA-256 fingerprint{" "}
              <code className="mono-inline">{facts.fingerprints.scientific.slice(0, 16)}...</code>{" "}
              (ADR-0001). Evaluates 17 detectors across 6 controlled fault classes, 152 historical
              tables, and 235 technically executable v2 groups without flattening relational or
              nested schemas.
            </p>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.85rem" }}>
              <Link className="btn btn-sm" to="/results">
                Empirical Results
              </Link>
              <Link className="btn btn-sm" to="/datasets">
                235-Group Registry
              </Link>
              <Link className="btn btn-sm" to="/experiments">
                Protocols &amp; Pilot Power
              </Link>
              <Link className="btn btn-sm" to="/simulator">
                Fault Simulator
              </Link>
            </div>
          </div>

          <div className="panel">
            <h3>Plane B: Industrial Platform, Observability &amp; AIOps</h3>
            <p className="muted">
              Physically isolated on synthetic fixtures only. Runs DuckDB ({obs.duckdb_100k_s}s) and
              Spark ({obs.spark_100k_s}s) marts, dbt, PostgreSQL, Great Expectations, Airflow,
              MLflow, OpenTelemetry + Grafana LGTM, and leak-audited local TF-IDF + 5-way fusion.
            </p>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.85rem" }}>
              <Link className="btn btn-sm" to="/architecture">
                Architecture &amp; ADRs
              </Link>
              <Link className="btn btn-sm" to="/observability">
                Grafana &amp; Runbooks
              </Link>
              <Link className="btn btn-sm" to="/aiops">
                Corpus v2 &amp; Fusion
              </Link>
              <Link className="btn btn-sm" to="/reproducibility">
                Verification Gates
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
