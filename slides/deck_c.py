# ruff: noqa: E501
"""Slides 24-26 (Exploratory AIOps & Main Synthesis) and Slides 27-32 (Backup Q&A & Close)."""

from __future__ import annotations

import io
import json
import pathlib
import sys
import tarfile

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
if str(ROOT / "research") not in sys.path:
    sys.path.insert(0, str(ROOT / "research"))

import publication_facts  # noqa: E402
from deck_lib import (  # noqa: E402
    D,
    flow,
    foot_src,
    hbar_svg,
    hdr,
    slide,
    svg,
    tbl,
    txt,
)

FACTS = publication_facts.load_facts(ROOT, include_aiops_v1=False)
RD = FACTS["readiness"]
VER = FACTS["verification"]
OBS = FACTS["observability"]
V2 = FACTS["aiops_v2"]
FT = V2["fusion_test"]
FD = V2["fusion_domain_recall"]
REAS = V2["reassessment"]


def _load_campaign_archive() -> dict:
    archive = ROOT / "docs/thesis-remediation/evidence/release-44303335021/mutation-campaign.tar.gz"
    with tarfile.open(archive) as tar:
        member = next(m for m in tar.getmembers() if m.name.endswith("mutation-campaign.json"))
        return json.load(io.TextIOWrapper(tar.extractfile(member)))["analysis"]


CAMP = _load_campaign_archive()

# Slide 24: Exploratory AIOps - Corpus v2 & Local TF-IDF Operational NLP (Zero LLMs)
nlp_bars = [
    ("Seen templates (n=89)", V2["nlp_seen_macro_f1"], "#0f766e", "macro-F1"),
    ("TF-IDF word LogReg (all)", V2["nlp_word_logreg_macro_f1"], "#1b4d7e", "macro-F1"),
    ("Keyword rule baseline", 0.4908, "#334155", "macro-F1"),
    ("Template frequency", 0.4346, "#475569", "macro-F1"),
    ("TF-IDF char LogReg", 0.4235, "#64748b", "macro-F1"),
    ("Unseen templates (n=113)", V2["nlp_unseen_macro_f1"], "#c2410c", "macro-F1"),
]
slide(
    "Corpus v2 & local NLP",
    "".join(
        [
            hdr(
                "Part 5 / Exploratory synthetic AIOps (Corpus v2)",
                "Local TF-IDF handles seen log templates (0.69) but drops on unseen text (0.20)",
                "EXPLORATORY AIOPS",
                title_size=34,
            ),
            hbar_svg(64, 150, 724, 446, nlp_bars, 0.85, label_w=244),
            flow(
                816,
                148,
                400,
                [
                    f"<div class='block'><h3>Leak-audited Corpus v2 ({V2['episodes_total']} episodes)</h3>"
                    "<p>Chronological 553 / 205 / 202 split across 20 fault regimes, 220 nominal runs, "
                    "and 100 benign warnings. Physical <code>telemetry/</code> vs. <code>ground_truth/</code> "
                    "isolation passes all <b>8 leakage classes (0 findings)</b>.</p></div>",
                    "<div class='callout verified'><h3>Deterministic CPU triage (zero LLMs)</h3>"
                    f"<p>Sub-150 ms TF-IDF fit. Query-excluded retrieval reaches <b>{V2['retrieval_domain_mrr']:.4f}</b> "
                    f"domain MRR (exact kind MRR {V2['retrieval_mrr']:.4f}).</p></div>",
                    "<div class='callout accent'><h3>Honest negative finding</h3>"
                    "<p>Five silent data-quality faults emit identical nominal INFO logs, so text "
                    "classifiers cannot separate them from healthy runs.</p></div>",
                ],
                maxh=494,
                gap=16,
            ),
            foot_src(
                "research/operational_corpus.py / research/operational_nlp.py / operational-nlp-2026-11-29/nlp_evaluation.json"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="bar",
    dominant="NLP template-shift bar breakdown",
    density="high",
    colour="teal seen vs vermilion unseen drop",
    notes=(
        "Present the classical local operational NLP results on the 960-episode synthetic Corpus v2: "
        "zero LLMs, 0 leakage findings across 8 audit classes, strong seen-template macro-F1 (0.6946) "
        "and domain retrieval (0.7719 MRR), paired with a sharp drop to 0.1989 on unseen phrasing "
        "templates and total blindness to silent data-quality faults."
    ),
)

# Slide 25: Exploratory AIOps - Five-Way Multimodal Fusion & Trade-Offs
fus_rows = [
    [
        cfg,
        f"{FT[cfg]['recall']:.2f}",
        f"{FT[cfg]['f1']:.2f}",
        f"{FT[cfg]['false_alert_burden_per_100']:.2f}",
        f"{FD[cfg]['silent_data_quality']:.2f}",
        f"{FD[cfg]['infra_ops']:.2f}",
    ]
    for cfg in ("data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid")
]
slide(
    "Multimodal fusion",
    "".join(
        [
            hdr(
                "Part 5 / Five-way multimodal fusion",
                f"Hybrid fusion reaches 1.00 recall across all domains, at {FT['hybrid']['false_alert_burden_per_100']:.2f} FAB/100",
                "EXPLORATORY AIOPS",
                title_size=34,
            ),
            D(
                64,
                148,
                754,
                None,
                "sheet",
                tbl(
                    ["Config (calibrated)", "Rec.", "F1", "FAB/100", "Silent DQ", "Infra/Ops"],
                    fus_rows,
                    best={(4, 1), (4, 2), (2, 3), (0, 4), (4, 4), (4, 5)},
                    anom={(4, 3), (2, 4), (0, 5)},
                    text_cols=(0,),
                    compact=0,
                ),
            ),
            D(
                64,
                474,
                754,
                None,
                "callout accent subtle",
                "<p><b>Unseen-template threshold drift:</b> every configuration using <code>logs_text</code> "
                "jumps from 6.25 validation FAB/100 to 54.69 to 56.25 on held-out test splits, proving "
                "text-channel thresholds drift under phrasing change.</p>",
            ),
            flow(
                848,
                148,
                368,
                [
                    "<div class='block'><h3>Structural complementarity</h3>"
                    "<p><code>data_only</code> catches 1.00 silent DQ but misses 90% of infra faults; "
                    "<code>metrics_traces</code> achieves 0.00 FAB/100 with 0.00 silent-DQ recall. "
                    "Only <code>hybrid</code> covers all 4 domains (AUPRC 0.9918) and retains 1.00 "
                    "recall on 30 missing-modality episodes.</p></div>",
                    "<div class='callout'><h3>Reassessment limits</h3>"
                    f"<ul><li><b>Pre-onset:</b> {REAS['pre_onset_prediction']['progressive_degradation_recall']:.2f} progressive vs. "
                    f"{REAS['pre_onset_prediction']['sudden_fault_recall']:.2f} sudden (9.4% FPR).</li>"
                    f"<li><b>Root cause:</b> {REAS['root_cause_abstention']['coverage']:.2f} coverage, "
                    f"{REAS['root_cause_abstention']['top1_precision_over_diagnosed']:.2f} top-1 prec., "
                    f"{REAS['root_cause_abstention']['ambiguous_or_unknown_abstention_rate']:.2f} abstention.</li>"
                    "</ul></div>",
                ],
                maxh=494,
                gap=16,
            ),
            foot_src(
                "research/multimodal_fusion.py / paper/figures/multimodal_fusion.pdf / n=202 held-out test"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table",
    dominant="five-config multimodal fusion matrix",
    density="high",
    colour="prussian best vs vermilion blind spots & FAB",
    notes=(
        "Walk through the five isolated configurations on identical held-out splits: data_only and "
        "metrics_traces have complementary blind spots, while hybrid achieves 1.00 recall across all "
        "four fault domains at the cost of inheriting log phrasing drift (56.25 false alerts per 100 runs)."
    ),
)

# Slide 26: Main Defense Synthesis & Practitioner Decision Guide
guide_rows = [
    [
        "Missing values / schema drift",
        "Great Expectations + dbt tests",
        "6 Prometheus DQ gauges; zero label cost, 1.00 structural recall",
    ],
    [
        "Exact or key duplicates",
        "Deterministic dedup / PK index",
        "Statistical & ML detectors recall at most 0.39 on row features alone",
    ],
    [
        "Single-column outliers",
        "Z-score or IQR + explicit bounds",
        "Millisecond latency; watch wide-table family-wise FPR (>20% IQR)",
    ],
    [
        "Multivariate combinations",
        "ECOD/HBOS + Isolation Forest",
        "Add fit-capped VAE/DIF only if CPU budget allows; monitor alert rate",
    ],
    [
        "Distribution / time shift",
        "Windowed KS/PSI drift monitor",
        "Never freeze past thresholds; estimate prevalence before alerting",
    ],
    [
        "Silent DQ + infra outages",
        "Hybrid DQ + OTel metrics/traces",
        "Use local TF-IDF retrieval (0.77 MRR) for triage; guard log phrasing drift",
    ],
]
slide(
    "Practitioner guide",
    "".join(
        [
            hdr(
                "Part 6 / Defense synthesis",
                "Match the detector family to the fault, and govern the operating boundary",
                "DEFENSE CONCLUSION",
                title_size=35,
            ),
            D(
                64,
                144,
                1152,
                None,
                "sheet",
                tbl(
                    [
                        "ETL fault / operational regime",
                        "Recommended primary control",
                        "Operational trade-off & caveat",
                    ],
                    guide_rows,
                    best={(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1)},
                    text_cols=(0, 1, 2),
                    compact=1,
                ),
            ),
            D(
                64,
                512,
                364,
                None,
                "callout",
                "<p><b>1. Empirical benchmark:</b> no universal detector; combine rules, statistical checks, and selective ML.</p>",
            ),
            D(
                458,
                512,
                364,
                None,
                "callout verified",
                "<p><b>2. Corpus readiness:</b> 235/235 v2 groups technically executable (245/246 dry runs, 37/37 rel. views); freeze intact.</p>",
            ),
            D(
                852,
                512,
                364,
                None,
                "callout accent",
                "<p><b>3. Observable platform:</b> 11/11 live Docker E2E checks + leak-audited classical AIOps without touching Plane A.</p>",
            ),
            foot_src(
                "paper/main.tex Section VI & Table XI / Questions welcome (Backup Slides 27 to 32 follow)"
            ),
        ]
    ),
    tone="bone",
    role="synthesis",
    family="table",
    dominant="six-regime practitioner decision table",
    density="high",
    colour="prussian guide + three-part synthesis",
    notes=(
        "Close the main 26-slide defense on the actionable practitioner table: match the control "
        "family to the failure mechanism, monitor prevalence instead of freezing thresholds, and "
        "keep engineering readiness strictly separated from scientific authorization. Six backup "
        "slides follow for jury Q&A."
    ),
)

# Slide 27 (Backup 1): Risk-Tiered Verification & Mutation Governance (role="mutation-governance")
c_tot = CAMP["total"]
c_lvl = CAMP["levels"]
c_mod = CAMP["modules"]
c_excl = sum(m.get("equivalent_accepted", 0) for m in c_mod.values())
lvl_rows = []
for lvl in ("L2", "L3", "L4"):
    cnt = sum(1 for m in c_mod.values() if m["level"] == lvl)
    row = c_lvl[lvl]
    lvl_rows.append(
        [
            lvl,
            str(cnt),
            f"{row['threshold']}%",
            f"{row['killed']:,} / {row['eligible']:,}",
            f"{row['raw_score']:.2f}%",
            f"{row['score']:.2f}%",
        ]
    )
slide(
    "Backup: Mutation governance",
    "".join(
        [
            hdr(
                "Backup 1 / Software verification & mutation governance",
                f"Risk-tiered L1-L4 mutation campaign and {VER['focused_records_current']}/{VER['focused_records_total']} current focused records",
                "SOFTWARE GOVERNANCE",
                title_size=34,
            ),
            D(
                64,
                148,
                744,
                None,
                "sheet",
                tbl(
                    ["Level", "Modules", "Bar", "Killed / eligible", "Raw", "Adj."],
                    lvl_rows,
                    best={(0, 5), (1, 5), (2, 5)},
                    text_cols=(0,),
                    compact=0,
                ),
            ),
            D(
                64,
                384,
                744,
                None,
                "callout subtle",
                "<h3>What verification proves and does not prove</h3>"
                f"<p>Linux controller archive (<code>release-44303335021</code>): <b>{c_tot['eligible']:,}</b> eligible mutants, "
                f"<b>{c_tot['killed']:,}</b> killed, <b>{c_tot['survived']:,}</b> survived, <b>{c_tot['timeout']} timed out</b> "
                f"(never counted as kills), and <b>{c_excl}</b> owner-reviewed equivalent exclusions. "
                "Separately, all <b>23/23</b> injected scientific faults are caught and "
                f"<b>{VER['focused_records_current']}/{VER['focused_records_total']}</b> supplementary focused records match live source hashes.</p>"
                "<p class='note' style='margin-top:8px'>Bounded software-integrity evidence only: never proves statistical validity or independent attestation.</p>",
            ),
            flow(
                838,
                148,
                378,
                [
                    f"<div class='block'><div class='stat sm' style='position:static'><span class='num ok'>{c_tot['eligible']:,}</span><span class='lab'>archive mutants ({c_tot['killed']:,} killed, {c_tot['survived']:,} survived, {c_tot['timeout']} timed out)</span></div></div>",
                    f"<div class='callout verified'><div class='stat sm' style='position:static'><span class='num teal'>{VER['focused_records_current']} / {VER['focused_records_total']}</span><span class='lab'>focused records matching live source_sha256 (0 stale)</span></div></div>",
                    "<div class='callout'><p><b>DoR / DoD separation:</b> distinct Experiment vs. Code-Change gates in <code>GOVERNANCE_DOR_DOD.md</code>.</p></div>",
                ],
                maxh=488,
                gap=16,
            ),
            foot_src(
                "release-44303335021/mutation-campaign.tar.gz / tests/test_l4_campaign_record.py / GOVERNANCE_DOR_DOD.md"
            ),
        ]
    ),
    tone="bone",
    role="mutation-governance",
    family="table + two figures",
    dominant="L2-L4 governance table + 91/91 stat",
    density="high",
    colour="prussian archive + teal live focus",
    notes=(
        "Present the exact archived Linux controller mutation figures alongside the 91 of 91 "
        "current supplementary focused records (including protocol_engine, corpus_utilization, "
        "publication_facts, and site_export). State explicitly that software mutation gates "
        "guard implementation fidelity rather than proving scientific validity."
    ),
)

# Slide 28 (Backup 2): Eleven Failure Runbooks & Guardrail Drill
rb_rows = [
    ["Ingestion & storage", "Source failure, schema drift, freshness SLA breach, partial load"],
    ["Compute & pipeline", "Null/duplicate spike, task timeout, DuckDB/Spark OOM, dbt failure"],
    ["Observability & ops", "Collector outage (Alloy), alert storm suppression, MLflow failure"],
]
slide(
    "Backup: Runbooks & drill",
    "".join(
        [
            hdr(
                "Backup 2 / Operational readiness",
                "Eleven failure runbooks and fail-closed synthetic detector drill",
                "LIVE SYNTHETIC E2E",
                title_size=36,
            ),
            D(
                64,
                148,
                700,
                None,
                "sheet",
                tbl(
                    ["Runbook domain", "Documented procedures (11 total)"],
                    rb_rows,
                    text_cols=(0, 1),
                    compact=0,
                ),
            ),
            D(
                64,
                396,
                700,
                None,
                "callout subtle",
                "<h3>Deterministic incident response template</h3>"
                "<p>Every runbook specifies the exact PromQL, LogQL, or TraceQL symptom query, "
                "blast-radius check, root-cause confirmation, safe recovery command, and post-recovery "
                "verification without ever touching frozen scientific datasets.</p>",
            ),
            flow(
                796,
                148,
                420,
                [
                    "<div class='block'><h3>Synthetic unit_runner drill (Step 8)</h3>"
                    "<ul>"
                    "<li>Protocol: <b>P-TAB</b> synthetic stream only.</li>"
                    "<li>Evaluated <b>80</b> units with <b>3</b> injected faults.</li>"
                    "<li>Exported <b>4</b> correlated Tempo trace spans.</li>"
                    "</ul></div>",
                    "<div class='callout accent'><h3>Fail-closed guardrail (Step 9)</h3>"
                    "<p>Passing any non-synthetic origin to <code>unit_runner</code> raises immediately, "
                    "blocking accidental execution on acquired scientific views.</p></div>",
                ],
                maxh=488,
                gap=18,
            ),
            foot_src("docs/roadmap/RUNBOOKS.md / docs/roadmap/OBSERVABILITY_E2E.md"),
        ]
    ),
    tone="bone",
    role="context",
    family="editorial",
    dominant="11 runbooks + Step 8/9 guardrail proof",
    density="medium",
    colour="prussian runbooks + vermilion guardrail",
    notes=(
        "Answer operational questions with the 11 runbooks in RUNBOOKS.md and the Step 8/9 "
        "synthetic detector drill proving both OpenTelemetry trace correlation and fail-closed "
        "rejection of non-synthetic inputs."
    ),
)

# Slide 29 (Backup 3): Pre-Split Schema Filtering & Train-Only Replay Bounds
replay_rows = [
    ["100 labelled (neural)", "-0.001 to +0.001 median AP", "95% CI spans 0; 10-12% move > 0.05"],
    [
        "100 labelled (classical)",
        "-0.001 to -0.017 mean AP",
        "Max single shift: adbench:http (-0.77)",
    ],
    [
        "58 typed-injection tables",
        "<= 0.034 max cell delta",
        "76/78 UCI cells move < 0.01; H4 narrow",
    ],
    [
        "Chronological studies",
        "<= 0.008 classical AP delta",
        "Neural up to 0.06 (Bank) / 0.11 (Card)",
    ],
]
slide(
    "Backup: Train-only replay",
    "".join(
        [
            hdr(
                "Backup 3 / Methodological validity",
                "Exploratory train-only replays bound historical pre-split preparation effects",
                "EMPIRICAL BENCHMARK",
                title_size=34,
            ),
            D(
                64,
                148,
                776,
                None,
                "sheet",
                tbl(
                    ["Replayed study", "Paired shift vs. archive", "Boundary & caveat"],
                    replay_rows,
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
            ),
            flow(
                868,
                148,
                348,
                [
                    "<div class='block'><h3>Why we replayed without restamping</h3>"
                    "<p>Historical pool preparation read full-table schema and labels before splitting. "
                    "Rather than hiding or overwriting the archive, we replayed all 17 detectors on a "
                    "grouped train-only path and paired every outcome.</p></div>",
                    "<div class='callout accent'><h3>Convergence &amp; thread probe</h3>"
                    "<p>Tripling epoch budgets on 8 problems shifts median AP by -0.022 to +0.002; "
                    "AE1SVM varies with PyTorch thread count (rank corr. down to 0.82).</p></div>",
                ],
                maxh=494,
                gap=16,
            ),
            foot_src(
                "paper/main.tex Section V (Threats to validity) / archived outcomes preserved intact"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="compare",
    dominant="archive vs train-only replay table",
    density="high",
    colour="prussian replay + vermilion thread caveat",
    notes=(
        "Address potential jury questions on preprocessing leakage or neural convergence: "
        "the paired train-only replay bounds the archive sensitivity quantitatively without "
        "retroactively rewriting sealed results."
    ),
)

# Slide 30 (Backup 4): Chronological Thresholds & Label-Free Alert Budgets
chrono_rows = [
    [
        "Bank Marketing (P0 past)",
        "5.8% -> 39.3%",
        "Flags 41% Z-score / 37% IF",
        "F1 0.51 / 0.41 by prevalence accident",
    ],
    [
        "Bank Marketing (P2 rolling)",
        "5.8% -> 39.3%",
        "Targets 5.8% -> flags 1.7-6.3%",
        "F1 collapses to 0.02 / 0.11",
    ],
    [
        "Credit Card (P0 past)",
        "0.18% -> 0.12%",
        "Flags <= 0.08% future rows",
        "Catches 0 of 52 frauds (F1 = 0.00)",
    ],
    [
        "Credit Card (P2 rolling)",
        "0.18% -> 0.12%",
        "Recalibrates without labels",
        "Recall 0.12-0.14 at precision < 0.08",
    ],
    [
        "100-problem alert budgets",
        "1% & 2% nominal",
        "Realized 1.02x to 2.87x budget",
        "Median recall 2-10%, precision 11-20%",
    ],
]
slide(
    "Backup: Chronological thresholds",
    "".join(
        [
            hdr(
                "Backup 4 / Temporal shift & alert budgets",
                "Past thresholds fail in both directions when true anomaly prevalence moves",
                "EMPIRICAL BENCHMARK",
                title_size=34,
            ),
            D(
                64,
                148,
                1152,
                None,
                "sheet",
                tbl(
                    [
                        "Protocol / dataset",
                        "Prevalence shift",
                        "Realized flag volume",
                        "Observed decision outcome",
                    ],
                    chrono_rows,
                    anom={(1, 3), (2, 3), (4, 3)},
                    text_cols=(0, 1, 2, 3),
                    compact=1,
                ),
            ),
            D(
                64,
                506,
                1152,
                None,
                "callout",
                "<p><b>LSTM autoencoder pilot on Credit Card:</b> reaches AP 0.037 vs. 0.024 for the "
                "row-level autoencoder (ROC 0.926 vs. 0.841) on 52 test frauds, comparable to "
                "Isolation Forest (0.035) and Great Expectations (0.045), with recall at most 0.02 "
                "under a training-score threshold.</p>",
            ),
            foot_src(
                "paper/main.tex Appendix E-I, E-J, E-K & Table XXX / verification/temporal_decision.md"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table",
    dominant="chronological P0/P2 failure table",
    density="high",
    colour="vermilion threshold failure + prussian LSTM note",
    notes=(
        "Give exact numbers if asked about rolling thresholds or the LSTM pilot: label-free "
        "rolling quantiles cannot track a prevalence jump from 5.8 to 39.3 percent on Bank "
        "Marketing, and static past thresholds miss all 52 future frauds on Credit Card."
    ),
)

# Slide 31 (Backup 5): Continuous Publication Sync & Interactive Thesis Explorer
sync_svg = svg(
    64,
    148,
    1152,
    460,
    "".join(
        [
            "<rect x='0' y='136' width='290' height='164' fill='#f3f2ee' stroke='#1b4d7e' stroke-width='2'/>",
            txt(20, 170, "Committed Evidence", 17, "#1b4d7e", "start", 700),
            txt(20, 198, "verification/evidence/*.json", 14, "#475569"),
            txt(20, 222, "corpus_technical_audit.json", 14, "#475569"),
            txt(20, 246, "e2e_report / nlp / fusion JSON", 14, "#475569"),
            txt(20, 270, "91/91 focused mutation records", 14, "#475569"),
            "<line x1='290' y1='218' x2='376' y2='218' stroke='#1b4d7e' stroke-width='2'/>",
            "<rect x='376' y='118' width='334' height='200' fill='#eff6ff' stroke='#1b4d7e' stroke-width='2'/>",
            txt(396, 152, "Single Source of Truth", 17, "#1b4d7e", "start", 700),
            txt(396, 182, "research/publication_facts.py", 15, "#111315", "start", 700),
            txt(396, 208, "L2 mutation: 97.6% (537/550)", 14, "#1e3a8a"),
            txt(396, 244, "research/site_export.py", 15, "#111315", "start", 700),
            txt(396, 270, "L2 mutation: 92.3% (468/507)", 14, "#1e3a8a"),
            txt(396, 294, "assert_public_safe() sanitizer", 14, "#1e3a8a"),
            "<line x1='710' y1='164' x2='796' y2='82' stroke='#1b4d7e' stroke-width='2'/>",
            "<line x1='710' y1='218' x2='796' y2='218' stroke='#1b4d7e' stroke-width='2'/>",
            "<line x1='710' y1='272' x2='796' y2='356' stroke='#0f766e' stroke-width='2'/>",
            "<rect x='796' y='24' width='356' height='114' fill='#ffffff' stroke='#11131522'/>",
            txt(816, 56, "1. Academic Paper (35 pages)", 17, "#111315", "start", 700),
            txt(816, 82, "paper/main.tex + vector PDFs + manifest.json", 14, "#475569"),
            txt(816, 106, "51 automated claim/table/lineage guards", 14, "#0f766e"),
            "<rect x='796' y='162' width='356' height='114' fill='#ffffff' stroke='#11131522'/>",
            txt(816, 194, "2. Defense Presentation (32 slides)", 17, "#111315", "start", 700),
            txt(816, 220, "slides/thesis_progress.html + PDF", 14, "#475569"),
            txt(816, 244, "7-font Chromium layout check + --check CI", 14, "#0f766e"),
            "<rect x='796' y='300' width='356' height='114' fill='#f0fdfa' stroke='#0f766e' stroke-width='2'/>",
            txt(816, 332, "3. Interactive Thesis Explorer (Pages)", 17, "#0f766e", "start", 700),
            txt(816, 358, "10 routes, 235-group search, fault simulator", 14, "#115e59"),
            txt(816, 382, "Light/Dark, WCAG 2.2 AA, static JSON sync", 14, "#115e59"),
        ]
    ),
    "Continuous publication synchronization across paper, slides, and interactive explorer",
)
slide(
    "Backup: Publication sync",
    "".join(
        [
            hdr(
                "Backup 5 / Continuous publication governance",
                "One facts pipeline keeps paper, slides, and interactive explorer synchronized",
                "CONTINUOUS SYNC",
                title_size=35,
            ),
            sync_svg,
            foot_src(
                "research/publication_facts.py / research/site_export.py / GOVERNANCE_DOR_DOD.md Section 6"
            ),
        ]
    ),
    tone="bone",
    role="diagram",
    family="flow diagram",
    dominant="three-deliverable synchronization pipeline",
    density="medium",
    colour="prussian loaders -> three outputs",
    notes=(
        "Explain how drift between paper, defense deck, and public website is prevented by "
        "construction: all three read committed repository evidence via publication_facts.py "
        "and site_export.py, with CI staleness and manifest-hash checks."
    ),
)

# Slide 32 (Backup 6 / Close): Open Scientific Gates & Next Authorized Step (dark 5 of 5; role="close")
slide(
    "Open gates & close",
    "".join(
        [
            D(64, 108, 96, 3, "rule"),
            D(64, 134, 820, None, "k", "Backup 6 / Governance transparency & next authorized step"),
            D(860, 134, 356, None, "scope", "SCIENTIFIC FREEZE ACTIVE"),
            flow(
                64,
                172,
                1152,
                [
                    "<h1 style='font-size:56px;line-height:1.05;color:#fbfbf9'>Engineering readiness is complete; <span class='ember'>scientific execution awaits review</span></h1>",
                    "<div style='display:grid;grid-template-columns:repeat(2,1fr);gap:24px;margin-top:10px'>"
                    "<div class='block'><h3>Open scientific gates (zero fabricated approvals)</h3>"
                    "<ul>"
                    "<li><b>#153 Independent review:</b> statistical validation of paired design and DE = 1.3.</li>"
                    "<li><b>#154 Owner decisions (D-01 to D-17):</b> select coupled Option A, B, or C.</li>"
                    "<li><b>#140 Protocol confirmation:</b> approve P-TAB through P-NEST unit amendments.</li>"
                    "<li><b>#84 Active freeze:</b> lifts only after #153 and #154 sign-off.</li>"
                    "</ul></div>"
                    "<div class='block'><h3>Public artifacts &amp; verification entry points</h3>"
                    "<ul>"
                    "<li><b>Repository:</b> github.com/theobigand/etl-anomaly-benchmark</li>"
                    "<li><b>Interactive Explorer:</b> theobigand.github.io/etl-anomaly-benchmark/</li>"
                    "<li><b>Manuscript &amp; Deck:</b> paper/main.pdf &amp; slides/thesis_progress.pdf</li>"
                    "<li><b>Scientific hash:</b> 00bc79c11881ea6d...5d61 (invariant)</li>"
                    "</ul></div>"
                    "</div>",
                ],
                maxh=440,
                gap=18,
            ),
            foot_src("Theo Bigand / ESILV M2 Data & AI / Thank you for your questions"),
        ]
    ),
    tone="dark",
    role="close",
    family="typographic statement",
    dominant="open scientific gates & closing links",
    density="medium",
    colour="obsidian + vermilion freeze + prussian links",
    notes=(
        "Leave this closing slide visible if the jury asks what happens next: engineering readiness "
        "across all 235 groups is done, while scientific execution stays cleanly paused behind "
        "independent statistical review (#153) and owner selection of one coupled pilot bundle (#154)."
    ),
)
