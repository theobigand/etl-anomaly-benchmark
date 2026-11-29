# ruff: noqa: E501
"""Act I (Slides 1-5) and Act II opening (Slides 6-8) of the defense presentation."""

from __future__ import annotations

import pathlib
import sys

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
if str(ROOT / "research") not in sys.path:
    sys.path.insert(0, str(ROOT / "research"))

import publication_facts  # noqa: E402
from deck_lib import (  # noqa: E402
    D,
    flow,
    foot_src,
    hdr,
    photo,
    pr_panels,
    slide,
    svg,
    tbl,
    txt,
    type_icon,
)

FACTS = publication_facts.load_facts(ROOT, include_aiops_v1=False)
RD = FACTS["readiness"]
VER = FACTS["verification"]
OBS = FACTS["observability"]
V2 = FACTS["aiops_v2"]

# Slide 1: Cover (dark)
slide(
    "Cover",
    "".join(
        [
            photo(0, 0, 1280, 720, "100% 38%", "128%"),
            D(
                0,
                0,
                1280,
                720,
                "scrim",
                "",
                "background:linear-gradient(90deg,rgba(15,20,27,.18) 0%,rgba(28,36,48,.88) 46%,rgba(28,36,48,.96) 100%)",
            ),
            D(560, 48, 656, 3, "rule"),
            flow(
                560,
                72,
                656,
                [
                    "<div class='k'>ESILV Data &amp; AI &nbsp;·&nbsp; Master Thesis Defense</div>",
                    "<h1 style='font-size:52px;line-height:1.05;color:#faf8f5'>Fault-Specific Anomaly Detection and Operational Observability in <span class='ember'>ETL Pipelines</span></h1>",
                    "<p style='font-size:20px;line-height:1.42;color:#cbd5e1'>An end-to-end scientific benchmark and dual-plane data platform spanning rules, classical and neural detectors, live OpenTelemetry observability, and classical AIOps.</p>",
                    "<div style='display:flex;gap:14px;flex-wrap:wrap;margin-top:4px'>"
                    "<span class='tag ember'>17 Detectors</span>"
                    "<span class='tag steel'>152 Historical Pool</span>"
                    f"<span class='tag steel'>{RD['groups_acquired']} Frozen v2 Groups</span>"
                    f"<span class='tag steel'>{V2['episodes_total']} Synthetic AIOps Episodes</span>"
                    "</div>",
                    "<div class='src' style='margin-top:10px;color:#cbd5e1'>Theo Bigand &nbsp;·&nbsp; github.com/theobigand/etl-anomaly-benchmark &nbsp;·&nbsp; 2026-11-29</div>",
                ],
                maxh=596,
                gap=20,
            ),
        ]
    ),
    tone="dark",
    role="cover",
    family="image-led",
    dominant="cover plate + title",
    density="low",
    image="photo 1672px",
    light="raking, lower left",
    colour="midnight slate + terracotta",
    notes=(
        "Introduce the dual scope upfront: a controlled ETL anomaly benchmark comparing 17 detectors "
        "across 6 fault types, paired with a physically isolated operational data platform and "
        "observability stack. Emphasize that the scientific freeze remains active and every slide "
        "displays its exact evidence tier."
    ),
)

# Slide 2: Motivation (three disconnected silos)
s2_cards = [
    (
        64,
        "1. Offline ML Benchmarks",
        "Score learned detectors on static tables with aggregate ROC-AUC or AP. They omit declarative rules, fault-type breakdowns, threshold calibration, and pipeline I/O overhead.",
        "card slate",
    ),
    (
        464,
        "2. Production Data Quality",
        "Declarative checks (schema, nulls, uniqueness) are fast, cheap, and auditable, but they only catch failure modes an engineer anticipated in advance.",
        "card slate",
    ),
    (
        864,
        "3. Pipeline Observability",
        "Metrics, traces, and logs monitor task crashes and latency, yet remain blind to silent data corruption when jobs exit with status 0.",
        "card accent",
    ),
]
s2_body = [
    hdr(
        "Act I · Problem framing",
        "Three disconnected silos leave silent ETL failures uncovered",
        "RESEARCH MOTIVATION",
        "gov",
        title_size=38,
    ),
    *[
        D(
            x,
            152,
            352,
            268,
            cls,
            f"<h3>{t}</h3><p style='margin-top:10px'>{b}</p>",
        )
        for x, t, b, cls in s2_cards
    ],
    D(
        64,
        452,
        1152,
        152,
        "card",
        "<h3>Thesis contribution</h3>"
        "<p>Unify all three layers inside one reproducible repository without contaminating scientific evidence: "
        "(1) head-to-head per-fault benchmark of declarative rules, classical ML, and neural detectors; "
        "(2) frozen v2 readiness governance before the next scientific campaign; and "
        "(3) a real-service ETL, OpenTelemetry observability, and classical local AIOps platform.</p>",
    ),
    foot_src("paper/main.tex Section I · evidence tiers separated across all figures and tables"),
]
slide(
    "Motivation",
    "".join(s2_body),
    tone="bone",
    role="claim",
    family="typographic columns",
    dominant="three silo cards",
    density="medium",
    colour="slate + terracotta",
    notes=(
        "Frame the gap concisely: offline benchmarks ignore declarative rules and operating points, "
        "production rules miss unanticipated multivariate or drift faults, and runtime observability "
        "misses silent data corruption."
    ),
)

# Slide 3: Dual-Plane Architecture SVG
arch_svg = svg(
    64,
    144,
    1152,
    468,
    "".join(
        [
            # Left plane: Frozen Scientific Benchmark Plane
            "<rect x='0' y='10' width='536' height='444' rx='6' fill='#f2efe9' stroke='#0369a1' stroke-width='2.5'/>",
            txt(
                24,
                42,
                "PLANE A: FROZEN SCIENTIFIC BENCHMARK",
                16,
                "#0369a1",
                "start",
                700,
                "SF Mono, Menlo, monospace",
            ),
            txt(24, 68, "Protected by SCIENTIFIC_FINGERPRINT (ADR-0001)", 15, "#475569"),
            "<rect x='24' y='92' width='488' height='74' rx='4' fill='#ffffff' stroke='#cbd5e1'/>",
            txt(40, 120, "Core Pipeline (src/etl_benchmark/)", 17, "#18181b", "start", 700),
            txt(
                40,
                146,
                "17 detectors · train-only transforms · 6 fault types · 3+152 sets",
                14,
                "#475569",
            ),
            "<rect x='24' y='184' width='488' height='74' rx='4' fill='#ffffff' stroke='#cbd5e1'/>",
            txt(40, 212, "Frozen Registry v2 & Readiness Ledger", 17, "#18181b", "start", 700),
            txt(
                40,
                238,
                f"{RD['groups_acquired']} groups · {RD['groups_executable']} executable · 0 executed · {RD['detector_cells_technical']}/{RD['detector_cells_total']} tech cells",
                14,
                "#475569",
            ),
            "<rect x='24' y='276' width='488' height='74' rx='4' fill='#ffffff' stroke='#cbd5e1'/>",
            txt(40, 304, "Sealed Archives & Verification Gates", 17, "#18181b", "start", 700),
            txt(
                40,
                330,
                f"23/23 faults caught · L1-L4 mutation · {VER['focused_records_current']}/{VER['focused_records_total']} focused records",
                14,
                "#475569",
            ),
            "<rect x='24' y='370' width='488' height='62' rx='4' fill='#e0f2fe' stroke='#0369a1'/>",
            txt(
                40,
                406,
                "Freeze invariant: scientific + measurement hashes bit-identical",
                15,
                "#1e3a5f",
                "start",
                700,
            ),
            # Divider firewall
            "<line x1='576' y1='12' x2='576' y2='452' stroke='#b45309' stroke-width='3' stroke-dasharray='8 6'/>",
            "<rect x='542' y='188' width='68' height='78' rx='4' fill='#fef3c7' stroke='#b45309' stroke-width='2'/>",
            txt(576, 218, "ZERO", 15, "#9a3412", "middle", 800, "SF Mono, Menlo, monospace"),
            txt(576, 240, "DATA", 15, "#9a3412", "middle", 800, "SF Mono, Menlo, monospace"),
            txt(576, 258, "LEAK", 14, "#9a3412", "middle", 800, "SF Mono, Menlo, monospace"),
            # Right plane: Operational Data & AIOps Platform
            "<rect x='616' y='10' width='536' height='444' rx='6' fill='#f2efe9' stroke='#15803d' stroke-width='2.5'/>",
            txt(
                640,
                42,
                "PLANE B: OPERATIONAL PLATFORM & AIOPS",
                16,
                "#166534",
                "start",
                700,
                "SF Mono, Menlo, monospace",
            ),
            txt(640, 68, "Outside fingerprint · synthetic streams only", 15, "#475569"),
            "<rect x='640' y='92' width='488' height='74' rx='4' fill='#ffffff' stroke='#cbd5e1'/>",
            txt(656, 120, "Storage, Compute & Orchestration", 17, "#18181b", "start", 700),
            txt(
                656,
                146,
                "DuckDB 0.569 s · Spark 4.974 s · dbt · Postgres · GX · Airflow · MLflow",
                14,
                "#475569",
            ),
            "<rect x='640' y='184' width='488' height='74' rx='4' fill='#ffffff' stroke='#cbd5e1'/>",
            txt(656, 212, "Live OpenTelemetry Observability Stack", 17, "#18181b", "start", 700),
            txt(
                656,
                238,
                f"Alloy · Prometheus · Loki · Tempo · Grafana · Alertmanager ({OBS['e2e_steps_verified']} E2E)",
                14,
                "#475569",
            ),
            "<rect x='640' y='276' width='488' height='74' rx='4' fill='#ffffff' stroke='#cbd5e1'/>",
            txt(656, 304, "Exploratory Synthetic AIOps (Zero LLMs)", 17, "#18181b", "start", 700),
            txt(
                656,
                330,
                f"Corpus v2 ({V2['episodes_total']} episodes) · 8-class audit · NLP (#172) · Fusion (#180)",
                14,
                "#475569",
            ),
            "<rect x='640' y='370' width='488' height='62' rx='4' fill='#dcfce7' stroke='#15803d'/>",
            txt(
                656,
                406,
                "Shared authoritative loader: research/publication_facts.py",
                15,
                "#166534",
                "start",
                700,
            ),
        ]
    ),
    "Dual-plane architecture separating frozen scientific benchmark from operational platform",
)
slide(
    "Architecture",
    "".join(
        [
            hdr(
                "Act I · System design",
                "Two physically isolated planes protect scientific validity",
                "ADR-0001 ISOLATION",
                "gov",
                title_size=38,
            ),
            arch_svg,
            foot_src(
                "paper/figures/platform_architecture.pdf · docs/adr/ADR-0001 · experiments/provenance.py"
            ),
        ]
    ),
    tone="bone",
    role="diagram",
    family="flow diagram",
    dominant="dual-plane architecture",
    density="medium",
    colour="blue scientific vs green operational",
    notes=(
        "Walk through ADR-0001 isolation: Plane A is hashed by SCIENTIFIC_FINGERPRINT and remains "
        "frozen; Plane B runs real Docker services and synthetic AIOps with zero access to acquired "
        "scientific datasets."
    ),
)

# Slide 4: Five-Tier Evidence Taxonomy
ev_rows = [
    [
        "<span class='badge hist'>Historical Scientific</span>",
        "3 worked datasets, 152-table pool (100 labelled), 42+86 typed-injection tables, 5-seed runs.",
        "Frozen prior campaign; pool schema filtering preceded splits (descriptive).",
    ],
    [
        "<span class='badge frozen'>Frozen Readiness</span>",
        f"Registry v2 ({RD['groups_acquired']} groups, {RD['groups_executable']} executable, 0 executed), {RD['detector_cells_technical']}/{RD['detector_cells_total']} tech cells, {RD['clusters_outcome_exposed']}/{RD['clusters_total']} exposed.",
        "Zero scientific approvals; awaits #153 review and owner D-01..D-17.",
    ],
    [
        "<span class='badge live'>Live Synthetic E2E</span>",
        f"Real Docker services (Alloy, Prom, Loki, Tempo, Grafana, Alertmanager), {OBS['e2e_steps_verified']}-step E2E.",
        "Exercises synthetic streams only; never touches benchmark datasets.",
    ],
    [
        "<span class='badge aiops'>Exploratory AIOps</span>",
        f"Corpus v2 ({V2['episodes_total']} episodes), local TF-IDF NLP (#172), 5-way fusion (#180), v2 reassessment.",
        "Synthetic operational telemetry; not real-world production incidents.",
    ],
    [
        "<span class='badge gov'>Software Governance</span>",
        f"23/23 scientific faults caught, L1-L4 campaign (37,759 mutants), {VER['focused_records_current']}/{VER['focused_records_total']} focused records.",
        "Bounded code-integrity evidence; never proves scientific truth.",
    ],
]
slide(
    "Evidence tiers",
    "".join(
        [
            hdr(
                "Act I · Epistemic discipline",
                "Five evidence tiers are never conflated in paper or slides",
                "EPISTEMIC CONTRACT",
                "gov",
                title_size=38,
            ),
            D(
                64,
                148,
                1152,
                None,
                "sheet",
                tbl(
                    ["Evidence tier", "Scope & artifacts", "Explicit boundary / limitation"],
                    ev_rows,
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                564,
                1152,
                None,
                "note",
                "Every results slide, table, and manuscript section carries one of these five badges so reviewers can separate frozen scientific results from operational engineering evidence at a glance.",
            ),
            foot_src("paper/main.tex Section I & Appendix F · research/publication_facts.py"),
        ]
    ),
    tone="bone",
    role="definition",
    family="table",
    dominant="five-tier taxonomy",
    density="high",
    colour="five distinct tier badges",
    notes=(
        "Explain why this taxonomy matters: a benchmark that also ships an industrial platform "
        "risks blurring synthetic platform drills with scientific results. Every slide declares its tier."
    ),
)

# Slide 5: Research Questions (RQ1-RQ4 + E1-E2) & Literature Positioning
rq_rows = [
    [
        "RQ1",
        "Rules, classical & neural detectors in one pipeline",
        "Historical (100 pool + 3 sets)",
        "No single winner; column-wise matches IF; neural below +0.02 AP bar.",
    ],
    [
        "RQ2",
        "Per-fault-type competence across 6 defect classes",
        "Historical (synth + 42 UCI)",
        "Narrow specialization; rankings shift with severity and scaling.",
    ],
    [
        "RQ3",
        "Operating-point calibration & temporal prevalence shift",
        "Historical (5 seeds + Bank)",
        "Fixed thresholds break in both directions when prevalence shifts.",
    ],
    [
        "RQ4",
        "Detection runtime & full-pipeline I/O cost share",
        "Historical (300k + 152 sets)",
        "Neural 10-100x slower; IF takes 62% of wall time above 50k rows.",
    ],
    [
        "E1",
        "Real-service observability & collector failure recovery",
        "Live Synthetic E2E (#167)",
        "11/11 E2E steps pass; +8.23% OTel overhead; Alloy recovery verified.",
    ],
    [
        "E2",
        "Classical local NLP & 5-way multimodal fusion",
        "Exploratory AIOps (#172/#180)",
        "Hybrid reaches 1.00 recall but 56.25 FAB/100; NLP drops on unseen logs.",
    ],
]
slide(
    "Research questions",
    "".join(
        [
            hdr(
                "Act I · Scope & positioning",
                "Four scientific questions and two engineering evaluations",
                "RQ1-RQ4 + E1-E2",
                "hist",
                title_size=38,
            ),
            D(
                64,
                142,
                1152,
                None,
                "sheet",
                tbl(
                    ["ID", "Question", "Evidence tier", "Demonstrated outcome"],
                    rq_rows,
                    text_cols=(0, 1, 2, 3),
                    compact=1,
                ),
                "padding:6px 10px",
            ),
            D(
                64,
                512,
                1152,
                122,
                "card slate",
                "<h3>Positioning vs. prior benchmarks</h3>"
                "<p>ADBench (30 models, 57 sets) and AnoShift report ranking metrics (ROC-AUC, AP) without declarative rules, "
                "fault-type breakdowns, or operating-point calibration. This thesis evaluates rules, classical ML, and neural "
                "detectors through one pipeline and adds operational observability without changing historical scientific claims.</p>",
            ),
            foot_src("paper/main.tex Section I & Section II · verification/references.md"),
        ]
    ),
    tone="bone",
    role="context",
    family="editorial",
    dominant="six-row RQ table",
    density="high",
    colour="slate highlight",
    notes=(
        "Separate RQ1-RQ4 (scientific benchmark questions from the historical campaign) from E1-E2 "
        "(operational platform and exploratory AIOps evaluations)."
    ),
)

# Slide 6: 17 Detectors Across 3 Families
det_cards = [
    (
        64,
        "Declarative & Statistical Rules (3)",
        "card slate",
        "<ul>"
        "<li><b>Great Expectations</b>: schema, nulls, uniqueness, bounds</li>"
        "<li><b>Z-score</b>: standardized column-wise deviation</li>"
        "<li><b>IQR</b>: interquartile-range fence rule</li>"
        "</ul>"
        "<p class='note' style='margin-top:12px'>Zero training labels; millisecond fit; blind to cross-column combinations.</p>",
    ),
    (
        464,
        "Classical Unsupervised ML (8)",
        "card slate",
        "<ul>"
        "<li><b>Tree / partition</b>: Isolation Forest</li>"
        "<li><b>Column-wise fast</b>: ECOD, COPOD, HBOS</li>"
        "<li><b>Distance / density</b>: LOF, KNN</li>"
        "<li><b>Boundary / linear</b>: One-Class SVM, PCA</li>"
        "</ul>"
        "<p class='note' style='margin-top:12px'>LOF, KNN, OCSVM skip large pool tables (n=92, 92, 84).</p>",
    ),
    (
        864,
        "Neural Detectors (6)",
        "card accent",
        "<ul>"
        "<li><b>Reconstruction</b>: Autoencoder, VAE, AE1SVM</li>"
        "<li><b>Compact / ensemble</b>: Deep SVDD, Deep Isolation Forest (DIF)</li>"
        "<li><b>Graph local</b>: LUNAR (+ LSTM pilot on sequences)</li>"
        "</ul>"
        "<p class='note' style='margin-top:12px'>CPU-only default PyOD settings; 10-100x slower than column-wise ML.</p>",
    ),
]
slide(
    "17 detectors",
    "".join(
        [
            hdr(
                "Act II · Benchmark instrument",
                "Seventeen detectors across three methodological families",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            *[
                D(x, 148, 352, 344, cls, f"<h3>{t}</h3><div style='margin-top:10px'>{inner}</div>")
                for x, t, cls, inner in det_cards
            ],
            D(
                64,
                516,
                1152,
                114,
                "card",
                "<h3>Unified pipeline contract</h3>"
                "<p>Every detector implements one <code>fit / predict / score</code> interface inside <code>src/etl_benchmark/</code> "
                "with train-only imputation and scaling, 5 random seeds, strict label exclusion during scoring, and unified wall-clock profiling.</p>",
            ),
            foot_src("src/etl_benchmark/detectors/ · paper/main.tex Section III"),
        ]
    ),
    tone="bone",
    role="context",
    family="typographic columns",
    dominant="three detector-family cards",
    density="medium",
    colour="slate + terracotta",
    notes=(
        "Highlight the breadth of the comparison: 3 rules, 8 classical ML models, and 6 neural "
        "models all executed under one pipeline contract with identical train-only preprocessing."
    ),
)

# Slide 7: 6 Defect Types (type_icon pictograms, role="type-icons")
type_meta = [
    ("missing", "Missing values", "Dropped fields, null bursts"),
    ("duplicate", "Duplicate records", "Repeated rows or keys"),
    ("univariate", "Univariate outlier", "Single-column spike"),
    ("multivariate", "Multivariate outlier", "Impossible feature pair"),
    ("drift", "Temporal drift", "Whole distribution shifts"),
    ("invalid", "Invalid format", "Broken type or domain"),
]
t_parts = [
    hdr(
        "Act II · Fault taxonomy",
        "Six concrete ETL defect types tested separately",
        "HISTORICAL BENCHMARK",
        "hist",
        title_size=38,
    )
]
# Draw all card backgrounds before SVG/text elements so DOM stacking never occludes SVG labels.
for idx in range(len(type_meta)):
    col, row = idx % 3, idx // 3
    x = 64 + col * 392
    y = 140 + row * 252
    t_parts.append(D(x, y, 368, 238, "card", ""))
for idx, (kind, label, desc) in enumerate(type_meta):
    col, row = idx % 3, idx // 3
    x = 64 + col * 392
    y = 140 + row * 252
    t_parts.append(type_icon(kind, x, y + 4, 368, 174))
    t_parts.append(
        D(
            x + 16,
            y + 182,
            336,
            None,
            "",
            f"<div style='font:700 18px var(--sans);color:#faf8f5'>{label}</div>"
            f"<div style='font:400 15px var(--sans);color:#cbd5e1'>{desc}</div>",
        )
    )
t_parts.append(
    foot_src(
        "src/etl_benchmark/synthetic/ · each pictogram encodes distinct geometry and a text cue"
    )
)
slide(
    "Six defect types",
    "".join(t_parts),
    tone="dark",
    role="type-icons",
    family="six distinct pictograms",
    dominant="six defect diagrams",
    density="medium",
    colour="terracotta defect cues",
    notes=(
        "Walk through the six distinct ETL fault types. Note why aggregate dataset rankings hide "
        "the answer: missing values and invalid formats are structural, univariate spikes are "
        "marginal, while multivariate combinations and drift require joint or temporal signals."
    ),
)

# Slide 8: 3 Worked Real Regimes + Native PR Panels
pr_svg, _ = pr_panels(64, 140, "bone", w=704, h=504)
slide(
    "Three regimes",
    "".join(
        [
            hdr(
                "Act II · Worked regimes",
                "Unsupervised detection works in only one of three real regimes",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            pr_svg,
            flow(
                796,
                148,
                420,
                [
                    "<div class='card slate'><h3>Cardio (9.6% rare, distinct)</h3>"
                    "<p>Isolation Forest reaches <b>F1 = 0.62</b> and <b>AP = 0.70</b> (0.80 single-seed curve). "
                    "Rare, distributionally separated anomalies suit unsupervised ML.</p></div>",
                    "<div class='card accent'><h3>Credit Card Fraud (0.17% mixed)</h3>"
                    "<p>Best F1 across 17 detectors is <b>0.35</b> (Deep SVDD, prec. 0.26); HBOS leads precision "
                    "at <b>0.34</b> (recall 0.32). Rarity limits precision.</p></div>",
                    "<div class='card'><h3>Water Quality (61% majority)</h3>"
                    "<p>The labelled class is a majority, not a rare outlier. Every unsupervised method sits at chance.</p></div>",
                ],
                maxh=496,
                gap=16,
            ),
            foot_src("slides/art/data/pr_curves.json · paper/main.tex Table II & Fig. 1"),
        ]
    ),
    tone="bone",
    role="evidence",
    family="curves",
    dominant="2x2 PR curves",
    density="high",
    colour="ink best vs dashed worst",
    notes=(
        "The first practical lesson from real data: before debating rules versus ML, verify whether "
        "the target defect actually forms a rare, distributionally distinct minority."
    ),
)
