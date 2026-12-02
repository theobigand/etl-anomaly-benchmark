# ruff: noqa: E501
"""Slides 1-8: Framing, dual-plane architecture, epistemic contract, and Plane A benchmark setup."""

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

# Slide 1: Cover (dark 1 of 5)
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
                "background:linear-gradient(90deg,rgba(11,13,16,.22) 0%,rgba(17,19,21,.90) 44%,rgba(17,19,21,.97) 100%)",
            ),
            D(520, 56, 696, 3, "rule"),
            flow(
                520,
                80,
                696,
                [
                    "<div class='k'>ESILV M2 Data &amp; AI &nbsp;/&nbsp; Master Thesis Defense</div>",
                    "<h1 style='font-size:48px;line-height:1.06;color:#fbfbf9'>Controlled Batch-Level and Protocol-Aware Data-Quality Fault Detection in <span class='ember'>ETL Data Loads</span></h1>",
                    "<p style='font-size:19px;line-height:1.42;color:#cbd5e1'>A dual-plane research benchmark and observable data platform uniting 17 detectors across 6 fault classes, 235 technically executable v2 dataset groups, live OpenTelemetry observability, and leak-audited classical AIOps.</p>",
                    "<div style='display:grid;grid-template-columns:repeat(4,1fr);gap:18px;border-top:1px solid #ffffff28;padding-top:18px;margin-top:8px'>"
                    "<div class='stat sm' style='position:static'><span class='num ember'>17</span><span class='lab'>detectors behind one interface</span></div>"
                    f"<div class='stat sm' style='position:static'><span class='num'>{RD['groups_technically_executable']}</span><span class='lab'>v2 groups dry-run ready</span></div>"
                    f"<div class='stat sm' style='position:static'><span class='num steel'>{OBS['e2e_steps_verified']}/{OBS['e2e_steps_verified']}</span><span class='lab'>live Docker OTel checks</span></div>"
                    f"<div class='stat sm' style='position:static'><span class='num'>{V2['episodes_total']}</span><span class='lab'>Corpus v2 AIOps episodes</span></div>"
                    "</div>",
                    "<div class='src' style='margin-top:14px;color:#cbd5e1'>Theo Bigand &nbsp;/&nbsp; github.com/theobigand/etl-anomaly-benchmark &nbsp;/&nbsp; 2026-11-30</div>",
                ],
                maxh=580,
                gap=18,
            ),
        ]
    ),
    tone="dark",
    role="cover",
    family="image-led",
    dominant="cover plate + swiss title grid",
    density="low",
    image="photo 1672px",
    light="raking, lower left",
    colour="obsidian ink + vermilion + prussian",
    notes=(
        "Welcome the jury and state the thesis in one sentence: controlled batch-level and "
        "protocol-aware data-quality fault detection paired with operational observability in "
        "ETL-style data loads. Emphasize upfront that the scientific benchmark plane is frozen "
        "and physically isolated from the live synthetic data platform."
    ),
)

# Slide 2: Motivation (asymmetric two-column Swiss editorial, zero 3-card grid)
s2_rows = [
    [
        "Offline ML benchmarks",
        "Rank detectors by aggregate AUC or AP on static tables",
        "Omit declarative rules, per-fault recall, thresholds, and pipeline I/O",
    ],
    [
        "Declarative data quality",
        "Check schema, null rates, and uniqueness in milliseconds",
        "Catch only anticipated invariants; blind to multivariate drift",
    ],
    [
        "Runtime observability",
        "Collect metrics, logs, and traces across task runs",
        "Blind to silent data corruption when jobs exit with code 0",
    ],
]
slide(
    "Problem framing",
    "".join(
        [
            hdr(
                "Part 1 / Problem framing",
                "Three disconnected practices leave silent ETL corruption uncovered",
                "RESEARCH MOTIVATION",
                title_size=36,
            ),
            flow(
                64,
                148,
                384,
                [
                    "<div class='block'><h3>Why single-ranking advice fails</h3>"
                    "<p>No redistributable open-licence dataset of real production ETL incidents with "
                    "verified per-batch ground truth exists. Teams therefore inherit contradictory advice "
                    "from offline ML papers, schema validators, and infrastructure monitors.</p></div>",
                    "<div class='callout accent' style='margin-top:6px'><h3>Unified thesis design</h3>"
                    "<p>Evaluate rules, classical models, and neural detectors head-to-head per defect type, "
                    "resolve technical execution across 235 multi-modal groups without breaking the scientific "
                    "freeze, and couple data checks with live OpenTelemetry signals.</p></div>",
                ],
                maxh=490,
                gap=18,
            ),
            D(472, 148, 1, 470, "vr"),
            D(
                498,
                148,
                718,
                None,
                "sheet",
                tbl(
                    ["Community / layer", "What it measures well", "Structural blind spot"],
                    s2_rows,
                    anom={(0, 2), (1, 2), (2, 2)},
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
            ),
            D(
                498,
                474,
                718,
                None,
                "callout subtle",
                "<p><b>Core thesis claim:</b> broad ETL defect coverage requires matching the detector "
                "family to the fault regime, governing operating points under prevalence shift, and "
                "correlating silent data-quality signals with runtime telemetry.</p>",
            ),
            foot_src("paper/main.tex Section I / all claims bound to explicit evidence scopes"),
        ]
    ),
    tone="bone",
    role="claim",
    family="editorial",
    dominant="asymmetric thesis framing + gap table",
    density="medium",
    colour="prussian structure + vermilion gaps",
    notes=(
        "Walk down the right-hand table to contrast the three silos: offline ML benchmarks hide "
        "per-defect specialization, declarative rules miss unanticipated multivariate or drift "
        "faults, and runtime observability misses silent corruption when pipelines exit cleanly."
    ),
)

# Slide 3: Dual-Plane Architecture SVG (ADR-0001)
arch_svg = svg(
    64,
    140,
    1152,
    486,
    "".join(
        [
            # Left plane: Plane A
            "<rect x='0' y='8' width='536' height='466' fill='#f3f2ee' stroke='#1b4d7e' stroke-width='2'/>",
            txt(
                24,
                38,
                "PLANE A: FROZEN SCIENTIFIC BENCHMARK",
                15,
                "#1b4d7e",
                "start",
                700,
                "SF Mono, Menlo, monospace",
            ),
            txt(24, 62, "Recipe-2 SHA-256: 00bc79c1...5d61 (ADR-0001)", 14, "#475569"),
            "<rect x='24' y='84' width='488' height='80' fill='#ffffff' stroke='#11131522'/>",
            txt(
                40,
                112,
                "1. Benchmark Core (src/etl_benchmark/ + experiments/)",
                16,
                "#111315",
                "start",
                700,
            ),
            txt(
                40,
                138,
                "17 detectors (3 rules, 8 ML, 6 neural) / 3 worked + 152 pool tables",
                14,
                "#475569",
            ),
            "<rect x='24' y='182' width='488' height='80' fill='#ffffff' stroke='#11131522'/>",
            txt(40, 210, "2. Dataset Registry v2 & Protocol Engine", 16, "#111315", "start", 700),
            txt(
                40,
                236,
                f"{RD['groups_acquired']} groups / {RD['participations_dry_run_passed']}/{RD['participations_dry_run_total']} dry runs / {RD['relational_views_verified']}/37 rel. views / {RD['groups_executed']} executed",
                14,
                "#475569",
            ),
            "<rect x='24' y='280' width='488' height='80' fill='#ffffff' stroke='#11131522'/>",
            txt(40, 308, "3. Sealed Archives & L1-L4 Verification", 16, "#111315", "start", 700),
            txt(
                40,
                334,
                f"23/23 faults caught / L1-L4 mutation / {VER['focused_records_current']}/{VER['focused_records_total']} focused records current",
                14,
                "#475569",
            ),
            "<rect x='24' y='380' width='488' height='72' fill='#eff6ff' stroke='#1b4d7e'/>",
            txt(
                40,
                412,
                "Freeze invariant: scientific and measurement hashes invariant",
                15,
                "#1b4d7e",
                "start",
                700,
            ),
            txt(
                40,
                436,
                "47 batch-approved / 0 executed / 0 owner approvals signed",
                14,
                "#1e3a8a",
            ),
            # Divider firewall
            "<line x1='576' y1='8' x2='576' y2='474' stroke='#c2410c' stroke-width='2.5' stroke-dasharray='8 6'/>",
            "<rect x='540' y='194' width='72' height='82' fill='#fff7ed' stroke='#c2410c' stroke-width='2'/>",
            txt(576, 224, "ZERO", 15, "#9a3412", "middle", 800, "SF Mono, Menlo, monospace"),
            txt(576, 246, "DATA", 15, "#9a3412", "middle", 800, "SF Mono, Menlo, monospace"),
            txt(576, 266, "LEAK", 14, "#9a3412", "middle", 800, "SF Mono, Menlo, monospace"),
            # Right plane: Plane B
            "<rect x='616' y='8' width='536' height='466' fill='#f3f2ee' stroke='#0f766e' stroke-width='2'/>",
            txt(
                640,
                38,
                "PLANE B: INDUSTRIAL PLATFORM & AIOPS",
                15,
                "#0f766e",
                "start",
                700,
                "SF Mono, Menlo, monospace",
            ),
            txt(640, 62, "Outside scientific fingerprint / synthetic fixtures only", 14, "#475569"),
            "<rect x='640' y='84' width='488' height='80' fill='#ffffff' stroke='#11131522'/>",
            txt(656, 112, "4. Medallion ELT, Quality & MLOps Stack", 16, "#111315", "start", 700),
            txt(
                656,
                138,
                f"DuckDB {OBS['duckdb_100k_s']:.3f}s / Spark {OBS['spark_100k_s']:.3f}s / dbt / Postgres / GX / Airflow / MLflow",
                14,
                "#475569",
            ),
            "<rect x='640' y='182' width='488' height='80' fill='#ffffff' stroke='#11131522'/>",
            txt(
                656, 210, "5. Live OpenTelemetry & LGTM Observability", 16, "#111315", "start", 700
            ),
            txt(
                656,
                236,
                f"Alloy -> Prometheus, Loki, Tempo, Grafana 13.3 ({OBS['e2e_steps_verified']}/{OBS['e2e_steps_verified']} E2E)",
                14,
                "#475569",
            ),
            "<rect x='640' y='280' width='488' height='80' fill='#ffffff' stroke='#11131522'/>",
            txt(656, 308, "6. Classical Local AIOps (Zero LLMs)", 16, "#111315", "start", 700),
            txt(
                656,
                334,
                f"Corpus v2 ({V2['episodes_total']} episodes) / 0 leak findings / NLP + 5-way fusion",
                14,
                "#475569",
            ),
            "<rect x='640' y='380' width='488' height='72' fill='#f0fdfa' stroke='#0f766e'/>",
            txt(
                656,
                412,
                "Synchronized publication facts: research/publication_facts.py",
                15,
                "#0f766e",
                "start",
                700,
            ),
            txt(
                656,
                436,
                "Feeds paper PDF, 32-slide deck, and static interactive explorer",
                14,
                "#115e59",
            ),
        ]
    ),
    "Dual-plane architecture separating frozen scientific benchmark from operational platform",
)
slide(
    "Dual-plane architecture",
    "".join(
        [
            hdr(
                "Part 1 / System architecture",
                "Two physically isolated planes keep scientific evidence uncontaminated",
                "ADR-0001 ISOLATION",
                title_size=36,
            ),
            arch_svg,
            foot_src(
                "paper/figures/platform_architecture.pdf / docs/architecture/adr/ADR-0001 / experiments/provenance.py"
            ),
        ]
    ),
    tone="bone",
    role="diagram",
    family="flow diagram",
    dominant="dual-plane architecture diagram",
    density="medium",
    colour="prussian plane A vs teal plane B",
    notes=(
        "Point to the vermilion firewall down the middle. Plane A holds the frozen benchmark, "
        "Registry v2 readiness tooling, and sealed archives under recipe-2 SHA-256 hashing. "
        "Plane B runs containerized data engineering, live observability, and synthetic AIOps "
        "without ever opening acquired benchmark datasets."
    ),
)

# Slide 4: Five Epistemic Evidence Scopes (plain hairline table, zero badge pills)
ev_rows = [
    [
        "1. Empirical Benchmark",
        "3 worked datasets, 152-table pool (100 labelled), 42+86 typed-injection tables, 5 seeds.",
        "Frozen prior campaign; pool schema filtering preceded splits (bounded via replay).",
    ],
    [
        "2. Engineering Readiness",
        f"Registry v2 ({RD['groups_acquired']} groups, {RD['participations_dry_run_passed']}/{RD['participations_dry_run_total']} dry runs, {RD['relational_views_verified']}/37 rel. views, protocol_engine.py).",
        f"Technical readiness only; {RD['groups_executable']} batch-approved, {RD['groups_executed']} executed under freeze.",
    ],
    [
        "3. Live Synthetic Stack",
        f"Docker Compose services (Alloy, Prom, Loki, Tempo, Grafana, Alertmanager), {OBS['e2e_steps_verified']}/{OBS['e2e_steps_verified']} E2E.",
        "Exercises synthetic streams only; never reads acquired scientific datasets.",
    ],
    [
        "4. Exploratory AIOps",
        f"Corpus v2 ({V2['episodes_total']} synthetic episodes), local TF-IDF NLP, 5-way multimodal fusion.",
        "Synthetic operational telemetry; not real-world production incidents.",
    ],
    [
        "5. Software Governance",
        f"23/23 scientific faults caught, L1-L4 campaign (37,759 mutants), {VER['focused_records_current']}/{VER['focused_records_total']} focused records.",
        "Bounded implementation fidelity; never proves statistical truth or peer review.",
    ],
]
slide(
    "Evidence scopes",
    "".join(
        [
            hdr(
                "Part 1 / Epistemic discipline",
                "Five evidence scopes are separated across every result and claim",
                "EPISTEMIC CONTRACT",
                title_size=36,
            ),
            D(
                64,
                148,
                1152,
                None,
                "sheet",
                tbl(
                    [
                        "Evidence scope",
                        "Authoritative scope & artifacts",
                        "Explicit boundary / limit",
                    ],
                    ev_rows,
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
            ),
            D(
                64,
                530,
                1152,
                None,
                "callout",
                "<p><b>Why this discipline matters:</b> engineering drills and synthetic AIOps "
                "validate platform contracts and trade-offs, while scientific detector claims remain "
                "bound strictly to frozen benchmark archives or future reviewer-approved campaigns.</p>",
            ),
            foot_src("paper/main.tex Section I & Appendix F / research/publication_facts.py"),
        ]
    ),
    tone="bone",
    role="definition",
    family="table",
    dominant="five-scope epistemic matrix",
    density="high",
    colour="monochrome hairline + prussian rule",
    notes=(
        "Clarify how the jury should read every number in the talk: we never blur synthetic "
        "container drills or software mutation scores with empirical scientific detector evidence."
    ),
)

# Slide 5: Research Questions (RQ1-RQ4 + E1-E2)
rq_rows = [
    [
        "RQ1",
        "Rules vs. classical vs. neural detectors in one ETL pipeline",
        "3 worked + 100 labelled pool",
        "No single winner; column-wise matches IF; neural below +0.02 AP bar.",
    ],
    [
        "RQ2",
        "Per-fault competence across 6 ETL defect types and severities",
        "3 synthetic + 42 UCI + 86 mixed",
        "Sharp family specialization; rankings cross as severity or scale changes.",
    ],
    [
        "RQ3",
        "Operating-point calibration and chronological prevalence shift",
        "5-seed sweeps + Bank Marketing",
        "Fixed thresholds break in both directions when prevalence moves.",
    ],
    [
        "RQ4",
        "Computational cost and full pipeline I/O vs. detection share",
        "1k-300k scaling + 152 pool runs",
        "Rules ms; neural exceeds 300s budget; IF detection is 62% above 50k rows.",
    ],
    [
        "E1",
        "Multi-modal corpus readiness without flattening schemas",
        "235 v2 groups / 5 protocols",
        "245/246 dry runs & 37/37 rel. views pass; 0 executed under freeze.",
    ],
    [
        "E2",
        "Live observability + leak-audited local AIOps without LLMs",
        "11-step E2E + 960 Corpus v2",
        "Hybrid reaches 1.00 recall across domains; unseen logs cause 56.25 FAB/100.",
    ],
]
slide(
    "Research questions",
    "".join(
        [
            hdr(
                "Part 1 / Research agenda",
                "Four scientific research questions and two engineering objectives",
                "RQ1-RQ4 + E1-E2",
                title_size=36,
            ),
            D(
                64,
                148,
                1152,
                None,
                "sheet",
                tbl(
                    ["ID", "Question / objective", "Evaluation scope", "Summary finding"],
                    rq_rows,
                    text_cols=(0, 1, 2, 3),
                    compact=1,
                ),
            ),
            D(
                64,
                536,
                1152,
                None,
                "callout subtle",
                "<p><b>Positioning against prior work:</b> unlike ADBench (no declarative rule baseline, "
                "no ETL pipeline overhead) or unverified ML-in-ETL proposals, every detector runs behind "
                "one contract with train-only preprocessing, explicit skip records, and negative results kept.</p>",
            ),
            foot_src(
                "paper/main.tex Section I & Section III / 36 verified bibliographic references"
            ),
        ]
    ),
    tone="bone",
    role="claim",
    family="table",
    dominant="six-row RQ synthesis table",
    density="high",
    colour="prussian RQ anchors",
    notes=(
        "Give the roadmap of the defense: RQ1 through RQ4 establish empirical detector behavior "
        "on Plane A, E1 resolves technical readiness on the 235-group v2 corpus, and E2 validates "
        "the live industrial observability and classical AIOps platform on Plane B."
    ),
)

# Slide 6: Six Controlled ETL Fault Types (role="type-icons", all 6 distinct diagrams)
icon_specs = [
    ("missing", 64, 144, "Missing values", "Null injection -> declarative not-null rules"),
    ("duplicate", 460, 144, "Exact duplicates", "Repeated rows -> transform deduplication"),
    ("univariate", 856, 144, "Univariate outliers", "Single-column spike -> Z-score / IQR"),
    ("multivariate", 64, 396, "Multivariate outliers", "Broken correlation -> IF / VAE / DIF"),
    ("drift", 460, 396, "Temporal drift", "Recent distribution shift -> windowed KS/PSI"),
    ("invalid", 856, 396, "Invalid formats", "Domain or string violation -> schema + bounds"),
]
icon_blocks = []
for kind, ix, iy, title, desc in icon_specs:
    icon_blocks.append(type_icon(kind, ix, iy, 360, 170))
    icon_blocks.append(
        D(
            ix,
            iy + 176,
            360,
            None,
            "",
            f"<div style='font:700 17px/1.2 var(--cond);color:#111315'>{title}</div>"
            f"<div style='font:400 14px/1.3 var(--sans);color:#475569;margin-top:2px'>{desc}</div>",
        )
    )
slide(
    "Six fault types",
    "".join(
        [
            hdr(
                "Part 2 / Plane A methodology",
                "Six controlled ETL fault classes test distinct structural mechanisms",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            *icon_blocks,
            foot_src("src/etl_benchmark/synthetic.py / paper/main.tex Section III-E"),
        ]
    ),
    tone="bone",
    role="type-icons",
    family="six distinct",
    dominant="six structural defect diagrams",
    density="medium",
    colour="high-contrast defect pictograms",
    notes=(
        "Explain why aggregate mixed-label scores mislead: an ETL load can fail through six "
        "structurally different mechanisms, from null cells and exact duplicates to broken "
        "cross-column correlations and temporal distribution drift."
    ),
)

# Slide 7: Benchmark Protocol & 17-Detector Registry
reg_rows = [
    ["Rules (3)", "Z-score, IQR, Great Expectations", "None", "Full table; millisecond CPU"],
    [
        "Classical ML (8)",
        "IF, LOF, OCSVM, ECOD, COPOD, HBOS, KNN, PCA",
        "None",
        "Skip LOF/KNN >50k, OCSVM >20k",
    ],
    [
        "Neural (6)",
        "Autoencoder, VAE, Deep SVDD, DIF, AE1SVM, LUNAR",
        "20k train rows",
        "CPU out-of-the-box; 300s cap",
    ],
    [
        "Reference stages",
        "Transform deduplication, per-row drift, LSTM pilot",
        "Window = 10",
        "Reported separately from registry",
    ],
]
proto_svg = svg(
    64,
    152,
    436,
    460,
    "".join(
        [
            "<rect x='0' y='0' width='436' height='74' fill='#f3f2ee' stroke='#11131522'/>",
            txt(18, 28, "1. Partition first (70 / 15 / 15)", 16, "#111315", "start", 700),
            txt(18, 52, "Stratified, identity-grouped, or chronological", 14, "#475569"),
            "<line x1='218' y1='74' x2='218' y2='106' stroke='#1b4d7e' stroke-width='2'/>",
            "<rect x='0' y='106' width='436' height='74' fill='#f3f2ee' stroke='#11131522'/>",
            txt(18, 134, "2. Train-only preprocessing", 16, "#111315", "start", 700),
            txt(18, 158, "Imputation, scaling, encoding fitted on train only", 14, "#475569"),
            "<line x1='218' y1='180' x2='218' y2='212' stroke='#1b4d7e' stroke-width='2'/>",
            "<rect x='0' y='212' width='436' height='74' fill='#f3f2ee' stroke='#11131522'/>",
            txt(18, 240, "3. Unified fit / predict / score", 16, "#111315", "start", 700),
            txt(18, 264, "5 seeds; higher score = more anomalous", 14, "#475569"),
            "<line x1='218' y1='286' x2='218' y2='318' stroke='#1b4d7e' stroke-width='2'/>",
            "<rect x='0' y='318' width='436' height='126' fill='#eff6ff' stroke='#1b4d7e'/>",
            txt(18, 348, "4. Leakage & audit invariants", 16, "#1b4d7e", "start", 700),
            txt(18, 374, "23 deliberate scientific defects caught by tests", 14, "#1e3a8a"),
            txt(18, 398, "Every skip recorded; exact seed positions saved", 14, "#1e3a8a"),
            txt(18, 422, "Timings measure detection stage only, not full ETL", 14, "#1e3a8a"),
        ]
    ),
    "Four-stage benchmark evaluation protocol",
)
slide(
    "Protocol & registry",
    "".join(
        [
            hdr(
                "Part 2 / Plane A methodology",
                "Seventeen detectors behind one contract with leakage guardrails",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            proto_svg,
            D(
                532,
                152,
                684,
                None,
                "sheet",
                tbl(
                    ["Family", "Detectors", "Fit cap", "Scaling & budget policy"],
                    reg_rows,
                    text_cols=(0, 1, 2, 3),
                    compact=1,
                ),
            ),
            D(
                532,
                474,
                684,
                None,
                "callout accent",
                "<p><b>Methodological boundary:</b> neural models are evaluated as out-of-the-box CPU "
                "configurations without hyperparameter tuning; all protocols and hypotheses were "
                "committed before execution, and failed hypotheses remain published.</p>",
            ),
            foot_src("src/etl_benchmark/detectors/ / paper/main.tex Section III"),
        ]
    ),
    tone="bone",
    role="context",
    family="editorial",
    dominant="protocol flow + 17-detector registry",
    density="medium",
    colour="prussian flow + vermilion caveat",
    notes=(
        "Explain the four-step evaluation harness: split first, fit preprocessing on training "
        "rows only, score all 17 detectors on identical partitions across 5 seeds, and record "
        "every scaling skip instead of silently dropping slow methods."
    ),
)

# Slide 8: Three Worked Regimes (native PR curves)
pr_svg, _ = pr_panels(64, 136, "bone", w=744, h=500)
slide(
    "Three worked regimes",
    "".join(
        [
            hdr(
                "Part 2 / RQ1 worked datasets",
                "Unsupervised detection succeeds only when anomalies are rare outliers",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            pr_svg,
            flow(
                836,
                148,
                380,
                [
                    "<div class='callout verified'><h3>Cardio (9.6% rare outliers)</h3>"
                    "<p>Anomalies are rare and distributionally distinct: Isolation Forest reaches "
                    "<b>F1 0.62</b>, <b>AP 0.70</b>, ROC-AUC 0.94.</p></div>",
                    "<div class='callout'><h3>Credit Card (0.17% mixed fraud)</h3>"
                    "<p>Extreme imbalance compresses precision: Deep SVDD reaches best <b>F1 0.35</b> "
                    "and HBOS leads precision at <b>0.34</b> (recall 0.32).</p></div>",
                    "<div class='callout accent'><h3>Water Quality (61% majority)</h3>"
                    "<p>Every detector sits at chance (ROC 0.45 to 0.51, AP within 0.05 of 0.61 base "
                    "rate): a clean negative control proving prevalence governs feasibility.</p></div>",
                ],
                maxh=490,
                gap=18,
            ),
            foot_src(
                "slides/art/data/pr_curves.json / paper/figures/pr_curves.pdf / seed 42 test split"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="curves",
    dominant="four native PR curve panels",
    density="medium",
    colour="teal rare vs prussian fraud vs vermilion majority",
    notes=(
        "These four panels bracket when unsupervised anomaly detection works at all. On Cardio, "
        "anomalies are rare and distributionally distinct so learned models separate them cleanly. "
        "On Credit Card Fraud, extreme imbalance compresses precision. On Water Quality, the "
        "target covers 61 percent of rows, so every unsupervised method stays at the base rate."
    ),
)
