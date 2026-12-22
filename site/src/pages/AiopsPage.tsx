import { useState } from "react";
import type { SiteBundle } from "../types";

const CONFIG_ORDER = ["data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid"];

type FusionRun = {
  strategies: {
    calibrated_score_mean: Record<"val" | "test", { false_alert_burden_per_100: number }>;
  };
};

function range(values: number[]): string {
  const lo = Math.min(...values).toFixed(2);
  const hi = Math.max(...values).toFixed(2);
  return lo === hi ? lo : `${lo} to ${hi}`;
}

export function AiopsPage({ bundle }: { bundle: SiteBundle }) {
  const { aiops, facts } = bundle;
  const v2 = facts.aiops_v2;
  const [selectedCfg, setSelectedCfg] = useState<string>("hybrid");

  const models = aiops.nlp.classification.models;
  const tgen = aiops.nlp.classification.template_generalization;

  const nlpBars = [
    {
      label: `TF-IDF word (seen, n=${tgen.seen_templates.count})`,
      val: tgen.seen_templates.tfidf_word_logreg.macro_f1,
      color: "var(--teal)",
    },
    {
      label: "TF-IDF word LogReg (all test)",
      val: models.tfidf_word_logreg.test.macro_f1,
      color: "var(--prussian)",
    },
    {
      label: "Keyword rule baseline",
      val: models.keyword_rule_baseline.test.macro_f1,
      color: "#475569",
    },
    {
      label: "Template frequency baseline",
      val: models.template_frequency_baseline.test.macro_f1,
      color: "#64748b",
    },
    {
      label: "TF-IDF char LogReg",
      val: models.tfidf_char_logreg.test.macro_f1,
      color: "#64748b",
    },
    {
      label: `TF-IDF word (unseen, n=${tgen.unseen_templates.count})`,
      val: tgen.unseen_templates.tfidf_word_logreg.macro_f1,
      color: "var(--vermilion)",
    },
  ];

  // validation and test false alerts of the configurations that read log text
  const logs = (["logs_only", "all_telemetry", "hybrid"] as const).map((cfg) => {
    const run = (aiops.fusion.configurations[cfg] as FusionRun).strategies.calibrated_score_mean;
    return { val: run.val.false_alert_burden_per_100, test: run.test.false_alert_burden_per_100 };
  });
  const activeMetrics = v2.fusion_test[selectedCfg];
  const activeDomains = v2.fusion_domain_recall[selectedCfg];

  return (
    <div>
      <header className="page-header">
        <div className="header-meta">
          <span className="kicker">Plane B / Corpus v{v2.corpus_version} Classical Local AIOps</span>
          <span className="scope-tag">Exploratory Synthetic Telemetry (Zero LLMs)</span>
        </div>
        <h1>Operational NLP Template Shift and Five-Way Multimodal Fusion</h1>
        <p className="lede">
          Evaluates deterministic local TF-IDF classifiers and five strictly isolated modality
          configurations on 960 leak-audited synthetic operational episodes (chronological
          553/205/202 split, 0 findings across 8 leakage classes).
        </p>
      </header>

      <section className="kpi-strip">
        <div className="kpi-item">
          <span className="kpi-num prussian">{v2.episodes_total}</span>
          <span className="kpi-label">
            Synthetic episodes (train {v2.episodes.train} / val {v2.episodes.val} / test{" "}
            {v2.episodes.test})
          </span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num teal">{aiops.fusion.leakage_findings}</span>
          <span className="kpi-label">8-class leakage audit findings (telemetry/ vs ground_truth/)</span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num vermilion">
            {v2.nlp_seen_macro_f1.toFixed(2)} -&gt; {v2.nlp_unseen_macro_f1.toFixed(2)}
          </span>
          <span className="kpi-label">TF-IDF macro-F1 drop from seen to unseen phrasing templates</span>
        </div>
        <div className="kpi-item">
          <span className="kpi-num prussian">{v2.retrieval_domain_mrr.toFixed(4)}</span>
          <span className="kpi-label">
            Query-excluded domain retrieval MRR (exact kind {v2.retrieval_mrr.toFixed(4)})
          </span>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Classical Local Log NLP (Zero LLMs, Sub-150 ms CPU Fit)</h2>
          <span className="scope-tag">uses_llm_or_external_api: false</span>
        </div>
        <div className="grid-asym">
          <div className="svg-wrap">
            <svg
              viewBox="0 0 640 230"
              role="img"
              aria-label="Bar chart showing classical local NLP macro-F1 dropping from 0.69 on seen templates to 0.20 on unseen templates"
            >
              {nlpBars.map((bar, idx) => {
                const y = 14 + idx * 35;
                const bw = Math.max(6, (bar.val / 0.85) * 300);
                return (
                  <g key={bar.label}>
                    <text x="236" y={y + 17} textAnchor="end" fill="currentColor" fontSize="12.5">
                      {bar.label}
                    </text>
                    <rect x="246" y={y + 3} width={bw} height="20" fill={bar.color} />
                    <text
                      x={254 + bw}
                      y={y + 17}
                      fill="currentColor"
                      fontSize="12.5"
                      fontFamily="monospace"
                      fontWeight="600"
                    >
                      {bar.val.toFixed(4)}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
          <div className="panel">
            <h3>Honest Negative Findings</h3>
            <ul>
              <li>
                <strong>Template phrasing drift:</strong> unseen log phrasings cut TF-IDF word
                macro-F1 from 0.6946 to 0.1989 without external LLMs.
              </li>
              <li>
                <strong>Silent data-quality blind spot:</strong> by construction of the synthetic
                generator, five silent DQ faults emit
                identical nominal INFO logs, so log-only text models cannot separate them from
                healthy runs.
              </li>
              <li>
                <strong>Pre-onset vs. sudden prediction:</strong> strictly pre-onset prediction
                reaches{" "}
                {v2.reassessment.pre_onset_prediction.progressive_degradation_recall.toFixed(2)}{" "}
                recall on progressive degradation versus{" "}
                {v2.reassessment.pre_onset_prediction.sudden_fault_recall.toFixed(2)} on sudden
                faults (AUPRC {v2.reassessment.pre_onset_prediction.test_auprc.toFixed(4)}).
              </li>
              <li>
                <strong>Root-cause abstention:</strong>{" "}
                {v2.reassessment.root_cause_abstention.coverage.toFixed(2)} coverage at{" "}
                {v2.reassessment.root_cause_abstention.top1_precision_over_diagnosed.toFixed(2)}{" "}
                top-1 precision with{" "}
                {v2.reassessment.root_cause_abstention.ambiguous_or_unknown_abstention_rate.toFixed(
                  2,
                )}{" "}
                explicit abstention on ambiguous or unknown causes.
              </li>
            </ul>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>Five-Configuration Multimodal Fusion Comparator (point estimates on 202 synthetic test
            episodes; no interval)</h2>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            {CONFIG_ORDER.map((cfg) => (
              <button
                key={cfg}
                type="button"
                className={`btn btn-sm ${selectedCfg === cfg ? "active-tab" : ""}`}
                onClick={() => setSelectedCfg(cfg)}
              >
                {cfg}
              </button>
            ))}
          </div>
        </div>

        <div className="grid-asym">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Configuration</th>
                  <th className="num">Recall</th>
                  <th className="num">Prec.</th>
                  <th className="num">F1</th>
                  <th className="num">AUPRC</th>
                  <th className="num">FAB / 100</th>
                  <th className="num">Silent DQ</th>
                  <th className="num">Infra / Ops</th>
                </tr>
              </thead>
              <tbody>
                {CONFIG_ORDER.map((cfg) => {
                  const m = v2.fusion_test[cfg];
                  const d = v2.fusion_domain_recall[cfg];
                  return (
                    <tr
                      key={cfg}
                      className={`clickable ${selectedCfg === cfg ? "row-fault" : ""}`}
                      onClick={() => setSelectedCfg(cfg)}
                    >
                      <td className="mono" style={{ fontWeight: 600 }}>
                        {cfg}
                      </td>
                      <td className={`num ${m.recall === 1 ? "cell-best" : ""}`}>
                        {m.recall.toFixed(4)}
                      </td>
                      <td className="num">{m.precision.toFixed(4)}</td>
                      <td className="num">{m.f1.toFixed(4)}</td>
                      <td className="num">{m.auprc.toFixed(4)}</td>
                      <td
                        className={`num ${
                          m.false_alert_burden_per_100 === 0
                            ? "cell-best"
                            : m.false_alert_burden_per_100 > 50
                              ? "cell-warn"
                              : ""
                        }`}
                      >
                        {m.false_alert_burden_per_100.toFixed(2)}
                      </td>
                      <td
                        className={`num ${
                          d.silent_data_quality === 1
                            ? "cell-best"
                            : d.silent_data_quality === 0
                              ? "cell-warn"
                              : ""
                        }`}
                      >
                        {d.silent_data_quality.toFixed(2)}
                      </td>
                      <td
                        className={`num ${
                          d.infra_ops === 1
                            ? "cell-best"
                            : d.infra_ops < 0.2
                              ? "cell-warn"
                              : ""
                        }`}
                      >
                        {d.infra_ops.toFixed(2)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="panel" aria-live="polite">
            <div className="kicker">Focused Configuration</div>
            <h3 className="mono-inline" style={{ marginTop: "0.3rem", fontSize: "1.15rem" }}>
              {selectedCfg}
            </h3>
            <p className="muted">
              Overall recall <strong>{activeMetrics.recall.toFixed(4)}</strong>, precision{" "}
              <strong>{activeMetrics.precision.toFixed(4)}</strong>, coverage{" "}
              <strong>{activeMetrics.coverage.toFixed(4)}</strong>, false alerts{" "}
              <strong>{activeMetrics.false_alert_burden_per_100.toFixed(2)} / 100</strong>.
            </p>
            <h3>Domain Recall Breakdown</h3>
            <ul>
              <li>Silent data quality: {activeDomains.silent_data_quality.toFixed(4)}</li>
              <li>Transform / relational: {activeDomains.transform_relational.toFixed(4)}</li>
              <li>Infrastructure / ops: {activeDomains.infra_ops.toFixed(4)}</li>
              <li>Complex multi-stage: {activeDomains.complex_multi_stage.toFixed(4)}</li>
            </ul>
            <div className="callout accent">
              <p>
                Every configuration using <code className="mono-inline">logs_text</code> jumps from
                {range(logs.map((l) => l.val))} validation FAB/100 to{" "}
                {range(logs.map((l) => l.test))} on the held-out test split. Unseen log phrasing
                templates are a possible cause that this run did not isolate.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
