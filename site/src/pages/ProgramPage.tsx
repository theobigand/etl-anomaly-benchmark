import { useMemo, useState } from "react";
import type { SiteBundle } from "../types";

const DISPOSITION_LABELS: Record<string, string> = {
  pilot_evidence: "Pilot evidence",
  exploratory_evaluation_e1: "Evaluated in the first study",
  exploratory_evaluation_e2: "Run in the second study (structural protocols)",
  exploratory_evaluation_e3: "Evaluated in the third study",
  exploratory_evaluation_e4: "Evaluated in the fourth study",
  attempted_without_result: "Attempted, no result",
  represented_by_cluster_sibling: "Cluster already represented",
  reserved_holdout: "Reserved for confirmation (unexposed)",
  reserved_outcome_exposed: "Unevaluated, outcome-exposed (not confirmatory)",
  prior_evidence_exposed: "Outcome already exposed",
  excluded_with_evidence: "Excluded with evidence",
  descriptive_profile_only: "Descriptive profile only",
  planned_exploratory_structural: "Planned structural study",
};

function armLabel(arm: string): string {
  const [, op, sev] = arm.split("|");
  if (op === "registered") return "registered outlier rule (proxy label)";
  return op === "scale" ? `scale x${Number(sev)}` : `shift ${Number(sev)} SD`;
}

export function ProgramPage({ bundle }: { bundle: SiteBundle }) {
  const { matrix, e3_recurrence: arms, other_sources_recurrence: otherArms, batch_pilot: pilot } =
    bundle.program;
  const [filter, setFilter] = useState("ALL");
  const rows = useMemo(
    () => matrix.rows.filter((r) => filter === "ALL" || r.disposition === filter),
    [matrix.rows, filter],
  );

  return (
    <main className="main">
      <p className="kicker">Exploratory program (coverage matrix of 2026-12-06)</p>
      <h1>Group Coverage and Recurrence Between the First and Third Exploratory Studies</h1>
      <p className="muted">
        {matrix.groups} provenance groups in {matrix.clusters} clusters; each group has exactly one
        disposition. The cluster is the unit of inference. Evidence class: controlled injected
        faults in real tables, plus one proxy-labelled arm (each table's registered outlier rule);
        no natural or incident labels. Exploratory evidence: no confirmatory claim.
      </p>

      <section aria-labelledby="program-counts">
        <h2 id="program-counts">Groups by disposition</h2>
        <table>
          <thead>
            <tr>
              <th>Disposition</th>
              <th>Groups</th>
              <th>Clusters</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(matrix.counts).map(([name, count]) => (
              <tr key={name}>
                <td>{DISPOSITION_LABELS[name] ?? name}</td>
                <td>{count}</td>
                <td>{matrix.clusters_by_disposition[name]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section aria-labelledby="program-recurrence">
        <h2 id="program-recurrence">Rule minus ML recall, first against third study (1% budget)</h2>
        <table>
          <thead>
            <tr>
              <th>Arm</th>
              <th>First study mean [95% interval]</th>
              <th>Third study mean [95% interval]</th>
              <th>Same sign</th>
            </tr>
          </thead>
          <tbody>
            {arms.map((a) => (
              <tr key={a.arm}>
                <td>{armLabel(a.arm)}</td>
                <td>
                  {a.mean_old.toFixed(3)} [{a.ci_old[0].toFixed(3)}, {a.ci_old[1].toFixed(3)}] (n =
                  {a.n_old} clusters)
                </td>
                <td>
                  {a.mean_new.toFixed(3)} [{a.ci_new[0].toFixed(3)}, {a.ci_new[1].toFixed(3)}] (n =
                  {a.n_new} clusters)
                </td>
                <td>{a.same_sign ? "yes" : "no"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted">
          Unadjusted bootstrap intervals; the third study comes from one curator. After Holm
          correction over the five arms only the registered outlier rule and scale x30 are distinguishable from zero.
        </p>
      </section>

      <section aria-labelledby="program-other-sources">
        <h2 id="program-other-sources">Rule minus ML recall on newly acquired tables from other sources, first study against the new tables (1% budget)</h2>
        <table>
          <thead>
            <tr>
              <th>Arm</th>
              <th>First study mean [95% interval]</th>
              <th>New tables mean [95% interval]</th>
              <th>Same sign</th>
            </tr>
          </thead>
          <tbody>
            {otherArms.map((a) => (
              <tr key={a.arm}>
                <td>{armLabel(a.arm)}</td>
                <td>
                  {a.mean_old.toFixed(3)} [{a.ci_old[0].toFixed(3)}, {a.ci_old[1].toFixed(3)}] (n =
                  {a.n_old} clusters)
                </td>
                <td>
                  {a.mean_new.toFixed(3)} [{a.ci_new[0].toFixed(3)}, {a.ci_new[1].toFixed(3)}] (n =
                  {a.n_new} clusters)
                </td>
                <td>{a.same_sign ? "yes" : "no"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted">
          Unadjusted bootstrap intervals; most new tables have no stated origin, so clusters are
          distinct tables, not shown to be independent curation processes. Every difference from the
          first panel has an interval that includes zero: no replication is claimed.
        </p>
      </section>

      <section aria-labelledby="program-batch-pilot">
        <h2 id="program-batch-pilot">Batch-level variance pilot (sizing)</h2>
        <p>
          Controlled injected faults only. {pilot.clusters} clusters; mean recall contrast{" "}
          {pilot.mean.toFixed(3)} (95% interval {pilot.mean_interval[0].toFixed(3)} to{" "}
          {pilot.mean_interval[1].toFixed(3)}; without the{" "}
          {pilot.clusters - pilot.unexposed_clusters} exposed clusters: {pilot.unexposed_clusters}{" "}
          clusters, mean {pilot.unexposed_mean.toFixed(3)}), constraint rules minus isolation
          forest, 5% budget; between-cluster SD {pilot.sigma.toFixed(3)} (95%
          interval {pilot.sigma_interval[0].toFixed(3)} to {pilot.sigma_interval[1].toFixed(3)}).
          A confirmatory contrast of 0.05 would need {pilot.required_at_estimate} clusters at the
          estimate and {pilot.required_at_upper} at the upper end, against {pilot.clusters_left}{" "}
          left.{" "}
          {pilot.confirmatory_supported
            ? "The rule supports a confirmatory batch study."
            : "The registered rule records that a confirmatory batch contrast is not supported in this stratum; the batch study stays exploratory."}
        </p>
        <p className="muted">
          Achieved false-alert rates differ between detectors (constraint rules{" "}
          {pilot.false_alert_rate.constraint_rules.toFixed(2)}, isolation forest{" "}
          {pilot.false_alert_rate.isolation_forest.toFixed(2)}), so the contrast is not a ranking.
        </p>
      </section>

      <section aria-labelledby="program-groups">
        <h2 id="program-groups">Group matrix</h2>
        <label>
          Disposition{" "}
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="ALL">All</option>
            {Object.keys(matrix.counts).map((name) => (
              <option key={name} value={name}>
                {DISPOSITION_LABELS[name] ?? name}
              </option>
            ))}
          </select>
        </label>
        <p className="muted">{rows.length} groups shown</p>
        <table>
          <thead>
            <tr>
              <th>Group</th>
              <th>Disposition</th>
              <th>Cluster</th>
              <th>Curator</th>
              <th>Units</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.group}>
                <td>{r.group}</td>
                <td>{DISPOSITION_LABELS[r.disposition] ?? r.disposition}</td>
                <td>{r.cluster}</td>
                <td>{r.curator}</td>
                <td>{r.units}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}
