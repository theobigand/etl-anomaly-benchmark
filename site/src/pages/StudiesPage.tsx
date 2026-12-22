import { useState } from "react";
import type { InventoryRow, SiteBundle, StudyEntry } from "../types";

const fmt = (x: number) => (x >= 0 ? "+" : "") + x.toFixed(3);

function Execution({ study }: { study: StudyEntry }) {
  const e = study.execution;
  if (study.stored_runs)
    return <p>Post-hoc analysis of {study.stored_runs} stored runs; no new run was made.</p>;
  if (!e) return <p className="muted">Not yet executed or analysed: design and registration only.</p>;
  return (
    <p>
      {e.planned} planned runs, {e.attempts} attempts, {e.completed} completed and {e.timed_out} timed
      out by the status of the last attempt, {e.stored_results} stored results
      {e.without_result ? ` (${e.without_result} planned runs have none and count as failures)` : ""}.
    </p>
  );
}

function ContrastTable({ study }: { study: StudyEntry }) {
  const [arm, setArm] = useState("all");
  const arms = Array.from(new Set(study.contrasts.map((c) => c.arm)));
  const rows = study.contrasts.filter((c) => arm === "all" || c.arm === arm);
  if (!study.contrasts.length) return null;
  return (
    <div className="table-wrap">
      <label>
        Arm{" "}
        <select value={arm} onChange={(ev) => setArm(ev.target.value)} aria-label={`Arm of ${study.title}`}>
          <option value="all">all arms</option>
          {arms.map((a) => (
            <option key={a} value={a}>
              {a}
            </option>
          ))}
        </select>
      </label>
      <table>
        <thead>
          <tr>
            <th>Contrast</th>
            <th>Arm</th>
            <th>Mean</th>
            <th>Interval</th>
            <th>Tables</th>
            <th>Reading</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((c, i) => (
            <tr key={`${c.label}-${c.arm}-${i}`}>
              <td>{c.label}</td>
              <td>{c.arm}</td>
              <td>{fmt(c.mean)}</td>
              <td>
                [{fmt(c.lo)}, {fmt(c.hi)}] <span className="muted">{c.interval}</span>
              </td>
              <td>{c.n ?? ""}</td>
              <td>{c.reading ?? ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CostTable({ study }: { study: StudyEntry }) {
  if (!study.per_detector.length) return null;
  const arms = Array.from(
    new Set(study.per_detector.flatMap((d) => Object.keys(d.recall_by_arm ?? {}))),
  );
  const timed = study.per_detector.some((d) => d.median_seconds != null);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Detector</th>
            {arms.map((a) => (
              <th key={a}>{study.value_label ?? "Recall"}, {a}</th>
            ))}
            {timed && (
              <>
                <th>Median seconds</th>
                <th>Slowest run (s)</th>
                <th>Median memory (MB)</th>
              </>
            )}
          </tr>
        </thead>
        <tbody>
          {study.per_detector.map((d) => (
            <tr key={d.detector}>
              <td>{d.detector}</td>
              {arms.map((a) => (
                <td key={a}>{d.recall_by_arm?.[a]?.toFixed(3) ?? ""}</td>
              ))}
              {timed && (
                <>
                  <td>{d.median_seconds?.toFixed(2) ?? ""}</td>
                  <td>{d.max_seconds?.toFixed(0) ?? ""}</td>
                  <td>{d.median_rss_mb?.toFixed(0) ?? ""}</td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Study({ study }: { study: StudyEntry }) {
  const id = `study-${study.key}`;
  return (
    <section aria-labelledby={id}>
      <h2 id={id}>{study.title}</h2>
      <p className="muted">
        Evidence class: {study.evidence_class}; status: {study.status}. Registration{" "}
        <code>{study.registration}</code>
        {study.results ? (
          <>
            ; results <code>{study.results}</code>
          </>
        ) : null}
        {study.spec_sha256 ? <>; spec digest <code>{study.spec_sha256.slice(0, 12)}</code></> : null}.
      </p>
      <p>{study.question}</p>
      <p>
        {study.design.tables} {study.design.tables === 1 ? "dataset" : "tables"}; arms: {study.design.arms.join(", ")}; detectors:{" "}
        {study.design.detectors.length ? study.design.detectors.join(", ") : "see registration"};
        {study.design.owner_seed === null ? "" : `owner seed ${study.design.owner_seed}.`}
      </p>
      <Execution study={study} />
      <ContrastTable study={study} />
      <CostTable study={study} />
      <ul>
        {study.limitations.map((l) => (
          <li key={l}>{l}</li>
        ))}
      </ul>
    </section>
  );
}

function Inventory({ rows, gaps }: { rows: InventoryRow[]; gaps: Record<string, number> }) {
  const [family, setFamily] = useState("all");
  const families = Array.from(new Set(rows.map((r) => r.family)));
  const shown = rows.filter((r) => family === "all" || r.family === family);
  return (
    <section aria-labelledby="inventory">
      <h2 id="inventory">Detector inventory ({rows.length} registered)</h2>
      <p className="muted">
        Generated from the source code and the registry; each gap is a fact checked by a test.
        Counts: {Object.entries(gaps).map(([k, v]) => `${k}: ${v}`).join("; ")}.
      </p>
      <label>
        Family{" "}
        <select value={family} onChange={(ev) => setFamily(ev.target.value)} aria-label="Detector family">
          <option value="all">all families</option>
          {families.map((f) => (
            <option key={f} value={f}>
              {f}
            </option>
          ))}
        </select>
      </label>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Detector</th>
              <th>Family</th>
              <th>Kind</th>
              <th>Studies in the executor</th>
              <th>Gaps</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.detector}>
                <td>{r.detector}</td>
                <td>{r.family}</td>
                <td>{r.kind}</td>
                <td>{r.executor_studies.length}</td>
                <td>{r.gaps.join("; ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function StudiesPage({ bundle }: { bundle: SiteBundle }) {
  const { studies, inventory } = bundle.program;
  return (
    <main className="main">
      <p className="kicker">Exploratory studies, 2026-12-20 to 2026-12-23</p>
      <h1>Protocols, Arms, Contrasts, Costs and Failures of the Exploratory Studies</h1>
      <p className="muted">
        Each study lists its registration, design, run counts by outcome, contrasts with their
        intervals and the limits stated in advance. All studies are exploratory; each card names its evidence class, and most use injected faults: none
        supports a confirmatory claim, and none opened the protected reserve. Timings come from a
        machine shared with other jobs and are not isolated measurements.
      </p>
      {studies.map((s) => (
        <Study key={s.key} study={s} />
      ))}
      {inventory ? <Inventory rows={inventory.rows} gaps={inventory.gap_counts} /> : null}
    </main>
  );
}
