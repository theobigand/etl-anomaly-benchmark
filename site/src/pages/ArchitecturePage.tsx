import { useMemo, useState } from "react";
import type { SiteBundle } from "../types";

export function ArchitecturePage({ bundle }: { bundle: SiteBundle }) {
  const { architecture, technologies } = bundle;
  const allNodes = useMemo(
    () =>
      architecture.planes.flatMap((plane) =>
        plane.nodes.map((node) => ({ ...node, planeId: plane.id, planeName: plane.name })),
      ),
    [architecture.planes],
  );
  const [selectedNodeId, setSelectedNodeId] = useState<string>(allNodes[0]?.id ?? "");
  const [adrQuery, setAdrQuery] = useState("");
  const [layerFilter, setLayerFilter] = useState("ALL");

  const selectedNode = allNodes.find((n) => n.id === selectedNodeId) ?? allNodes[0];
  const connectedEdges = architecture.edges.filter(
    (e) => e.from === selectedNode?.id || e.to === selectedNode?.id,
  );

  const layers = useMemo(
    () => ["ALL", ...Array.from(new Set(technologies.stack.map((s) => s.layer)))],
    [technologies.stack],
  );

  const filteredStack = technologies.stack.filter(
    (item) => layerFilter === "ALL" || item.layer === layerFilter,
  );

  const filteredAdrs = architecture.adrs.filter((a) => {
    const q = adrQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      a.id.toLowerCase().includes(q) ||
      a.title.toLowerCase().includes(q) ||
      a.decision.toLowerCase().includes(q)
    );
  });

  const duckdb100k = technologies.backend_benchmark.find(
    (r) => r.backend === "duckdb" && r.rows === 100000 && r.telemetry === "off",
  );
  const spark100k = technologies.backend_benchmark.find(
    (r) => r.backend === "spark" && r.rows === 100000 && r.telemetry === "off",
  );

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">System Design / ADR-0001 to ADR-0017</span>
          <span className="scope-tag verified">Dual-Plane Isolation Enforced</span>
        </div>
        <h1>Dual-Plane Architecture, Technology Stack, and ADRs</h1>
        <p className="lede">
          Click any component node below to inspect its repository path, plane boundary, and data
          flow edges. Plane A remains cryptographically frozen under ADR-0001 while Plane B runs
          real containerized services on synthetic streams.
        </p>
      </header>

      <section className="section">
        <div className="section-head">
          <h2>Interactive Three-Plane Component Map</h2>
          <span className="scope-tag">{allNodes.length} components / {architecture.edges.length} edges</span>
        </div>
        <div className="grid-asym">
          <div className="panel">
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              {architecture.planes.map((plane) => (
                <div
                  key={plane.id}
                  style={{
                    borderLeft: `3px solid ${
                      plane.id === "scientific"
                        ? "var(--prussian)"
                        : plane.id === "operational"
                          ? "var(--teal)"
                          : "var(--vermilion)"
                    }`,
                    paddingLeft: "0.9rem",
                  }}
                >
                  <h3>{plane.name}</h3>
                  <p className="muted" style={{ marginTop: 0, marginBottom: "0.55rem" }}>
                    {plane.boundary}
                  </p>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
                    {plane.nodes.map((node) => (
                      <button
                        key={node.id}
                        type="button"
                        className={`btn btn-sm ${selectedNodeId === node.id ? "active-tab" : ""}`}
                        aria-pressed={selectedNodeId === node.id}
                        onClick={() => setSelectedNodeId(node.id)}
                      >
                        {node.label}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="panel" aria-live="polite">
            <div className="kicker">Selected Component</div>
            <h3 style={{ marginTop: "0.3rem" }}>{selectedNode?.label}</h3>
            <p className="muted">
              Plane: <strong>{selectedNode?.planeName}</strong>
            </p>
            <div className="code-block">{selectedNode?.path}</div>
            <h3 style={{ marginTop: "1rem" }}>Connected Flows ({connectedEdges.length})</h3>
            {connectedEdges.length === 0 ? (
              <p className="muted">Isolated component boundary.</p>
            ) : (
              <ul style={{ paddingLeft: "1.1rem", margin: "0.4rem 0 0" }}>
                {connectedEdges.map((edge, idx) => (
                  <li key={`${edge.from}-${edge.to}-${idx}`} className="mono-inline">
                    {edge.from} -&gt; {edge.to} ({edge.label})
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Measured Compute &amp; Telemetry Overhead (Synthetic Fixtures)</h2>
          <span className="scope-tag verified">Live synthetic measurements</span>
        </div>
        <div className="grid-2">
          <div className="panel">
            <h3>DuckDB vs. Spark Mart Wall Time (100k rows)</h3>
            <div className="svg-wrap" style={{ marginTop: "0.6rem" }}>
              <svg
                viewBox="0 0 520 130"
                role="img"
                aria-label="DuckDB versus PySpark 100k row synthetic mart wall time comparison"
              >
                <text x="10" y="38" fill="currentColor" fontSize="13" fontWeight="600">
                  DuckDB (100k)
                </text>
                <rect
                  x="130"
                  y="22"
                  width={Math.max(12, ((duckdb100k?.median_wall_s ?? 0.569) / 5.5) * 300)}
                  height="24"
                  fill="var(--teal)"
                />
                <text x="180" y="39" fill="currentColor" fontSize="13" fontFamily="monospace">
                  {(duckdb100k?.median_wall_s ?? 0.569).toFixed(3)} s (8.7x faster)
                </text>

                <text x="10" y="92" fill="currentColor" fontSize="13" fontWeight="600">
                  PySpark (100k)
                </text>
                <rect
                  x="130"
                  y="76"
                  width={Math.max(12, ((spark100k?.median_wall_s ?? 4.974) / 5.5) * 300)}
                  height="24"
                  fill="var(--prussian)"
                />
                <text x="410" y="93" fill="currentColor" fontSize="13" fontFamily="monospace">
                  {(spark100k?.median_wall_s ?? 4.974).toFixed(3)} s
                </text>
              </svg>
            </div>
            <p className="muted" style={{ marginTop: "0.6rem" }}>
              Cross-engine mart output equivalence is verified on seeded synthetic streams; single-node
              timings are host-specific.
            </p>
          </div>

          <div className="panel">
            <h3>OpenTelemetry Instrumentation Overhead</h3>
            <div className="table-wrap" style={{ marginTop: "0.6rem" }}>
              <table>
                <thead>
                  <tr>
                    <th>Batch Size</th>
                    <th className="num">Wall Off (s)</th>
                    <th className="num">Wall On (s)</th>
                    <th className="num">Wall Delta</th>
                    <th className="num">RSS Delta</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(technologies.telemetry_overhead).map(([size, row]) => (
                    <tr key={size}>
                      <td className="mono">{Number(size).toLocaleString()} rows</td>
                      <td className="num">{row.off.median_wall_s.toFixed(3)}</td>
                      <td className="num">{row.on.median_wall_s.toFixed(3)}</td>
                      <td className="num cell-best">+{row.overhead_wall_s_percent.toFixed(2)}%</td>
                      <td className="num">+{row.overhead_peak_memory_bytes_percent.toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Technology Stack ({filteredStack.length} of {technologies.stack.length})</h2>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            {layers.map((layer) => (
              <button
                key={layer}
                type="button"
                className={`btn btn-sm ${layerFilter === layer ? "active-tab" : ""}`}
                onClick={() => setLayerFilter(layer)}
              >
                {layer}
              </button>
            ))}
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Technology</th>
                <th>Layer</th>
                <th>ADR</th>
                <th>Architectural Role</th>
              </tr>
            </thead>
            <tbody>
              {filteredStack.map((item) => (
                <tr key={item.name}>
                  <td style={{ fontWeight: 600 }}>{item.name}</td>
                  <td>{item.layer}</td>
                  <td className="mono">{item.adr}</td>
                  <td>{item.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Architecture Decision Records ({filteredAdrs.length} of {architecture.adrs.length})</h2>
          <div className="field" style={{ minWidth: "240px" }}>
            <label htmlFor="adr-search">Filter ADRs</label>
            <input
              id="adr-search"
              type="search"
              placeholder="Search ADR ID or title..."
              value={adrQuery}
              onChange={(e) => setAdrQuery(e.target.value)}
            />
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Status</th>
                <th>Source File</th>
              </tr>
            </thead>
            <tbody>
              {filteredAdrs.map((adr) => (
                <tr key={adr.id}>
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {adr.id}
                  </td>
                  <td>{adr.title}</td>
                  <td className="mono">{adr.status}</td>
                  <td className="mono">{adr.source_path}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
