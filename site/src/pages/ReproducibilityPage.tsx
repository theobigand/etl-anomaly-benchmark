import { useState } from "react";
import type { SiteBundle } from "../types";

const LOCAL_COMMANDS = [
  { label: "Offline FAST suite + 100% branch coverage", cmd: "make verify-fast" },
  { label: "23 deliberate scientific defects (FAULTS)", cmd: "make verify-faults" },
  { label: "Frozen pool preprocessing 100% + 3 faults", cmd: "make verify-preprocessing" },
  { label: "Verifier scripts 100% line/branch coverage", cmd: "make verify-tools" },
  { label: "7-font Chromium slide layout & browser tests", cmd: "make verify-slides" },
  { label: "Public website export, typecheck, test & build", cmd: "make verify-site" },
];

export function ReproducibilityPage({ bundle }: { bundle: SiteBundle }) {
  const { facts } = bundle;
  const ver = facts.verification;
  const [copiedCmd, setCopiedCmd] = useState<string | null>(null);

  const copyCommand = async (cmd: string) => {
    try {
      await navigator.clipboard.writeText(cmd);
      setCopiedCmd(cmd);
    } catch {
      setCopiedCmd(cmd);
    }
  };

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">Software Governance &amp; Reproducibility</span>
          <span className="scope-tag verified">
            Focused Records: {ver.focused_records_current}/{ver.focused_records_total} Current
          </span>
        </div>
        <h1>Verification Pyramid, Mutation Governance, and Cryptographic Fingerprints</h1>
        <p className="lede">
          Software verification provides bounded implementation-fidelity evidence and never
          substitutes for scientific validity or independent third-party attestation. Every command
          below runs locally or in hosted CI without weakening thresholds.
        </p>
      </header>

      <section className="section">
        <div className="section-head">
          <h2>Protected Cryptographic Fingerprints (ADR-0001)</h2>
          <span className="scope-tag frozen">Bit-identical across platform &amp; publication edits</span>
        </div>
        <div className="grid-2">
          <div className="panel">
            <h3>SCIENTIFIC_FINGERPRINT (Recipe 2)</h3>
            <div className="code-block">{facts.fingerprints.scientific}</div>
            <p className="muted">
              Hashes <code className="mono-inline">src/etl_benchmark/**</code>,{" "}
              <code className="mono-inline">experiments/*.py</code>,{" "}
              <code className="mono-inline">environment.yml</code>, and{" "}
              <code className="mono-inline">[project]</code> in{" "}
              <code className="mono-inline">pyproject.toml</code>.
            </p>
          </div>
          <div className="panel">
            <h3>MEASUREMENT_FINGERPRINT (Recipe 1)</h3>
            <div className="code-block">{facts.fingerprints.measurement}</div>
            <p className="muted">
              Hashes timing and scaling measurement harnesses separately from platform engineering,
              paper, slides, and this interactive explorer.
            </p>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Multi-Layer Verification Matrix</h2>
          <span className="scope-tag">Timeouts never counted as kills</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Layer</th>
                <th>Scope</th>
                <th>Recorded Outcome</th>
                <th>Explicit Limitation</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td style={{ fontWeight: 600 }}>FAST</td>
                <td className="mono">src/etl_benchmark, experiments</td>
                <td>{ver.fast_tests.toLocaleString()} archived fast tests; 100% line/branch</td>
                <td>Does not prove scientific truth or unseen population generalization</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>FAULTS</td>
                <td className="mono">tests/test_fault_matrix.py</td>
                <td className="cell-best">
                  {ver.faults} / {ver.faults} deliberate scientific defects caught
                </td>
                <td>Checks 23 modelled leakage/metric defects, not exhaustive bugs</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>DEEP (L1-L4 Archive)</td>
                <td className="mono">Linux 45-shard controller (2dca21f4)</td>
                <td>37,759 mutants (L2 98.41%, L3 98.56%, L4 98.67% raw / 99.00% adj.)</td>
                <td>Bound to locked Linux CPU environment; sole-author equivalence ledger</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>DEEP (Focused Live)</td>
                <td className="mono">research/ &amp; new L2-L3 modules</td>
                <td className="cell-best">
                  {ver.focused_records_current} / {ver.focused_records_total} current (0 stale)
                </td>
                <td>Local development evidence reported strictly apart from Linux campaign</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>TOOLS / SLIDES / SITE</td>
                <td className="mono">verification/, slides/, site/</td>
                <td>100% verifier branch coverage; 7-font Chromium; Vitest + Vite build</td>
                <td>Bounded engineering integrity; zero independent third-party attestation</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Open Scientific Governance Gates</h2>
          <span className="scope-tag frozen">Zero fabricated approvals</span>
        </div>
        <div className="callout accent">
          <p>
            <strong>Issues remaining intentionally OPEN:</strong> <strong>#153</strong>{" "}
            (independent statistical review of paired design &amp; DE = 1.3), <strong>#154</strong>{" "}
            (owner decisions D-01 through D-17 selecting Option A, B, or C), <strong>#140</strong>{" "}
            (unit protocol confirmation across P-TAB through P-NEST), and <strong>#84</strong>{" "}
            (external independent release attestation).
          </p>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Local Reproduction Commands</h2>
          {copiedCmd && <span className="scope-tag verified">Copied: {copiedCmd}</span>}
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Check</th>
                <th>Command</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {LOCAL_COMMANDS.map((item) => (
                <tr key={item.cmd}>
                  <td>{item.label}</td>
                  <td className="mono">{item.cmd}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => copyCommand(item.cmd)}
                    >
                      Copy
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
