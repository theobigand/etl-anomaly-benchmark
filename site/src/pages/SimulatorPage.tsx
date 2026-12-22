import { useMemo, useState } from "react";
import { runBatchSimulation, type FaultKind, type SimSchema } from "../lib/simulator";

const FAULT_OPTIONS: Array<{ value: FaultKind; label: string }> = [
  { value: "missing", label: "Missing values (null cell)" },
  { value: "duplicate", label: "Exact duplicates (repeated record)" },
  { value: "univariate", label: "Univariate outliers (single-column spike)" },
  { value: "multivariate", label: "Multivariate outliers (broken correlation)" },
  { value: "drift", label: "Temporal drift (trailing batch shift)" },
  { value: "invalid", label: "Invalid formats (domain + sentinel)" },
];

export function SimulatorPage() {
  const [schema, setSchema] = useState<SimSchema>("customers");
  const [fault, setFault] = useState<FaultKind>("multivariate");
  const [severity, setSeverity] = useState<number>(1.0);
  const [contamination, setContamination] = useState<number>(0.1);
  const [seed, setSeed] = useState<number>(42);
  const [onlyFaults, setOnlyFaults] = useState<boolean>(false);

  const sim = useMemo(
    () => runBatchSimulation({ schema, seed, fault, severity, contamination }),
    [schema, seed, fault, severity, contamination],
  );

  const displayedRows = onlyFaults
    ? sim.rows.filter((r) => r.isFault)
    : sim.rows.filter((r, i) => r.isFault || i < 16).slice(0, 26);

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">Interactive Client-Side Playground / Deterministic Seeded PRNG</span>
          <span className="scope-tag">Synthetic Demonstration Only</span>
        </div>
        <h1>ETL Batch Fault Injection and Detector Family Simulator</h1>
        <p className="lede">
          Illustrate the questions behind RQ2 and RQ3 with a toy generator in your browser. Inject one of
          the six ETL fault classes at varying severity and operating-point contamination, and
          compare how declarative rules, deduplication, statistical fences, multivariate scoring,
          and windowed drift monitors respond on identical rows.
        </p>
      </header>

      <section className="section">
        <div className="controls-bar">
          <div className="field">
            <label htmlFor="sim-schema">Synthetic Schema</label>
            <select
              id="sim-schema"
              value={schema}
              onChange={(e) => setSchema(e.target.value as SimSchema)}
            >
              <option value="customers">Customer table</option>
              <option value="transactions">Card transactions</option>
              <option value="sensors">Sensor readings</option>
            </select>
          </div>
          <div className="field" style={{ minWidth: "240px" }}>
            <label htmlFor="sim-fault">Injected Fault Class</label>
            <select
              id="sim-fault"
              value={fault}
              onChange={(e) => setFault(e.target.value as FaultKind)}
            >
              {FAULT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="sim-sev">Severity: {severity.toFixed(1)}x</label>
            <input
              id="sim-sev"
              type="range"
              min="0.5"
              max="4"
              step="0.5"
              value={severity}
              onChange={(e) => setSeverity(Number(e.target.value))}
            />
          </div>
          <div className="field">
            <label htmlFor="sim-contam">Contamination: {(contamination * 100).toFixed(1)}%</label>
            <input
              id="sim-contam"
              type="range"
              min="0.02"
              max="0.25"
              step="0.01"
              value={contamination}
              onChange={(e) => setContamination(Number(e.target.value))}
            />
          </div>
          <div className="field" style={{ minWidth: "96px" }}>
            <label htmlFor="sim-seed">Seed</label>
            <input
              id="sim-seed"
              type="number"
              min={1}
              max={999}
              value={seed}
              onChange={(e) => setSeed(Math.max(1, Number(e.target.value) || 42))}
            />
          </div>
        </div>

        <div className="grid-asym">
          <div>
            <div className="section-head">
              <h2>Detector Family Response ({sim.faultRows} injected / {sim.totalRows} rows)</h2>
              <span className="scope-tag">Train-only reference on first 60 rows</span>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Family</th>
                    <th>Mechanism</th>
                    <th className="num">Recall</th>
                    <th className="num">Precision</th>
                    <th className="num">Clean FPR</th>
                    <th>Role</th>
                  </tr>
                </thead>
                <tbody>
                  {sim.evaluations.map((ev) => (
                    <tr key={ev.family}>
                      <td style={{ fontWeight: 600 }}>{ev.family}</td>
                      <td>{ev.detector}</td>
                      <td className={`num ${ev.recall >= 0.8 ? "cell-best" : ""}`}>
                        {ev.recall.toFixed(2)}
                      </td>
                      <td className="num">{ev.precision.toFixed(2)}</td>
                      <td className={`num ${ev.cleanFpr > 0.15 ? "cell-warn" : ""}`}>
                        {(ev.cleanFpr * 100).toFixed(1)}%
                      </td>
                      <td className="mono">{ev.verdict}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="callout" style={{ marginTop: "0.9rem" }}>
              <p>
                <strong>Interactive takeaway:</strong> try switching from <em>Missing values</em> to{" "}
                <em>Multivariate outliers</em> and <em>Temporal drift</em>. In this toy generator no single
                family detects all six classes; this illustrates, and does not test, the benchmark
                result. Raising contamination increases recall
                while inflating clean-row false alarms.
              </p>
            </div>
          </div>

          <div className="panel">
            <h3>Joint Distribution Scatter (x1 vs. x2)</h3>
            <div className="svg-wrap" style={{ marginTop: "0.5rem" }}>
              <svg
                viewBox="0 0 360 240"
                role="img"
                aria-label="Scatter plot of clean rows versus injected fault rows"
              >
                {(() => {
                  const pts = sim.rows.filter((r) => r.x1 !== null && r.x2 !== null);
                  const xs = pts.map((r) => r.x1 as number);
                  const ys = pts.map((r) => r.x2 as number);
                  const minX = Math.min(...xs);
                  const maxX = Math.max(...xs);
                  const minY = Math.min(...ys);
                  const maxY = Math.max(...ys);
                  const sx = (v: number) => 28 + ((v - minX) / Math.max(1e-6, maxX - minX)) * 310;
                  const sy = (v: number) => 210 - ((v - minY) / Math.max(1e-6, maxY - minY)) * 185;
                  return (
                    <>
                      <rect
                        x="24"
                        y="18"
                        width="320"
                        height="198"
                        fill="none"
                        stroke="var(--hair-strong)"
                      />
                      {pts.map((r) => (
                        <circle
                          key={r.rowId}
                          cx={sx(r.x1 as number)}
                          cy={sy(r.x2 as number)}
                          r={r.isFault ? 5 : 3}
                          fill={r.isFault ? "var(--vermilion)" : "var(--prussian)"}
                          opacity={r.isFault ? 0.95 : 0.45}
                        />
                      ))}
                      <text x="184" y="234" textAnchor="middle" fill="currentColor" fontSize="11">
                        feature x1 (blue = nominal, vermilion = injected fault)
                      </text>
                    </>
                  );
                })()}
              </svg>
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Batch Sample Preview ({displayedRows.length} rows shown)</h2>
          <button
            type="button"
            className={`btn btn-sm ${onlyFaults ? "active-tab" : ""}`}
            onClick={() => setOnlyFaults((v) => !v)}
          >
            {onlyFaults ? "Showing Injected Faults Only" : "Show Injected Faults Only"}
          </button>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th className="num">Row</th>
                <th>Entity</th>
                <th className="num">x1</th>
                <th className="num">x2</th>
                <th>Code</th>
                <th>Status / Fault Mechanism</th>
              </tr>
            </thead>
            <tbody>
              {displayedRows.map((row) => (
                <tr key={row.rowId} className={row.isFault ? "row-fault" : ""}>
                  <td className="num">{row.rowId}</td>
                  <td className="mono">{row.entity}</td>
                  <td className="num">{row.x1 === null ? "NULL" : row.x1.toFixed(2)}</td>
                  <td className="num">{row.x2 === null ? "NULL" : row.x2.toFixed(2)}</td>
                  <td className="mono">{row.code}</td>
                  <td>{row.faultNote}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
