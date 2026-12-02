# ruff: noqa: E501
"""Slides 9-23: Plane A pool & per-type findings, Dataset Registry v2 utilization, and Plane B platform."""

from __future__ import annotations

import pathlib
import random
import sys

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
if str(ROOT / "research") not in sys.path:
    sys.path.insert(0, str(ROOT / "research"))

import publication_facts  # noqa: E402
from deck_lib import (  # noqa: E402
    MATRIX,
    TYPES,
    D,
    flow,
    foot_src,
    hbar_svg,
    hdr,
    interval_dots,
    matrix,
    padfield,
    severity_panels,
    slide,
    svg,
    tbl,
    txt,
)

FACTS = publication_facts.load_facts(ROOT, include_aiops_v1=False)
RD = FACTS["readiness"]
OBS = FACTS["observability"]

# Slide 9: 152-Table Historical Pool (dark 2 of 5; exports _cells len 152 & labelled len 100)
_cells = [(col, r) for r in range(8) for col in range(19)]
random.Random(24).shuffle(_cells)
labelled = set(_cells[:100])
_raised_demo = {(2, 1): "raised", (9, 3): "raised", (14, 5): "raised"}

slide(
    "152-table pool",
    "".join(
        [
            padfield(19, 8, _raised_demo, seed=21, mark=labelled, dim_unmarked=True),
            D(
                0,
                0,
                1280,
                720,
                "scrim",
                "",
                "background:linear-gradient(0deg,rgba(11,13,16,.93) 0,rgba(11,13,16,.76) 26%,rgba(11,13,16,.14) 52%),linear-gradient(90deg,rgba(11,13,16,.86) 0%,rgba(11,13,16,.52) 58%,rgba(11,13,16,.14) 100%)",
            ),
            D(64, 42, 720, None, "k", "Part 2 / Plane A historical corpus"),
            D(860, 42, 356, None, "scope", "EMPIRICAL BENCHMARK"),
            flow(
                64,
                172,
                880,
                [
                    "<h1 style='font-size:68px;line-height:1.02;color:#fbfbf9'>Scaling from three tables to a <span class='ember'>152-dataset pool</span></h1>",
                    "<p class='lede' style='color:#cbd5e1;margin-top:12px'>36 ADBench and 116 curated UCI tables pinned by SHA-256 checksums: 100 labelled anomaly problems across 80 distinct sources plus clean carriers for numeric and mixed-schema fault injection.</p>",
                    "<div style='display:flex;gap:42px;margin-top:18px'>"
                    "<div class='stat sm' style='position:static'><span class='num ember'>152</span><span class='lab'>checksum-pinned tables</span></div>"
                    "<div class='stat sm' style='position:static'><span class='num'>100</span><span class='lab'>labelled problems (80 sources)</span></div>"
                    "<div class='stat sm' style='position:static'><span class='num steel'>42 + 86</span><span class='lab'>typed-injection carriers</span></div>"
                    "</div>",
                ],
                maxh=420,
                gap=14,
            ),
            D(
                64,
                638,
                1152,
                None,
                "note",
                "One pad per pool table (152); the 100 lit pads are the labelled problems. Raised pads show the anomalous share.",
            ),
        ]
    ),
    tone="dark",
    role="pool-pads",
    family="coded plate",
    dominant="152 pads, 100 lit",
    density="low",
    image="SVG plate",
    light="raking, lower left",
    colour="obsidian + amber lit pads",
    notes=(
        "Move from the three worked benchmarks to the 152-dataset pool: 100 labelled anomaly "
        "problems across 80 independent sources, alongside 42 numeric UCI tables and 86 "
        "mixed-schema carriers for controlled typed fault injection."
    ),
)

# Slide 10: RQ1 100 Labelled Problems Interval Plot
pool_ap = [
    ("ECOD", 0.240, 0.191, 0.305),
    ("One-Class SVM", 0.240, 0.177, 0.307),
    ("HBOS", 0.237, 0.176, 0.311),
    ("DIF", 0.226, 0.173, 0.272),
    ("VAE", 0.216, 0.163, 0.279),
    ("COPOD", 0.216, 0.162, 0.314),
    ("Isolation Forest", 0.215, 0.158, 0.293),
    ("AE1SVM", 0.210, 0.172, 0.253),
    ("Autoencoder", 0.205, 0.150, 0.240),
    ("Z-score", 0.203, 0.164, 0.279),
    ("KNN", 0.203, 0.172, 0.284),
    ("LUNAR", 0.183, 0.153, 0.225),
    ("Deep SVDD", 0.181, 0.147, 0.226),
    ("PCA", 0.178, 0.152, 0.219),
    ("LOF", 0.165, 0.153, 0.237),
    ("IQR", 0.144, 0.117, 0.191),
    ("Great Expectations", 0.115, 0.105, 0.123),
]
slide(
    "Pool ranking",
    "".join(
        [
            hdr(
                "Part 2 / RQ1 aggregate benchmark",
                "No universal detector wins across 100 labelled problems",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            interval_dots(
                64,
                134,
                700,
                pool_ap,
                "bone",
                vmin=0.09,
                vmax=0.33,
                row_h=27,
                hl=("Great Expectations",),
                axis_label="median AP with 95% interval (100 problems, 5 seeds)",
            ),
            flow(
                792,
                148,
                424,
                [
                    "<div class='block'><h3>Aggregate parity across families</h3>"
                    "<ul>"
                    "<li>Every detector ranks first on at least 2 problems and none exceeds 13.</li>"
                    "<li>Fast column-wise models (ECOD 0.240, HBOS 0.237, COPOD 0.216) match Isolation Forest (0.215).</li>"
                    "<li>Best neural median (DIF 0.226) stays below best classical (0.240), missing the +0.02 bar.</li>"
                    "</ul></div>",
                    "<div class='callout accent'><h3>Source-clustered &amp; replay bounds</h3>"
                    "<p>Resampling all 80 independent sources with Holm adjustment leaves only Great Expectations "
                    "clearly below Isolation Forest (p = 0.000). An exploratory train-only replay shifts neural "
                    "median AP by at most 0.001 (Backup Slide 29).</p></div>",
                ],
                maxh=490,
                gap=18,
            ),
            foot_src("paper/main.tex Section IV-B & Table IV / 80-source Holm bootstrap"),
        ]
    ),
    tone="bone",
    role="evidence",
    family="interval",
    dominant="17-detector AP interval plot",
    density="high",
    colour="ink intervals + vermilion GE baseline",
    notes=(
        "Show the overlapping 95 percent intervals: on aggregate across 100 labelled problems, "
        "no single algorithm dominates. Cheap column-wise detectors match Isolation Forest, "
        "neural models add no aggregate lift, and Great Expectations is built for schema rules "
        "rather than rare-class labels."
    ),
)

# Slide 11: RQ2 Cividis Per-Type Recall Matrix
sel_methods = [
    ("GE", "Great Expectations"),
    ("Z-score", "Z-score"),
    ("IQR", "IQR"),
    ("IF", "Isolation Forest"),
    ("ECOD", "ECOD"),
    ("HBOS", "HBOS"),
    ("LOF", "LOF"),
    ("VAE", "VAE"),
    ("DIF", "DIF"),
    ("LUNAR", "LUNAR"),
]
mdata = MATRIX["data"]
mat_rows = [lab for key, lab in sel_methods if key in mdata]
mat_data = [[mdata[key][t] for t in TYPES] for key, _ in sel_methods if key in mdata]
col_best = [max(range(len(mat_rows)), key=lambda r: mat_data[r][c]) for c in range(len(TYPES))]
best_cells = {(col_best[c], c) for c in range(len(TYPES))}
mat_svg, _ = matrix(
    64,
    144,
    mat_rows,
    ["missing", "dup", "univar", "multivar", "drift", "invalid"],
    mat_data,
    92,
    40,
    "bone",
    best=best_cells,
    font=15,
    label_w=172,
    unit="recall",
)
slide(
    "Per-type specialization",
    "".join(
        [
            hdr(
                "Part 2 / RQ2 per-fault competence",
                "Each detector family owns a narrow band of ETL defects",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            mat_svg,
            flow(
                836,
                148,
                380,
                [
                    "<div class='block'><h3>Complementary specialization</h3>"
                    "<ul>"
                    "<li><b>Declarative rules</b> own missing values (1.00); blind to multivariate pairs (&le; 0.04).</li>"
                    "<li><b>Deduplication stage</b> owns exact duplicates (1.00 vs. &le; 0.39 for all detectors).</li>"
                    "<li><b>Statistical rules</b> catch univariate spikes in milliseconds.</li>"
                    "<li><b>Learned models</b> add multivariate outliers (IF 0.89, VAE 0.92, DIF 1.00).</li>"
                    "</ul></div>",
                    "<div class='callout accent'><h3>Clean-row false-alarm trade-off</h3>"
                    "<p>LUNAR leads synthetic drift (0.65) only by flagging 41% of clean rows. "
                    "Row-level drift scores 0.00; windowed monitoring is required.</p></div>",
                ],
                maxh=490,
                gap=16,
            ),
            foot_src(
                "slides/art/recall_matrix.json / paper/figures/heatmap_full.pdf / Cividis scale"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="matrix",
    dominant="Cividis recall heatmap",
    density="high",
    colour="Cividis perceptual scale",
    notes=(
        "This matrix is the central scientific finding of RQ2. Aggregate scores compress opposing "
        "strengths into similar averages, whereas breaking recall down by fault type reveals "
        "strict complementarity between declarative rules, statistical rules, deduplication, and ML."
    ),
)

# Slide 12: RQ2 Severity Shifts the Ranking (role="severity")
sev_svg = severity_panels(
    64,
    144,
    1152,
    364,
    "bone",
    {
        "univariate_outlier": [("zscore", "A"), ("isolation_forest", "D"), ("iqr", "B")],
        "multivariate_outlier": [("isolation_forest", "A"), ("lof", "D"), ("zscore", "B")],
        "temporal_drift": [("drift", "D"), ("isolation_forest", "A"), ("lof", "B")],
    },
)
slide(
    "Severity sensitivity",
    "".join(
        [
            hdr(
                "Part 2 / RQ2 severity sweep",
                "Detector rankings cross as fault severity varies from 0.5x to 5x",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            sev_svg,
            D(
                64,
                532,
                1152,
                None,
                "callout accent subtle",
                "<p><b>Why single-magnitude benchmarks mislead:</b> univariate spikes saturate at 0.5x, "
                "multivariate IQR jumps from 0.04 to 1.00 once values cross its fence, and on temporal "
                "drift LOF peaks at 1x to 3x before Isolation Forest overtakes it while the per-row "
                "drift detector stays at 0.00 throughout.</p>",
            ),
            foot_src("verification/evidence/severity.csv / paper/figures/severity_curves.pdf"),
        ]
    ),
    tone="bone",
    role="severity",
    family="multiples",
    dominant="three severity line panels",
    density="medium",
    colour="prussian vs vermilion curves",
    notes=(
        "Emphasize explicitly that the detector ranking changes with injection severity. Any "
        "benchmark evaluated at one fixed anomaly amplitude risks mistaking a threshold crossing "
        "for a permanent algorithmic advantage."
    ),
)

# Slide 13: External Validity on 42 Real UCI & 86 Mixed-Schema Tables
inj_rows = [
    ["Great Expectations", "1.00", "0.00", "0.23", "0.00", "0.00", "0.42"],
    ["Dedup rule", "0.00", "1.00", "0.00", "0.00", "0.00", "0.00"],
    ["IQR", "0.19", "0.21", "1.00", "0.39", "0.64", "0.93"],
    ["Isolation Forest", "0.11", "0.13", "0.61", "0.37", "0.45", "0.59"],
    ["ECOD / COPOD", "0.10", "0.14", "0.44", "0.25", "0.36", "0.44"],
    ["Autoencoder / DIF", "0.11", "0.12", "0.78", "0.29", "0.37", "0.77"],
    ["LUNAR", "0.38", "0.25", "0.98", "0.63", "0.78", "0.90"],
]
slide(
    "Real-table transfer",
    "".join(
        [
            hdr(
                "Part 2 / RQ2 real-table transfer",
                "Structural rules transfer to 42 real tables; multivariate gaps narrow",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            D(
                64,
                148,
                748,
                None,
                "sheet",
                tbl(
                    ["Detector", "Miss.", "Dup.", "Univ.", "Multiv.", "Drift", "Inv."],
                    inj_rows,
                    best={(0, 1), (1, 2), (2, 3), (6, 4), (6, 5), (2, 6)},
                    text_cols=(0,),
                    compact=0,
                ),
            ),
            flow(
                840,
                148,
                376,
                [
                    "<div class='block'><h3>What holds and what shrinks</h3>"
                    "<ul>"
                    "<li>Mean matrix rank correlation across 42 UCI tables is 0.80 (0.93 across 3 synthetic schemas).</li>"
                    "<li>Great Expectations (1.00 missing) and Dedup (1.00 duplicates) hold everywhere.</li>"
                    "<li>IF multivariate recall drops from 0.89 (synthetic) to 0.37 (real tables).</li>"
                    "</ul></div>",
                    "<div class='callout accent'><h3>False-alarm warning</h3>"
                    "<p>Only IQR (22% median clean rows, up to 99%) and LUNAR (24% median, up to 97%) "
                    "flag over a fifth of clean rows on real tables.</p></div>",
                ],
                maxh=490,
                gap=16,
            ),
            foot_src("paper/figures/typed_pooled.pdf / paper/main.tex Section IV-F & Table XVIII"),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table",
    dominant="42-table median recall table",
    density="high",
    colour="prussian column leaders + vermilion FPR note",
    notes=(
        "Present the external-validity check on 42 real UCI tables and 86 mixed-schema tables: "
        "declarative rules and deduplication transfer identically, whereas multivariate gains "
        "shrink and wide tables inflate IQR and LUNAR false-alarm rates."
    ),
)

# Slide 14: RQ3 Operating Point & Temporal Prevalence Shift (compare pair)
sweep_rows = [
    ["0.001 (tight)", "0.37", "0.23", "0.10%"],
    ["0.002 (prev.)", "0.28", "0.32", "0.20%"],
    ["0.100 (wide)", "0.01", "0.90", "10.2%"],
]
shift_rows = [
    ["Bank Marketing", "5.8% -> 39.3%", "P0 flags 41% / P2 F1 drops to 0.02"],
    ["Credit Card", "0.18% -> 0.12%", "P0 catches 0/52 frauds (F1 = 0.00)"],
    ["Label-free 1-2%", "0.5% to 20% shift", "Alert volume moves 0.83x to 2.73x"],
]
slide(
    "Operating point & shift",
    "".join(
        [
            hdr(
                "Part 2 / RQ3 calibration & time",
                "Operating points move precision 10x and break under prevalence shift",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            flow(
                64,
                148,
                548,
                [
                    "<div class='block'><h3>1. Fixed scores, moving threshold (Credit Card IF)</h3>"
                    "<p>Without changing the estimator or ranking, changing contamination moves fraud "
                    "precision from <b>0.37</b> to <b>0.008</b> across 0.001 to 0.20 (Table V).</p></div>",
                    "<div class='sheet' style='position:static'>"
                    + tbl(
                        ["Contam.", "Prec.", "Rec.", "Flag %"],
                        sweep_rows,
                        best={(0, 1), (1, 2)},
                        anom={(2, 1)},
                        text_cols=(0,),
                        compact=0,
                    )
                    + "</div>",
                    "<div class='callout'><h3>Label-free alert-budget inflation</h3>"
                    "<p>At fixed 2% thresholds, shifting scores by 1 SD inflates alert volume by "
                    "<b>+4.1x</b>; a 0.5 SD feature drift inflates alerts by <b>+20.9x</b>.</p></div>",
                ],
                maxh=496,
                gap=16,
            ),
            D(640, 148, 1, 480, "vr"),
            flow(
                668,
                148,
                548,
                [
                    "<div class='block'><h3>2. Chronological split vs. prevalence shift</h3>"
                    "<p>Matching the stratified control to test prevalence removes most of the apparent "
                    "AP gap on Bank Marketing (median gap 0.26 drops to 0.06).</p></div>",
                    "<div class='sheet' style='position:static'>"
                    + tbl(
                        ["Dataset / study", "Prevalence move", "Threshold outcome"],
                        shift_rows,
                        anom={(0, 2), (1, 2)},
                        text_cols=(0, 1, 2),
                        compact=1,
                    )
                    + "</div>",
                    "<div class='callout accent'><h3>Operational rule</h3>"
                    "<p>Never freeze an unsupervised threshold trained on past batches. Monitor "
                    "realized alert rate and estimate prevalence drift directly.</p></div>",
                ],
                maxh=496,
                gap=16,
            ),
            foot_src("paper/main.tex Section IV-G, IV-I & Table V / Backup Slide 30"),
        ]
    ),
    tone="bone",
    role="evidence",
    family="compare",
    dominant="threshold sweep vs prevalence shift pair",
    density="high",
    colour="prussian threshold vs vermilion shift failure",
    notes=(
        "Highlight why threshold governance matters as much as algorithm choice: on the exact "
        "same Isolation Forest scores, contamination shifts precision by more than an order of "
        "magnitude, and under chronological prevalence shifts fixed thresholds fail in both directions."
    ),
)

# Slide 15: RQ4 Computational Cost Frontier (1k to 300k rows)
cost_bars = [
    ("Z-score / IQR (300k)", 0.2, "#0f766e", "s (rules)"),
    ("ECOD / HBOS (300k)", 1.9, "#1b4d7e", "s (col-wise)"),
    ("Isolation Forest (300k)", 8.4, "#1d4ed8", "s (trees)"),
    ("Autoencoder (300k)", 44.0, "#475569", "s (MLP)"),
    ("LOF (300k)", 133.0, "#64748b", "s (neighbors)"),
    ("VAE / Deep SVDD (300k)", 240.0, "#c2410c", "s (minutes)"),
    ("DIF / AE1SVM / LUNAR", 300.0, "#9a3412", "s (>cap)"),
]
slide(
    "Cost frontier",
    "".join(
        [
            hdr(
                "Part 2 / RQ4 computational cost",
                "Rules finish in milliseconds while neural detectors hit the 300 s cap",
                "EMPIRICAL BENCHMARK",
                title_size=36,
            ),
            hbar_svg(64, 152, 744, 446, cost_bars, 420.0, label_w=244),
            flow(
                832,
                152,
                384,
                [
                    "<div class='block'><h3>Isolated process measurements</h3>"
                    "<p>Synthetic Gaussian matrices from 1,000 to 300,000 rows (8 features), one fresh "
                    "process per measurement with a 300 s wall-time cap so native PyTorch memory is "
                    "isolated cleanly.</p></div>",
                    "<div class='callout'><h3>Full-pipeline ETL share (152 tables)</h3>"
                    "<p>For rules, CSV/Parquet write time dominates the pipeline. For Isolation Forest "
                    "above 50,000 rows, detection itself takes <b>62%</b> of end-to-end wall time.</p></div>",
                    "<div class='callout accent'><h3>Scaling caveat</h3>"
                    "<p>LOF and OCSVM were omitted from the 284k fraud run as expected costly; timings "
                    "are single-host and never claimed as a hardware-independent ranking.</p></div>",
                ],
                maxh=488,
                gap=16,
            ),
            foot_src(
                "paper/figures/quality_cost.pdf / verification/cost_study.md / paper Section IV-J"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="bar",
    dominant="300k-row runtime bar chart",
    density="medium",
    colour="teal rules -> prussian classical -> vermilion cap",
    notes=(
        "Walk down the 300k-row cost profile: rules run in fractions of a second, column-wise "
        "classical models and Isolation Forest run in seconds, LOF finishes in 133 seconds, and "
        "DIF, AE1SVM, and LUNAR exceed the 300-second budget."
    ),
)

# Slide 16: Act Opener - Dataset Utilization v2 (dark 3 of 5)
slide(
    "Part 3: Corpus utilization",
    "".join(
        [
            D(64, 118, 96, 3, "rule"),
            D(64, 144, 820, None, "k", "Part 3 / Resolving scientific dataset utilization"),
            D(860, 144, 356, None, "scope", "ENGINEERING READINESS (FROZEN)"),
            flow(
                64,
                182,
                1140,
                [
                    "<h1 style='font-size:58px;line-height:1.04;color:#fbfbf9'>From 47 flat tables to <span class='ember'>235 technically executable</span> multi-modal groups</h1>",
                    "<p class='lede' style='color:#cbd5e1;max-width:960px'>All 235 acquired provenance groups across flat tabular, time-series, sequence, relational, and nested modalities now have registry-driven dry runs, protocol-native engines, and a disjoint five-cohort plan, while respecting the active scientific freeze.</p>",
                    "<div style='display:flex;gap:48px;margin-top:16px;border-top:1px solid #ffffff28;padding-top:18px'>"
                    f"<div class='stat sm' style='position:static'><span class='num steel'>{RD['participations_dry_run_passed']}/{RD['participations_dry_run_total']}</span><span class='lab'>read-only dry runs passing</span></div>"
                    f"<div class='stat sm' style='position:static'><span class='num teal'>{RD['relational_views_verified']}/37</span><span class='lab'>relational FK views verified</span></div>"
                    f"<div class='stat sm' style='position:static'><span class='num ember'>{RD['groups_executable']} / {RD['groups_executed']}</span><span class='lab'>batch-approved vs. executed</span></div>"
                    "</div>",
                ],
                maxh=460,
                gap=16,
            ),
            foot_src(
                "research/unit_dry_run.py / research/protocol_engine.py / research/corpus_utilization.py"
            ),
        ]
    ),
    tone="dark",
    role="transition",
    family="typographic statement",
    dominant="corpus utilization headline + 3 metrics",
    density="low",
    colour="obsidian + prussian + teal + vermilion",
    notes=(
        "Transition to the dataset utilization breakthrough: previously only 47 groups were "
        "recorded as executable on temporal_batch. We resolved 10 of 11 structural dry-run "
        "blockers and verified all 37 relational views so 235 of 235 provenance groups are "
        "technically executable across P-TAB through P-NEST, while keeping scientific execution at zero."
    ),
)

# Slide 17: 12-State Readiness Ledger & Protocol Execution Engine
rd_bars = [
    ("Acquired groups", RD["groups_acquired"], "#334155", ""),
    ("Structurally compatible", RD["groups_structurally_compatible"], "#1b4d7e", ""),
    (
        "Dry-run & runner ready",
        RD["groups_technically_executable"],
        "#1d4ed8",
        f"({RD['participations_dry_run_passed']}/{RD['participations_dry_run_total']})",
    ),
    ("Outcome-exposed clusters", RD["clusters_outcome_exposed"], "#c2410c", ""),
    ("Batch-approved (temporal)", RD["groups_executable"], "#0f766e", ""),
    ("Scientifically executed", RD["groups_executed"], "#94a3b8", "(frozen)"),
]
slide(
    "12-state readiness",
    "".join(
        [
            hdr(
                "Part 3 / Dataset Registry v2 utilization",
                "Twelve-state readiness separates engineering execution from scientific freeze",
                "ENGINEERING READINESS",
                title_size=35,
            ),
            hbar_svg(64, 150, 690, 444, rd_bars, 275, label_w=244),
            flow(
                784,
                148,
                432,
                [
                    "<div class='block'><h3>Protocol-native engine (protocol_engine.py)</h3>"
                    "<ul>"
                    "<li>Preserves data semantics across <b>P-TAB</b>, <b>P-TS</b>, <b>P-SEQ</b>, <b>P-REL</b>, and <b>P-NEST</b> without flattening schemas.</li>"
                    "<li><b>37/37 relational views</b> verified via additive wave-1 FK supplement (zero digest edits).</li>"
                    "<li><b>RelationalFeaturizer</b> quarantines <code>reference_present</code> outside ML features.</li>"
                    "<li><b>Fail-closed freeze gate:</b> <code>check_unit_authorization()</code> refuses real views.</li>"
                    "</ul></div>",
                    "<div class='callout accent'><h3>Single remaining structural gap</h3>"
                    "<p>Only 1 of 246 participations fails dry run (<code>openalex</code> C6/P-NEST "
                    "<code>no_table</code> under frozen manifest); <code>openalex</code> passes C5/P-REL.</p></div>",
                ],
                maxh=496,
                gap=16,
            ),
            foot_src(
                "verification/corpus_technical_audit.md / research/utilization_ledger.py / paper Fig. 4"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="bar",
    dominant="readiness separation chart + engine contract",
    density="high",
    colour="prussian ready vs vermilion exposed vs teal approved",
    notes=(
        "Walk down the bars: 235 groups acquired, 235 structurally compatible, and 235 now "
        "dry-run and runner ready (245 of 246 participations). In contrast, scientific approval "
        "sits at 47 groups on temporal_batch and scientific execution remains at 0 until the freeze lifts."
    ),
)

# Slide 18: Five-Cohort Allocation & Coupled Pilot Capacity (Options A/B/C)
cohort_rows = [
    ["Unit pilot candidate (Option A)", "24", "24", "5", "Unexposed balanced panel (6 per tier)"],
    [
        "Strict confirmatory holdout",
        "95",
        "96",
        "28",
        "Zero prior outcome exposure; meets unit floor",
    ],
    ["Technical plumbing calibration", "5", "5", "1", "Unexposed smoke & runtime calibration only"],
    [
        "Below-floor descriptive / sens.",
        "50",
        "53",
        "6",
        "Retained for descriptive sensitivity analysis",
    ],
    [
        "Outcome-exposed exploratory",
        "57",
        "57",
        "7",
        "Isolated from confirmatory holdout by default",
    ],
]
opt_rows = [
    [
        "Option A (Rec.)",
        "24",
        "Exclude all 57 exposed",
        "95",
        "k = 1 (need 84)",
        "PASS (11 margin)",
    ],
    ["Option B", "16", "Exclude all 57 exposed", "103", "k = 1 (need 102)", "PASS (1 margin)"],
    ["Option C", "24", "Stratify 52 prior-study", "119", "k = 3 (need 111)", "PASS w/ sensitivity"],
]
slide(
    "Cohort allocation & capacity",
    "".join(
        [
            hdr(
                "Part 3 / Statistical cohort allocation",
                "Disjoint five-cohort plan reconciles exposure hygiene with pilot power",
                "STATISTICAL DESIGN (FROZEN)",
                title_size=35,
            ),
            D(
                64,
                142,
                1152,
                None,
                "sheet",
                tbl(
                    [
                        "Prospective cohort (231 clusters / 235 groups)",
                        "Clusters",
                        "Groups",
                        "Batch",
                        "Governance role",
                    ],
                    cohort_rows,
                    best={(0, 1), (1, 1)},
                    anom={(4, 1)},
                    text_cols=(0, 4),
                    compact=1,
                ),
            ),
            D(
                64,
                384,
                1152,
                None,
                "sheet",
                tbl(
                    [
                        "Coupled decision bundle (DE=1.3)",
                        "Pilot",
                        "Exposure rule",
                        "Holdout",
                        "Primary contrast",
                        "Feasibility",
                    ],
                    opt_rows,
                    best={(0, 5), (2, 5)},
                    anom={(1, 5)},
                    text_cols=(0, 2, 4, 5),
                    compact=1,
                ),
            ),
            D(
                64,
                568,
                1152,
                None,
                "callout accent",
                "<p><b>Zero approvals signed:</b> effect size &Delta; = 0.05, power 0.80, &sigma; = 0.10, "
                "DE = 1.3. Owner decisions D-01 through D-17 (#154) and independent statistical review (#153) remain open.</p>",
            ),
            foot_src(
                "verification/corpus_technical_audit.json / docs/roadmap/OWNER_DECISIONS.md / reviewer_package_153.md"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table",
    dominant="five-cohort table + coupled capacity options",
    density="high",
    colour="prussian feasible vs vermilion exposed",
    notes=(
        "Show how the 231 linked clusters partition cleanly without double counting: 24 pilot, "
        "95 strict unexposed holdout, 5 technical calibration, 50 below-floor sensitivity, and "
        "57 outcome-exposed exploratory clusters. Option A gives an 11-cluster margin for k=1 at DE=1.3."
    ),
)

# Slide 19: Detector Applicability Matrix (85/88 technical vs 0/88 approved)
app_rows = [
    [
        "P-TAB (Row tabular)",
        "17 / 17",
        "17",
        "0",
        "Full registry via TypedTabFeaturizer + constraints",
    ],
    [
        "P-TS (Time window)",
        "17 / 17",
        "17",
        "0",
        "Windowed summary features + chronological splits",
    ],
    ["P-SEQ (Event sequence)", "17 / 17", "17", "0", "Session/order-preserving sequence features"],
    [
        "P-REL (Relational FK)",
        "17 / 17",
        "17",
        "0",
        "RelationalFeaturizer (reference_present quarantined)",
    ],
    [
        "P-NEST (Nested JSON/XML)",
        "17 / 20",
        "17",
        "0",
        "3 structural cells marked N/A; path extraction ready",
    ],
]
slide(
    "Detector applicability",
    "".join(
        [
            hdr(
                "Part 3 / Detector-protocol contract matrix",
                "85 of 88 detector-unit cells have technical contracts; 0 of 88 approved",
                "ENGINEERING READINESS",
                title_size=35,
            ),
            D(
                64,
                148,
                776,
                None,
                "sheet",
                tbl(
                    ["Protocol unit", "Tech. cells", "Ready", "Approved", "Implemented pathway"],
                    app_rows,
                    best={(0, 1), (1, 1), (2, 1), (3, 1)},
                    anom={(0, 3), (1, 3), (2, 3), (3, 3), (4, 3)},
                    text_cols=(0, 4),
                    compact=0,
                ),
            ),
            flow(
                868,
                148,
                348,
                [
                    f"<div class='block'><div class='stat sm' style='position:static'><span class='num ok'>{RD['detector_cells_technical']} / {RD['detector_cells_total']}</span><span class='lab'>cells with implemented technical contract (3 structural N/A)</span></div></div>",
                    f"<div class='callout accent'><div class='stat sm' style='position:static'><span class='num ember'>{RD['detector_cells_approved']} / {RD['detector_cells_total']}</span><span class='lab'>cells scientifically approved (freeze active)</span></div></div>",
                    "<div class='callout'><p>Synthetic end-to-end execution passes across all five "
                    "protocols with deterministic seeds and leakage-guarded featurizers.</p></div>",
                ],
                maxh=490,
                gap=18,
            ),
            foot_src(
                "verification/detector_applicability.md / research/protocol_engine.py / #140 #153 #154 OPEN"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="compare",
    dominant="85/88 technical vs 0/88 approved matrix",
    density="medium",
    colour="prussian technical vs vermilion approval gate",
    notes=(
        "Reinforce the distinction between software readiness and scientific authorization: 85 of "
        "88 detector-unit cells have verified technical contracts across P-TAB through P-NEST "
        "(with 3 genuine structural N/As), yet 0 of 88 are scientifically approved before review."
    ),
)

# Slide 20: Act Opener - Industrial Platform & Live Observability (dark 4 of 5)
slide(
    "Part 4: Industrial platform",
    "".join(
        [
            D(64, 138, 96, 3, "rule"),
            D(64, 166, 860, None, "k", "Part 4 / Plane B real-service data & observability stack"),
            D(860, 166, 356, None, "scope", "LIVE SYNTHETIC E2E"),
            flow(
                64,
                206,
                1080,
                [
                    "<h1 style='font-size:66px;line-height:1.03;color:#fbfbf9'>From offline scripts to a <span class='ember'>live observable ETL platform</span></h1>",
                    "<p class='lede' style='color:#cbd5e1;max-width:920px'>Containerized DuckDB, PySpark, dbt, PostgreSQL, Great Expectations, Airflow, MLflow, and OpenTelemetry + Grafana LGTM verified live across 11 end-to-end checks on synthetic fixtures only.</p>",
                    "<div style='display:flex;gap:48px;margin-top:20px;border-top:1px solid #ffffff28;padding-top:20px'>"
                    f"<div class='stat sm' style='position:static'><span class='num teal'>{OBS['e2e_steps_verified']}/{OBS['e2e_steps_verified']}</span><span class='lab'>live Docker E2E steps passed</span></div>"
                    f"<div class='stat sm' style='position:static'><span class='num steel'>{OBS['duckdb_100k_s']:.3f} s</span><span class='lab'>DuckDB 100k-row mart</span></div>"
                    f"<div class='stat sm' style='position:static'><span class='num ember'>+{OBS['telemetry_overhead_1k_pct']:.2f}%</span><span class='lab'>OTel overhead at 1k rows</span></div>"
                    "</div>",
                ],
                maxh=420,
                gap=18,
            ),
            foot_src(
                "platform/docker-compose.yml / platform/e2e_check.py / docs/roadmap/OBSERVABILITY_E2E.md"
            ),
        ]
    ),
    tone="dark",
    role="transition",
    family="typographic statement",
    dominant="platform act opener + 3 metrics",
    density="low",
    colour="obsidian + teal + prussian",
    notes=(
        "Move to Plane B, the physically isolated industrial platform. Every engine and "
        "observability service shown in the next slides ran live in Docker Compose against "
        "synthetic streams only, leaving both scientific fingerprints untouched."
    ),
)

# Slide 21: Plane B Medallion ELT, Quality Contracts & MLOps Stack
stack_rows = [
    [
        "ELT Compute",
        "DuckDB + Arrow/Parquet & PySpark",
        f"DuckDB {OBS['duckdb_100k_s']:.3f} s vs. Spark {OBS['spark_100k_s']:.3f} s (100k rows; 8.7x speedup)",
    ],
    [
        "Modeling & Warehouse",
        "dbt Core + PostgreSQL",
        "Bronze/silver/gold medallion DAG, schema tests, primary/FK integrity",
    ],
    [
        "Data Quality",
        "Great Expectations + 6 DQ gauges",
        "Row count, null rate, duplicate rate, schema drift, freshness lag, shift",
    ],
    [
        "Orchestration",
        "Apache Airflow (compose profile)",
        "Scheduled DAG runs, transient retries, permanent failure drills",
    ],
    [
        "MLOps Lineage",
        "MLflow tracking server",
        "Links run_id, DAG run, OpenTelemetry trace_id, and artifact SHA-256",
    ],
]
slide(
    "Platform stack",
    "".join(
        [
            hdr(
                "Part 4 / Plane B data engineering",
                "Containerized medallion ETL, declarative quality, and MLOps lineage",
                "LIVE SYNTHETIC E2E",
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
                        "Layer",
                        "Real containerized service",
                        "Verified synthetic benchmark & contract",
                    ],
                    stack_rows,
                    best={(0, 2)},
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
            ),
            D(
                64,
                488,
                556,
                None,
                "callout verified",
                f"<div class='stat sm' style='position:static'><span class='num teal'>{OBS['duckdb_100k_s']:.3f} s vs. {OBS['spark_100k_s']:.3f} s</span><span class='lab'>100k-row synthetic mart wall time (cross-engine output equivalence verified)</span></div>",
            ),
            D(
                660,
                488,
                556,
                None,
                "callout",
                "<h3>Modular Docker Compose profiles</h3>"
                "<p>Separate storage, orchestration, MLOps, and observability profiles allow reproducible "
                "local verification and clean teardown without touching Plane A files.</p>",
            ),
            foot_src(
                "platform/docker-compose.yml / docs/portfolio/CASE_STUDY.md / ADR-0002 to ADR-0008"
            ),
        ]
    ),
    tone="bone",
    role="context",
    family="table",
    dominant="five-layer platform table + benchmark",
    density="medium",
    colour="prussian + teal verification",
    notes=(
        "Summarize the five Plane B data-engineering layers. Cross-engine output equivalence is "
        "verified between DuckDB and PySpark, with DuckDB running 8.7x faster on a single node "
        "at 100k rows (0.569 s vs. 4.974 s)."
    ),
)

# Slide 22: Live 11-Step OpenTelemetry E2E Verification
e2e_rows = [
    ["1 to 3", "Stack health, nominal run & Grafana dashboards", "PASS / 3 dashboards provisioned"],
    [
        "4 to 5",
        "Injected failure & Alertmanager webhook",
        f"PASS / {OBS['alerts_received']} live alert{'s' if OBS['alerts_received'] != 1 else ''} received",
    ],
    [
        "6 to 7",
        "Positive schema drift & stale freshness gauges",
        "PASS / drift 0.0 -> 1.0; age 91.5M s",
    ],
    [
        "8 to 9",
        "Synthetic P-TAB drill & non-synthetic refusal",
        "PASS / 80 units, 3 faults, 4 Tempo spans",
    ],
    [
        "10 to 11",
        "Alloy outage recovery & live Chromium captures",
        "PASS / 3 spans resumed + 3 PNGs",
    ],
]
otel_svg = svg(
    862,
    148,
    354,
    470,
    "".join(
        [
            "<rect x='0' y='0' width='354' height='66' fill='#f3f2ee' stroke='#11131522'/>",
            txt(16, 26, "ETL / Detector Runner", 16, "#111315", "start", 700),
            txt(16, 48, "structlog + OTel SDK (redacted)", 14, "#475569"),
            "<line x1='177' y1='66' x2='177' y2='96' stroke='#0f766e' stroke-width='2'/>",
            "<rect x='0' y='96' width='354' height='66' fill='#f0fdfa' stroke='#0f766e'/>",
            txt(16, 122, "Grafana Alloy Collector", 16, "#0f766e", "start", 700),
            txt(16, 144, "OTLP gRPC/HTTP + recovery tested", 14, "#115e59"),
            "<line x1='177' y1='162' x2='177' y2='192' stroke='#0f766e' stroke-width='2'/>",
            "<rect x='0' y='192' width='354' height='84' fill='#f3f2ee' stroke='#11131522'/>",
            txt(16, 218, "LGTM Telemetry Backends", 16, "#111315", "start", 700),
            txt(16, 242, "Prometheus (metrics) / Loki (logs)", 14, "#475569"),
            txt(16, 264, "Tempo (traces) correlated by trace_id", 14, "#475569"),
            "<line x1='177' y1='276' x2='177' y2='306' stroke='#1b4d7e' stroke-width='2'/>",
            "<rect x='0' y='306' width='354' height='136' fill='#eff6ff' stroke='#1b4d7e'/>",
            txt(16, 334, "Grafana 13.3.2 & Alertmanager", 16, "#1b4d7e", "start", 700),
            txt(
                16,
                360,
                f"Overhead: +{OBS['telemetry_overhead_1k_pct']:.2f}% at 1k rows",
                14,
                "#1e3a8a",
            ),
            txt(16, 384, "11 operational runbooks linked", 14, "#1e3a8a"),
            txt(16, 408, "Zero benchmark datasets touched", 14, "#1e3a8a"),
        ]
    ),
    "OpenTelemetry to Grafana Alloy to LGTM signal flow",
)
slide(
    "Observability E2E",
    "".join(
        [
            hdr(
                "Part 4 / Live observability verification",
                f"All {OBS['e2e_steps_verified']} containerized OpenTelemetry E2E checks pass including outage recovery",
                "LIVE SYNTHETIC E2E",
                title_size=34,
            ),
            D(
                64,
                148,
                770,
                None,
                "sheet",
                tbl(
                    ["Steps", "Live verification scenario", "Observed outcome"],
                    e2e_rows,
                    best={(0, 2), (1, 2), (2, 2), (3, 2), (4, 2)},
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
            ),
            D(
                64,
                512,
                770,
                None,
                "callout verified",
                "<p><b>Guardrail proof (Step 9):</b> passing any non-synthetic origin to "
                "<code>unit_runner</code> fails closed immediately, proving runtime isolation from acquired data.</p>",
            ),
            otel_svg,
            foot_src(
                "platform/e2e_check.py / docs/thesis-remediation/evidence/observability-e2e-2026-11-29/e2e_report.json"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="flow diagram",
    dominant="11-step E2E table + OTel pipeline diagram",
    density="high",
    colour="teal verified + prussian pipeline",
    notes=(
        "Walk through the 11 live E2E steps executed against real containers: nominal runs, "
        "injected failure with live Alertmanager webhooks, positive schema drift and freshness "
        "gauges, synthetic P-TAB detector drill with non-synthetic origin refusal, and Alloy "
        "collector outage recovery."
    ),
)

# Slide 23: Genuine Live Grafana 13.3.2 Dashboards (single cohesive high-impact visual slide)
slide(
    "Live Grafana renders",
    "".join(
        [
            hdr(
                "Part 4 / Genuine live dashboard captures",
                "Grafana 13.3.2 renders live reliability, alerting, and data-drift panels",
                "LIVE SYNTHETIC E2E",
                title_size=35,
            ),
            D(
                64,
                142,
                692,
                432,
                "shot-frame",
                "<img src='assets/grafana_pipeline_overview.png' alt='Live Grafana Pipeline Overview dashboard'/>",
            ),
            D(
                776,
                142,
                440,
                210,
                "shot-frame",
                "<img src='assets/grafana_pipeline_reliability_alerting.png' alt='Live Grafana Pipeline Reliability and Alerting dashboard'/>",
            ),
            D(
                776,
                364,
                440,
                210,
                "shot-frame",
                "<img src='assets/grafana_data_observability.png' alt='Live Grafana Data Observability dashboard'/>",
            ),
            D(
                64,
                588,
                692,
                None,
                "note",
                "<b>Left:</b> Pipeline Overview captured live in headless Chromium (1440x900) from real Prometheus scrapes.",
            ),
            D(
                776,
                588,
                440,
                None,
                "note",
                "<b>Right:</b> Reliability Alerting (top) and Data Observability showing live schema drift 1.0 and stale age (bottom).",
            ),
            foot_src(
                "docs/thesis-remediation/evidence/observability-e2e-2026-11-29/screenshots/ (genuine renders, zero mockups)"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="image-led",
    dominant="three genuine live Grafana 13.3.2 captures",
    density="low",
    image="three live Grafana PNGs",
    colour="genuine telemetry renders",
    notes=(
        "Show all three genuine headless-Chromium captures taken directly from the running "
        "Grafana 13.3.2 container during e2e_check.py: Pipeline Overview on the left, Reliability "
        "and Alerting top right, and Data Observability bottom right displaying non-zero schema "
        "drift and freshness lag."
    ),
)
