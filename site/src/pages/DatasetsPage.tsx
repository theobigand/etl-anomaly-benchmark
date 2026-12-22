import { useMemo, useState } from "react";
import type { DatasetGroup, SiteBundle } from "../types";

const COHORT_LABELS: Record<string, string> = {
  unit_pilot_candidate: "Unit Pilot Candidate (Option A)",
  strict_confirmatory_holdout: "Strict Confirmatory Holdout",
  technical_plumbing_calibration: "Technical Plumbing Calibration",
  below_floor_descriptive_or_sensitivity: "Below-Floor Descriptive / Sensitivity",
  outcome_exposed_exploratory: "Outcome-Exposed Exploratory",
};

export function DatasetsPage({ bundle }: { bundle: SiteBundle }) {
  const { datasets, facts } = bundle;
  const rd = facts.readiness;

  const [query, setQuery] = useState("");
  const [catFilter, setCatFilter] = useState("ALL");
  const [protoFilter, setProtoFilter] = useState("ALL");
  const [cohortFilter, setCohortFilter] = useState("ALL");
  const [exposedFilter, setExposedFilter] = useState("ALL");
  const [selectedGroup, setSelectedGroup] = useState<DatasetGroup | null>(null);

  const categories = ["ALL", "C1", "C2a", "C2b", "C3", "C4", "C5", "C6"];
  const protocols = ["ALL", "P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST"];
  const cohorts = ["ALL", ...Object.keys(datasets.allocation_strategy.cohorts)];

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return datasets.groups.filter((g) => {
      if (catFilter !== "ALL" && !g.categories.includes(catFilter)) return false;
      if (protoFilter !== "ALL" && !g.protocols.includes(protoFilter)) return false;
      if (cohortFilter !== "ALL" && g.allocation_role !== cohortFilter) return false;
      if (exposedFilter === "exposed" && !g.outcome_exposed) return false;
      if (exposedFilter === "unexposed" && g.outcome_exposed) return false;
      if (!q) return true;
      return (
        g.group_id.toLowerCase().includes(q) ||
        g.cluster_id.toLowerCase().includes(q) ||
        g.domain.toLowerCase().includes(q) ||
        g.generating_system.toLowerCase().includes(q) ||
        g.curator.toLowerCase().includes(q)
      );
    });
  }, [datasets.groups, query, catFilter, protoFilter, cohortFilter, exposedFilter]);

  const exposedGroups = datasets.groups.filter((g) => g.outcome_exposed).length;

  const funnelRows = [
    { label: "Acquired provenance groups", value: rd.groups_acquired, color: "#334155", note: "" },
    {
      label: "Structurally compatible",
      value: rd.groups_structurally_compatible,
      color: "var(--prussian)",
      note: "",
    },
    {
      label: "Dry-run & protocol runner ready",
      value: rd.groups_technically_executable,
      color: "#1d4ed8",
      note: `(${rd.participations_dry_run_passed}/${rd.participations_dry_run_total} dry runs; ${rd.relational_views_verified}/37 rel.)`,
    },
    {
      label: "Approved on temporal_batch",
      value: rd.groups_executable,
      color: "var(--teal)",
      note: "(registered protocol)",
    },
    {
      label: "Confirmatory runs",
      value: rd.groups_executed,
      color: "#94a3b8",
      note: "(confirmatory freeze)",
    },
  ];

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">Dataset Registry v2 / 235 Provenance Groups</span>
          <span className="scope-tag frozen">Engineering Ready: {rd.groups_technically_executable}/{rd.groups_acquired} | Confirmatory
            runs: {rd.groups_executed}/{rd.groups_acquired}</span>
        </div>
        <h1>Corpus Utilization, 12-State Readiness, and 235-Group Explorer</h1>
        <p className="lede">
          Every acquired provenance group across flat tabular (C1/C2), time-series (C3), event
          sequence (C4), relational (C5), and nested (C6) structures is audited here without
          collapsing engineering execution readiness into scientific approval.
        </p>
      </header>

      <section className="section">
        <div className="grid-asym">
          <div className="panel">
            <h3>Engineering Readiness vs. Scientific Authorization</h3>
            <div className="svg-wrap" style={{ marginTop: "0.65rem" }}>
              <svg
                viewBox="0 0 700 230"
                role="img"
                aria-label="Horizontal funnel showing 235 technically executable groups versus 47 batch-approved and 0 confirmatory runs"
              >
                {funnelRows.map((row, idx) => {
                  const y = 14 + idx * 35;
                  const bw = Math.max(4, (row.value / 260) * 195);
                  return (
                    <g key={row.label}>
                      <text
                        x="206"
                        y={y + 17}
                        textAnchor="end"
                        fill="currentColor"
                        fontSize="12.5"
                      >
                        {row.label}
                      </text>
                      <rect x="216" y={y + 3} width={bw} height="20" fill={row.color} />
                      <text
                        x={224 + bw}
                        y={y + 17}
                        fill="currentColor"
                        fontSize="12"
                        fontFamily="monospace"
                        fontWeight="600"
                      >
                        {row.value} {row.note}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>
            <p className="muted" style={{ marginTop: "0.55rem" }}>
              {rd.groups_exploratory_evaluated} groups were evaluated in exploratory studies (see
              Exploratory Program). {rd.clusters_outcome_exposed} of {rd.clusters_total} clusters
              are outcome-exposed. Single remaining dry-run failure across all 246 participations:{" "}
              <code className="mono-inline">openalex</code> C6/P-NEST (
              <code className="mono-inline">no_table</code> under frozen manifest);{" "}
              <code className="mono-inline">openalex</code> passes C5/P-REL.
            </p>
          </div>

          <div className="panel">
            <h3>Disjoint Five-Cohort Allocation (231 Clusters)</h3>
            <div className="table-wrap" style={{ marginTop: "0.65rem" }}>
              <table>
                <thead>
                  <tr>
                    <th>Prospective Cohort</th>
                    <th className="num">Clusters</th>
                    <th className="num">Groups</th>
                    <th className="num">Batch</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(datasets.allocation_strategy.cohorts).map(([key, c]) => (
                    <tr
                      key={key}
                      className="clickable"
                      onClick={() => setCohortFilter(cohortFilter === key ? "ALL" : key)}
                    >
                      <td>{COHORT_LABELS[key] ?? key}</td>
                      <td className="num">{c.clusters}</td>
                      <td className="num">{c.groups}</td>
                      <td className="num">{c.temporal_batch_overlap_groups}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="muted" style={{ marginTop: "0.55rem" }}>
              Click any cohort row above to filter the 235-group registry table below.
            </p>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>
            Authoritative Registry Ledger ({filtered.length} of {datasets.groups.length} groups)
          </h2>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => {
              setQuery("");
              setCatFilter("ALL");
              setProtoFilter("ALL");
              setCohortFilter("ALL");
              setExposedFilter("ALL");
            }}
          >
            Reset Filters
          </button>
        </div>

        <div className="controls-bar">
          <div className="field" style={{ flex: "1 1 220px" }}>
            <label htmlFor="ds-search">Search group, cluster, domain, or source</label>
            <input
              id="ds-search"
              type="search"
              placeholder="e.g. openalex, finance, sensor, C5..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="ds-cat">Category</label>
            <select id="ds-cat" value={catFilter} onChange={(e) => setCatFilter(e.target.value)}>
              {categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="ds-proto">Protocol</label>
            <select
              id="ds-proto"
              value={protoFilter}
              onChange={(e) => setProtoFilter(e.target.value)}
            >
              {protocols.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="ds-cohort">Allocation Cohort</label>
            <select
              id="ds-cohort"
              value={cohortFilter}
              onChange={(e) => setCohortFilter(e.target.value)}
            >
              {cohorts.map((c) => (
                <option key={c} value={c}>
                  {c === "ALL" ? "All cohorts" : COHORT_LABELS[c] ?? c}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="ds-exp">Exposure Hygiene</label>
            <select
              id="ds-exp"
              value={exposedFilter}
              onChange={(e) => setExposedFilter(e.target.value)}
            >
              <option value="ALL">All ({datasets.groups.length})</option>
              <option value="unexposed">Unexposed only ({datasets.groups.length - exposedGroups} groups)</option>
              <option value="exposed">Outcome-exposed ({exposedGroups} groups)</option>
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Group ID</th>
                <th>Categories</th>
                <th>Protocols</th>
                <th>Domain / Curator</th>
                <th>Cohort</th>
                <th>Exposure</th>
                <th>Tech. Ready</th>
                <th>Approved</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((g) => (
                <tr
                  key={g.group_id}
                  className="clickable"
                  onClick={() => setSelectedGroup(g)}
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      setSelectedGroup(g);
                    }
                  }}
                >
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {g.group_id}
                  </td>
                  <td className="mono">{g.categories.join(", ")}</td>
                  <td className="mono">{g.protocols.join(", ")}</td>
                  <td>
                    {g.domain} <span className="muted">({g.curator})</span>
                  </td>
                  <td>{COHORT_LABELS[g.allocation_role] ?? g.allocation_role}</td>
                  <td className={g.outcome_exposed ? "cell-warn" : ""}>
                    {g.outcome_exposed ? "Exposed" : "Unexposed"}
                  </td>
                  <td className="cell-best">{g.technically_executable ? "Ready" : "Blocked"}</td>
                  <td className="mono">{g.scientifically_approved ? "Batch" : "Frozen"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {selectedGroup && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label={`Dataset details for ${selectedGroup.group_id}`}
          onClick={() => setSelectedGroup(null)}
        >
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="header-meta">
              <span className="kicker">
                Provenance Group: {selectedGroup.group_id} (Cluster: {selectedGroup.cluster_id})
              </span>
              <button type="button" className="btn btn-sm" onClick={() => setSelectedGroup(null)}>
                Close
              </button>
            </div>
            <h2>{selectedGroup.generating_system}</h2>
            <p className="muted">
              Domain: <strong>{selectedGroup.domain}</strong> | Curator:{" "}
              <strong>{selectedGroup.curator}</strong> | Schema family:{" "}
              <strong>{selectedGroup.schema_family}</strong>
            </p>
            <div className="grid-2" style={{ marginTop: "1rem" }}>
              <div>
                <h3>Technical &amp; Governance Status</h3>
                <ul>
                  <li>Categories: {selectedGroup.categories.join(", ")}</li>
                  <li>Protocols: {selectedGroup.protocols.join(", ")}</li>
                  <li>Applicable units: {selectedGroup.applicable_units.join(", ")}</li>
                  <li>Modalities: {selectedGroup.modalities.join(", ")}</li>
                  <li>Source-provided labels (class not verified): {selectedGroup.natural_labels ? "Yes" : "No"}</li>
                  <li>Exposure class: {selectedGroup.exposure_class}</li>
                  <li>
                    Allocation role:{" "}
                    {COHORT_LABELS[selectedGroup.allocation_role] ?? selectedGroup.allocation_role}
                  </li>
                  <li>
                    Technically executable: {selectedGroup.technically_executable ? "Yes" : "No"} |
                    Scientifically approved: {selectedGroup.scientifically_approved ? "Yes (temporal_batch)" : "No"} |
                    Confirmatory run: {selectedGroup.executed ? "Yes" : "No"}
                  </li>
                </ul>
              </div>
              <div>
                <h3>Metadata-Only Schema Summary</h3>
                <div className="code-block">
                  {JSON.stringify(selectedGroup.schema_summary, null, 2)}
                </div>
                {selectedGroup.technical_blockers.length > 0 && (
                  <div className="callout accent">
                    <p>
                      <strong>Recorded technical blockers:</strong>{" "}
                      {selectedGroup.technical_blockers.join("; ")}
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
