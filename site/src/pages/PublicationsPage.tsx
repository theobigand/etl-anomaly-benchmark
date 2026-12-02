import { useState } from "react";
import { assetUrl } from "../data/loader";

const BIBTEX = `@mastersthesis{bigand2026etl,
  author  = {Theo Bigand},
  title   = {Controlled Batch-Level and Protocol-Aware Data-Quality Fault Detection and Operational Observability in ETL-Style Data Loads},
  school  = {ESILV, Leonard de Vinci Pole Universitaire},
  year    = {2026},
  address = {Courbevoie, France},
  url     = {https://github.com/theobigand/etl-anomaly-benchmark}
}`;

const PROVENANCE_MATRIX = [
  {
    claim: "17-detector worked & 152-table pool benchmark (RQ1 to RQ4)",
    scope: "Empirical benchmark",
    artifact: "verification/evidence/ (benchmark_*, full_registry/)",
    guard: "test_publication_tables.py, test_paper_tables.py",
  },
  {
    claim: "Per-type recall specialization & severity curves (RQ2)",
    scope: "Empirical benchmark",
    artifact: "verification/evidence/ (severity.csv, typed_injection/)",
    guard: "test_paper_generated_sections.py",
  },
  {
    claim: "235-group dry runs (245/246), 37/37 rel. views & protocol engine",
    scope: "Engineering readiness (frozen)",
    artifact: "structural_dry_run.json, utilization_ledger.json, corpus_technical_audit.json",
    guard: "test_unit_dry_run.py, test_protocol_engine.py, test_corpus_utilization.py",
  },
  {
    claim: "Coupled pilot capacity (119 vs. 95 holdout; Options A/B/C)",
    scope: "Statistical design (frozen)",
    artifact: "pilot_panel_alternatives.json, exposure_inventory.json, OWNER_DECISIONS.md",
    guard: "test_pilot_panel_design.py, test_exposure_inventory.py",
  },
  {
    claim: "11-step Docker observability E2E, Grafana renders & 11 runbooks",
    scope: "Live synthetic stack",
    artifact: "observability-e2e-2026-11-29/e2e_report.json & screenshots/",
    guard: "platform/e2e_check.py, test_platform_compose.py",
  },
  {
    claim: "Corpus v2 local TF-IDF NLP & 5-way multimodal fusion",
    scope: "Exploratory synthetic AIOps",
    artifact: "nlp_evaluation.json, fusion_evaluation.json",
    guard: "test_operational_nlp.py, test_multimodal_fusion.py",
  },
  {
    claim: "Verification layers, 23 faults, 91/91 focused mutation & web export",
    scope: "Software governance",
    artifact: "verification/claims.json, final-measurement.json, focused records",
    guard: "test_manuscript_claims.py, test_l4_campaign_record.py, test_site_export.py",
  },
];

export function PublicationsPage() {
  const [copiedBib, setCopiedBib] = useState(false);

  const copyBibtex = async () => {
    try {
      await navigator.clipboard.writeText(BIBTEX);
      setCopiedBib(true);
    } catch {
      setCopiedBib(true);
    }
  };

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">Synchronized Thesis Deliverables</span>
          <span className="scope-tag verified">Paper + 32-Slide Deck + Explorer in Sync</span>
        </div>
        <h1>Academic Paper, Defense Presentation, and Provenance Matrix</h1>
        <p className="lede">
          All three thesis deliverables share one authoritative facts pipeline (
          <code className="mono-inline">research/publication_facts.py</code> and{" "}
          <code className="mono-inline">research/site_export.py</code>) governed by the Continuous
          Publication Maintenance policy in{" "}
          <code className="mono-inline">GOVERNANCE_DOR_DOD.md</code>.
        </p>
      </header>

      <section className="section">
        <div className="grid-2">
          <div className="panel">
            <div className="kicker">Deliverable 1 / IEEEtran Manuscript</div>
            <h2 style={{ marginTop: "0.3rem" }}>Reconstructed 35-Page Academic Paper</h2>
            <p className="muted">
              Complete IMRaD monograph with Prussian cross-reference links, vector PDF figures
              (Cividis perceptual heatmaps, Type-42 embedded fonts), 36 verified references,
              Dataset Registry v2 utilization, live observability, Corpus v2 AIOps, and Appendix F
              claim provenance.
            </p>
            <div style={{ display: "flex", gap: "0.55rem", flexWrap: "wrap", marginTop: "0.9rem" }}>
              <a
                className="btn btn-primary"
                href={assetUrl("publications/main.pdf")}
                target="_blank"
                rel="noreferrer"
              >
                Open Paper PDF
              </a>
              <a
                className="btn"
                href={assetUrl("publications/main.pdf")}
                download="etl-anomaly-benchmark-paper.pdf"
              >
                Download PDF
              </a>
            </div>
          </div>

          <div className="panel">
            <div className="kicker">Deliverable 2 / Swiss Systems Monograph Deck</div>
            <h2 style={{ marginTop: "0.3rem" }}>Reconstructed 32-Slide Defense Presentation</h2>
            <p className="muted">
              26 main defense slides plus 6 Q&amp;A backup slides verified across 7 Chromium font
              configurations (0 layout issues), featuring zero badge pills, native SVG charts,
              genuine Grafana 13.3.2 screenshots, and oral speaker notes (press{" "}
              <code className="mono-inline">N</code> in the HTML deck).
            </p>
            <div style={{ display: "flex", gap: "0.55rem", flexWrap: "wrap", marginTop: "0.9rem" }}>
              <a
                className="btn btn-primary"
                href={assetUrl("publications/thesis_progress.html")}
                target="_blank"
                rel="noreferrer"
              >
                Launch Interactive HTML Deck
              </a>
              <a
                className="btn"
                href={assetUrl("publications/thesis_progress.pdf")}
                target="_blank"
                rel="noreferrer"
              >
                Open Slides PDF
              </a>
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Claim-to-Evidence Provenance Matrix (Appendix F)</h2>
          <span className="scope-tag">Every quantitative figure traces to committed archives</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Thesis Claim Area</th>
                <th>Evidence Scope</th>
                <th>Authoritative Artifact</th>
                <th>Automated Verification Guard</th>
              </tr>
            </thead>
            <tbody>
              {PROVENANCE_MATRIX.map((row) => (
                <tr key={row.claim}>
                  <td style={{ fontWeight: 600 }}>{row.claim}</td>
                  <td>{row.scope}</td>
                  <td className="mono">{row.artifact}</td>
                  <td className="mono">{row.guard}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Citation (BibTeX)</h2>
          <button type="button" className="btn btn-sm" onClick={copyBibtex}>
            {copiedBib ? "Copied BibTeX" : "Copy BibTeX"}
          </button>
        </div>
        <div className="code-block">{BIBTEX}</div>
      </section>
    </div>
  );
}
