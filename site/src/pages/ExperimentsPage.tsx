import { useMemo, useState } from "react";
import { evaluatePilotCapacity } from "../lib/capacity";
import type { SiteBundle } from "../types";

const PROTOCOLS = [
  {
    id: "P-TAB",
    unit: "Row (flat & mixed tabular)",
    featurizer: "TypedTabFeaturizer + TabularConstraints",
    isolation: "70/15/15 split; train-only imputation, median/IQR scaling, one-hot cap",
  },
  {
    id: "P-TS",
    unit: "Time window",
    featurizer: "Windowed temporal statistics + chronological split",
    isolation: "Strict time ordering; zero future leakage into normalization or thresholds",
  },
  {
    id: "P-SEQ",
    unit: "Event sequence",
    featurizer: "Order-preserving session & transition features",
    isolation: "Entity/session grouping prevents sequence fragments crossing partitions",
  },
  {
    id: "P-REL",
    unit: "Relationship / FK join",
    featurizer: "RelationalFeaturizer (quarantines reference_present)",
    isolation: "37/37 relational views verified via additive wave-1 FK supplement",
  },
  {
    id: "P-NEST",
    unit: "Nested JSON/XML path",
    featurizer: "Path-aware structural and leaf distribution features",
    isolation: "No blind flattening; preserves nested path semantics",
  },
];

export function ExperimentsPage({ bundle }: { bundle: SiteBundle }) {
  const { benchmark, facts } = bundle;
  const rd = facts.readiness;
  const pilot = bundle.program.batch_pilot;

  const [pilotSize, setPilotSize] = useState<16 | 24 | 32>(24);
  const [excludeAllExposed, setExcludeAllExposed] = useState<boolean>(true);
  const [comparisonsK, setComparisonsK] = useState<1 | 3>(1);
  const [designEffect, setDesignEffect] = useState<1.0 | 1.3>(1.3);
  const [protoFilter, setProtoFilter] = useState<string>("ALL");

  const cap = useMemo(
    () => evaluatePilotCapacity({ pilotSize, excludeAllExposed, comparisonsK, designEffect }),
    [pilotSize, excludeAllExposed, comparisonsK, designEffect],
  );

  const matrixRows = benchmark.detector_applicability.matrix.filter(
    (row) => protoFilter === "ALL" || row.protocol === protoFilter,
  );

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">Experimental Design / Protocol Engine &amp; Power Analysis</span>
          <span className="scope-tag frozen">
            {rd.detector_cells_technical}/{rd.detector_cells_total} Technical |{" "}
            {rd.detector_cells_approved}/{rd.detector_cells_total} Approved for confirmatory use
          </span>
        </div>
        <h1>Protocol Contracts (P-TAB to P-NEST) and Coupled Pilot Capacity</h1>
        <p className="lede">
          Inspect the five modality-native execution protocols implemented in{" "}
          <code className="mono-inline">research/protocol_engine.py</code> and test the coupled
          statistical capacity trade-offs of the pilot design. Exploratory unit-level runs: see
          Exploratory Studies.
        </p>
      </header>

      <section className="section">
        <div className="section-head">
          <h2>Interactive Coupled Pilot Capacity Calculator</h2>
          <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setPilotSize(24);
                setExcludeAllExposed(true);
                setComparisonsK(1);
                setDesignEffect(1.3);
              }}
            >
              Preset: Option A
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setPilotSize(16);
                setExcludeAllExposed(true);
                setComparisonsK(1);
                setDesignEffect(1.3);
              }}
            >
              Preset: Option B
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setPilotSize(24);
                setExcludeAllExposed(false);
                setComparisonsK(3);
                setDesignEffect(1.3);
              }}
            >
              Preset: Option C
            </button>
          </div>
        </div>

        <div className="controls-bar">
          <div className="field">
            <label htmlFor="cap-pilot">Pilot Panel Size</label>
            <select
              id="cap-pilot"
              value={pilotSize}
              onChange={(e) => setPilotSize(Number(e.target.value) as 16 | 24 | 32)}
            >
              <option value={16}>16 clusters (r = 1.55)</option>
              <option value={24}>24 clusters (r = 1.40)</option>
              <option value={32}>32 clusters (r = 1.33)</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="cap-exp">Outcome Exposure Policy</label>
            <select
              id="cap-exp"
              value={excludeAllExposed ? "57" : "5"}
              onChange={(e) => setExcludeAllExposed(e.target.value === "57")}
            >
              <option value="57">Exclude all 57 exposed clusters (strict)</option>
              <option value="5">Exclude 5 plumbing; stratify 52 prior-study</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="cap-k">Primary Contrasts (k)</label>
            <select
              id="cap-k"
              value={comparisonsK}
              onChange={(e) => setComparisonsK(Number(e.target.value) as 1 | 3)}
            >
              <option value={1}>k = 1 primary contrast</option>
              <option value={3}>k = 3 Bonferroni family</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="cap-de">Design Effect (DE)</label>
            <select
              id="cap-de"
              value={designEffect}
              onChange={(e) => setDesignEffect(Number(e.target.value) as 1.0 | 1.3)}
            >
              <option value={1.0}>DE = 1.0 (unclustered)</option>
              <option value={1.3}>DE = 1.3 (recommended conservative)</option>
            </select>
          </div>
        </div>

        <div className="kpi-strip" aria-live="polite">
          <div className="kpi-item">
            <span className="kpi-num prussian">{cap.holdoutAvailable}</span>
            <span className="kpi-label">Floor-meeting holdout clusters available</span>
          </div>
          <div className="kpi-item">
            <span className="kpi-num">{cap.requiredClusters}</span>
            <span className="kpi-label">
              Clusters required (Delta = 0.05, power 0.80, sigma = 0.10). Sigma is a planning
              assumption; the batch pilot, a different contrast, estimated{" "}
              {pilot.sigma.toFixed(2)} (95% interval {pilot.sigma_interval[0].toFixed(2)} to{" "}
              {pilot.sigma_interval[1].toFixed(2)}).
            </span>
          </div>
          <div className="kpi-item">
            <span className={`kpi-num ${cap.feasible ? "teal" : "vermilion"}`}>
              {cap.margin >= 0 ? `+${cap.margin}` : cap.margin}
            </span>
            <span className="kpi-label">
              {cap.feasible ? "FEASIBLE holdout cluster margin" : "INFEASIBLE cluster deficit"}
            </span>
          </div>
          <div className="kpi-item">
            <span className="kpi-num">{cap.planningRatio.toFixed(2)}</span>
            <span className="kpi-label">{cap.matchedOption}</span>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Five Modality-Native Protocols (protocol_engine.py)</h2>
          <span className="scope-tag">Fail-closed freeze gate enforced</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Protocol</th>
                <th>Experimental Unit</th>
                <th>Featurizer &amp; Constraints</th>
                <th>Leakage &amp; Structural Guard</th>
                <th>Readiness Status</th>
              </tr>
            </thead>
            <tbody>
              {PROTOCOLS.map((p) => {
                const cells = benchmark.detector_applicability.matrix.filter(
                  (row) => row.protocol === p.id,
                );
                const ready = cells.filter((row) => row.technical !== "not_applicable").length;
                const approved = cells.filter((row) => row.scientific === "approved").length;
                return (
                <tr key={p.id}>
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {p.id}
                  </td>
                  <td>{p.unit}</td>
                  <td>{p.featurizer}</td>
                  <td>{p.isolation}</td>
                  <td>
                    {ready}/{cells.length} contracts ready ({cells.length - ready} not applicable);{" "}
                    {approved} approved for confirmatory use
                  </td>
                </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Detector-Unit Applicability Matrix ({matrixRows.length} of 88 cells)</h2>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            {["ALL", "P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST"].map((p) => (
              <button
                key={p}
                type="button"
                className={`btn btn-sm ${protoFilter === p ? "active-tab" : ""}`}
                onClick={() => setProtoFilter(p)}
              >
                {p}
              </button>
            ))}
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Protocol</th>
                <th>Detector</th>
                <th>Family</th>
                <th>Input Representation</th>
                <th>Technical Status</th>
                <th>Confirmatory Approval</th>
              </tr>
            </thead>
            <tbody>
              {matrixRows.map((row, idx) => (
                <tr key={`${row.protocol}-${row.detector}-${idx}`}>
                  <td className="mono">{row.protocol}</td>
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {row.detector}
                  </td>
                  <td>{row.family}</td>
                  <td>{row.representation}</td>
                  <td className={row.technical === "not_applicable" ? "" : "cell-best"}>
                    {row.technical}
                  </td>
                  <td className="cell-warn">{row.scientific}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
