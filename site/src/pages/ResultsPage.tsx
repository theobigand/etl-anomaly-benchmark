import { useState } from "react";
import { cividis, textOnCividis } from "../lib/cividis";
import type { SiteBundle } from "../types";

const FAULT_TYPES = ["missing", "duplicate", "univariate", "multivariate", "drift", "invalid"];

const PRACTITIONER_MAP: Record<
  string,
  { primary: string; secondary: string; caveat: string }
> = {
  missing: {
    primary: "Great Expectations / dbt not-null and schema contracts",
    secondary: "Export six per-run data observability gauges to Prometheus",
    caveat: "On one synthetic table: rules catch 1.00 of anticipated constraints but miss silent multivariate corruption.",
  },
  duplicate: {
    primary: "Deterministic deduplication stage or unique primary-key index",
    secondary: "PostgreSQL warehouse constraint enforcement",
    caveat: "On one synthetic table: statistical and ML row detectors recall at most 0.39 of exact duplicates alone.",
  },
  univariate: {
    primary: "Z-score or IQR bounds (sub-second CPU, transparent audit trail)",
    secondary: "Column-wise classical baselines (ECOD, COPOD, HBOS)",
    caveat: "Wide tables inflate family-wise false alarms (>20% median clean rows for IQR).",
  },
  multivariate: {
    primary: "Isolation Forest plus ECOD/COPOD baseline",
    secondary: "Fit-capped VAE or DIF only when CPU runtime budget permits",
    caveat: "Unsupervised thresholds fail under prevalence shift; monitor realized alert rate.",
  },
  drift: {
    primary: "Dedicated windowed KS / PSI drift monitor calibrated on validation quantiles",
    secondary: "LUNAR only if missed drift outweighs 41% synthetic clean-row false alarms",
    caveat: "Label-free rolling thresholds cannot follow sharp true prevalence jumps.",
  },
  ops: {
    primary: "Hybrid data-quality gauges + OpenTelemetry metrics/traces alerts",
    secondary: "Local TF-IDF historical incident retrieval (0.7719 domain MRR on the synthetic corpus)",
    caveat: "Text-log thresholds calibrated on seen templates drift under unseen phrasing.",
  },
};

export function ResultsPage({ bundle }: { bundle: SiteBundle }) {
  const { benchmark } = bundle;
  const [tableKey, setTableKey] = useState<string>("cardio");
  const [prKey, setPrKey] = useState<string>("cardio");
  const [hoveredCell, setHoveredCell] = useState<string>(
    "Hover or focus any heatmap cell to inspect exact five-seed recall.",
  );
  const [regime, setRegime] = useState<string>("multivariate");

  const activeTable = benchmark.tables[tableKey] ?? [];
  const tableCols = activeTable[0] ? Object.keys(activeTable[0]) : [];
  const prData = benchmark.pr_curves.datasets[prKey];
  const prMethods = prData ? Object.entries(prData.methods).sort((a, b) => b[1].ap - a[1].ap) : [];
  const bestMethod = prMethods[0]?.[0];
  const worstMethod = prMethods[prMethods.length - 1]?.[0];

  const matrixKeys = Object.keys(benchmark.recall_matrix.data);
  const advice = PRACTITIONER_MAP[regime];

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">Plane A / Empirical Benchmark Results (RQ1 to RQ4)</span>
          <span className="scope-tag">Frozen Historical Archives (17 Detectors)</span>
        </div>
        <h1>Empirical Benchmark Tables, PR Curves, Per-Type Matrix, and Decision Guide</h1>
        <p className="lede">
          Archived studies from committed CSV and JSON evidence. On 100 proxy-labelled problems
          (rarest class, not data-quality faults) no detector is clearly ahead; on one synthetic table
          with one injected generator per fault type, recall is specialised by family, and that
          specialisation depends on the generator.
        </p>
      </header>

      <section className="section">
        <div className="section-head">
          <h2>Per-Type Detection Recall Matrix (Cividis Scale, 5 Seeds)</h2>
          <span className="scope-tag" aria-live="polite">
            {hoveredCell}
          </span>
        </div>
        <div className="svg-wrap">
          <svg
            viewBox={`0 0 760 ${44 + matrixKeys.length * 30}`}
            role="img"
            aria-label="Cividis recall heatmap of detectors across six injected fault types on a synthetic table"
          >
            {FAULT_TYPES.map((t, j) => (
              <text
                key={t}
                x={195 + j * 90 + 45}
                y="22"
                textAnchor="middle"
                fill="currentColor"
                fontSize="12"
                fontFamily="monospace"
                fontWeight="600"
              >
                {t}
              </text>
            ))}
            {matrixKeys.map((method, i) => {
              const y = 32 + i * 30;
              return (
                <g key={method}>
                  <text
                    x="185"
                    y={y + 19}
                    textAnchor="end"
                    fill="currentColor"
                    fontSize="12.5"
                    fontWeight="600"
                  >
                    {method}
                  </text>
                  {FAULT_TYPES.map((t, j) => {
                    const val = benchmark.recall_matrix.data[method][t] ?? 0;
                    const bg = cividis(val);
                    const fg = textOnCividis(val);
                    return (
                      <g
                        key={t}
                        tabIndex={0}
                        onMouseEnter={() =>
                          setHoveredCell(`${method} on ${t}: recall = ${val.toFixed(2)}`)
                        }
                        onFocus={() =>
                          setHoveredCell(`${method} on ${t}: recall = ${val.toFixed(2)}`)
                        }
                        style={{ cursor: "pointer" }}
                      >
                        <rect x={196 + j * 90} y={y + 1} width="86" height="27" fill={bg} />
                        <text
                          x={196 + j * 90 + 43}
                          y={y + 19}
                          textAnchor="middle"
                          fill={fg}
                          fontSize="12"
                          fontFamily="monospace"
                          fontWeight="600"
                        >
                          {val.toFixed(2)}
                        </text>
                      </g>
                    );
                  })}
                </g>
              );
            })}
          </svg>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Precision-Recall Curves (Seed {benchmark.pr_curves.seed})</h2>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            {Object.keys(benchmark.pr_curves.datasets).map((k) => (
              <button
                key={k}
                type="button"
                className={`btn btn-sm ${prKey === k ? "active-tab" : ""}`}
                onClick={() => setPrKey(k)}
              >
                {k.replace("_", " ")}
              </button>
            ))}
          </div>
        </div>
        <div className="grid-asym">
          <div className="svg-wrap">
            {prData && (
              <svg
                viewBox="0 0 560 320"
                role="img"
                aria-label={`Precision-recall curves for ${prKey}`}
              >
                <rect
                  x="52"
                  y="16"
                  width="484"
                  height="256"
                  fill="none"
                  stroke="var(--hair-strong)"
                />
                <line
                  x1="52"
                  x2="536"
                  y1={272 - prData.base_rate * 256}
                  y2={272 - prData.base_rate * 256}
                  stroke="var(--ink-muted)"
                  strokeDasharray="5 4"
                />
                {prMethods.map(([name, m]) => {
                  const pts = m.points
                    .map(([r, p]) => `${(52 + r * 484).toFixed(1)},${(272 - p * 256).toFixed(1)}`)
                    .join(" ");
                  const isBest = name === bestMethod;
                  const isWorst = name === worstMethod;
                  return (
                    <polyline
                      key={name}
                      points={pts}
                      fill="none"
                      stroke={
                        isBest
                          ? "var(--prussian)"
                          : isWorst
                            ? "var(--vermilion)"
                            : "var(--ink-muted)"
                      }
                      strokeWidth={isBest ? 2.6 : isWorst ? 2 : 1.1}
                      strokeDasharray={isWorst ? "4 3" : undefined}
                      opacity={isBest || isWorst ? 1 : 0.45}
                    />
                  );
                })}
                <text x="294" y="304" textAnchor="middle" fill="currentColor" fontSize="12">
                  Recall (base rate = {(prData.base_rate * 100).toFixed(2)}%)
                </text>
                <text
                  x="16"
                  y="144"
                  textAnchor="middle"
                  fill="currentColor"
                  fontSize="12"
                  transform="rotate(-90 16 144)"
                >
                  Precision
                </text>
              </svg>
            )}
          </div>
          <div className="panel">
            <h3>Average Precision Ranking ({prKey.replace("_", " ")})</h3>
            <ul style={{ paddingLeft: "1.1rem" }}>
              {prMethods.map(([name, m]) => (
                <li key={name} className="mono-inline" style={{ marginBottom: "0.25rem" }}>
                  <strong>{name}</strong>: AP = {m.ap.toFixed(3)}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Archived Benchmark CSV Tables</h2>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            {Object.keys(benchmark.tables).map((k) => (
              <button
                key={k}
                type="button"
                className={`btn btn-sm ${tableKey === k ? "active-tab" : ""}`}
                onClick={() => setTableKey(k)}
              >
                {k.replace("_", " ")}
              </button>
            ))}
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {tableCols.map((col) => (
                  <th key={col}>{col}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {activeTable.map((row, idx) => (
                <tr key={idx}>
                  {tableCols.map((col) => (
                    <td key={col} className="mono">
                      {row[col]}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Interactive Practitioner Control Recommender</h2>
          <span className="scope-tag">Exploratory suggestion from archived synthetic injection and a synthetic operational corpus; not a verified recommendation</span>
        </div>
        <div className="controls-bar">
          <div className="field" style={{ minWidth: "280px" }}>
            <label htmlFor="prac-regime">Primary ETL Defect or Operational Regime</label>
            <select
              id="prac-regime"
              value={regime}
              onChange={(e) => setRegime(e.target.value)}
            >
              <option value="missing">Missing values</option>
              <option value="duplicate">Exact or primary-key duplicates</option>
              <option value="univariate">Single-column univariate outliers</option>
              <option value="multivariate">Multivariate relational outliers</option>
              <option value="drift">Temporal distribution shift</option>
              <option value="ops">Infrastructure, latency &amp; silent DQ operations</option>
            </select>
          </div>
        </div>
        <div className="grid-3">
          <div className="callout">
            <h3>Recommended Primary Control</h3>
            <p>{advice.primary}</p>
          </div>
          <div className="callout">
            <h3>Secondary / Escalation Control</h3>
            <p>{advice.secondary}</p>
          </div>
          <div className="callout accent">
            <h3>Operating-Point &amp; Drift Caveat</h3>
            <p>{advice.caveat}</p>
          </div>
        </div>
      </section>
    </div>
  );
}
