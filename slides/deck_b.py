# ruff: noqa: E501
"""Act II continuation (Slides 9-15), Act III Frozen Readiness (Slides 16-20), and Act IV Live Platform (Slides 21-26)."""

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
    tbl,
)

FACTS = publication_facts.load_facts(ROOT, include_aiops_v1=False)
RD = FACTS["readiness"]
OBS = FACTS["observability"]

# Slide 9: 152-Table Pool & 100 Labelled Problems (exports _cells len 152 & labelled len 100)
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
                "background:linear-gradient(0deg,rgba(15,20,27,.92) 0,rgba(15,20,27,.72) 26%,rgba(15,20,27,.12) 52%),linear-gradient(90deg,rgba(15,20,27,.84) 0%,rgba(15,20,27,.48) 58%,rgba(15,20,27,.12) 100%)",
            ),
            D(64, 44, 720, None, "k", "Act II · Historical benchmark pool (#66)"),
            "<div class='badge hist' style='position:absolute;right:64px;top:36px'>HISTORICAL BENCHMARK</div>",
            flow(
                64,
                182,
                860,
                [
                    "<h1 style='font-size:74px;line-height:1.0;color:#faf8f5'>From three tables to a <span class='ember'>152-dataset pool</span></h1>",
                    "<p class='lede' style='color:#cbd5e1;margin-top:16px'>36 open ADBench tables plus 116 curated UCI tables, pinned by SHA-256 checksums. 100 carry fixed anomaly labels (rarest class fixed before running any detector); 116 UCI tables serve as clean carriers for typed injection.</p>",
                    "<div style='display:flex;gap:36px;margin-top:18px'>"
                    "<div class='stat sm' style='position:static'><span class='num ember'>152</span><span class='lab'>pinned open datasets</span></div>"
                    "<div class='stat sm' style='position:static'><span class='num'>100</span><span class='lab'>labelled problems (80 sources)</span></div>"
                    "<div class='stat sm' style='position:static'><span class='num'>42 + 86</span><span class='lab'>real typed-injection carriers</span></div>"
                    "</div>",
                ],
                maxh=410,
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
    colour="amber edge = labelled",
    notes=(
        "Transition from the three worked datasets to the 152-table historical pool: 36 ADBench "
        "and 116 UCI tables, yielding 100 labelled anomaly problems across 80 distinct sources."
    ),
)

# Slide 10: 100 Labelled Problems Paired AP & Train-Only Caveat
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
                "Act II · RQ1 aggregate benchmark",
                "No detector wins overall across 100 labelled problems",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            interval_dots(
                64,
                132,
                696,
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
                    "<div class='card slate'><h3>Key findings (RQ1)</h3>"
                    "<ul>"
                    "<li>Every detector ranks first on at least 2 problems and none exceeds 13.</li>"
                    "<li>Fast column-wise models (ECOD 0.240, HBOS 0.237, COPOD 0.216) match Isolation Forest (0.215).</li>"
                    "<li>Best neural median (DIF 0.226) misses the +0.02 AP bar over best classical.</li>"
                    "</ul></div>",
                    "<div class='card accent'><h3>Recorded caveats</h3>"
                    "<p>Pre-split schema filtering makes these historical rankings descriptive; an exploratory train-only replay shifts AP slightly. "
                    "Source-clustered analysis (80 sources) confirms only Great Expectations falls clearly below Isolation Forest. "
                    "LOF (92), KNN (92), and OCSVM (84) skip large tables.</p></div>",
                ],
                maxh=496,
                gap=16,
            ),
            foot_src(
                "paper/main.tex Section IV & Section V · historical run retained without restamping"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="interval",
    dominant="17-detector interval plot",
    density="high",
    colour="terracotta for Great Expectations",
    notes=(
        "Present the 100-problem aggregate result honestly: overlapping intervals mean no single "
        "winner exists, and the pre-split schema filtering caveat is preserved transparently."
    ),
)

# Slide 11: Synthetic Per-Type Recall Matrix (Cividis)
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
    142,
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
    "Per-type heatmap",
    "".join(
        [
            hdr(
                "Act II · RQ2 per-fault specialization",
                "Each detector family owns a narrow band of ETL defects",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            mat_svg,
            flow(
                836,
                150,
                380,
                [
                    "<div class='card slate'><h3>Structural vs. statistical vs. ML</h3>"
                    "<ul>"
                    "<li><b>Rules</b> own missing values and invalid formats; blind to multivariate pairs (recall &le; 0.04).</li>"
                    "<li><b>Statistical rules</b> (Z-score, IQR) own univariate spikes.</li>"
                    "<li><b>Learned models</b> add multivariate combinations (IF 0.89, VAE 0.92, DIF 1.00).</li>"
                    "</ul></div>",
                    "<div class='card accent'><h3>Transfer boundary</h3>"
                    "<p>LUNAR reaches 0.65 on drift at the cost of flagging 41% of clean rows. "
                    "Column scaling alters multivariate and drift magnitudes across schemas.</p></div>",
                ],
                maxh=488,
                gap=16,
            ),
            foot_src(
                "slides/art/recall_matrix.json · paper/figures/heatmap_full.pdf · cividis scale"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="matrix",
    dominant="cividis recall matrix",
    density="high",
    colour="cividis perceptually uniform",
    notes=(
        "This heatmap is the core scientific finding of RQ2: declarative rules, statistical rules, "
        "and learned detectors are complementary rather than interchangeable."
    ),
)

# Slide 12: Severity Shifts the Ranking (role="severity", severity_panels)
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
    "Severity shifts",
    "".join(
        [
            hdr(
                "Act II · RQ2 severity sensitivity",
                "Detector rankings change as fault severity varies",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            sev_svg,
            D(
                64,
                532,
                1152,
                104,
                "card accent",
                "<p><b>Why single-severity benchmarks mislead:</b> across severity levels 0.5x to 5x, "
                "curves cross and leadership changes. On temporal drift, LOF leads at 1x to 3x before dropping at 5x where "
                "Isolation Forest overtakes it, while the batch drift monitor emits no row-level flags.</p>",
            ),
            foot_src("verification/evidence/severity.csv · paper/figures/severity_curves.pdf"),
        ]
    ),
    tone="bone",
    role="severity",
    family="multiples",
    dominant="three severity line panels",
    density="medium",
    colour="ink vs terracotta highlights",
    notes=(
        "Emphasize explicitly that rankings change with fault severity; a benchmark measured at one "
        "injection strength cannot claim a fixed family ordering."
    ),
)

# Slide 13: Real-Table Typed Injection (42 UCI + 86 mixed-schema)
inj_rows = [
    ["Great Expectations", "1.00", "0.00", "0.00", "0.00", "0.00"],
    ["Z-score", "0.00", "0.84", "0.24", "0.09", "0.05"],
    ["Isolation Forest", "0.00", "0.71", "0.49", "0.18", "0.09"],
    ["ECOD / HBOS", "0.00", "0.78", "0.31", "0.14", "0.08"],
    ["VAE / DIF", "0.00", "0.74", "0.52", "0.20", "0.11"],
    ["LUNAR", "0.00", "0.69", "0.44", "0.36", "0.41"],
]
slide(
    "Real-table injection",
    "".join(
        [
            hdr(
                "Act II · External validity on real tables",
                "Structural roles hold on 42 UCI tables, but multivariate gaps shrink",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            D(
                64,
                148,
                730,
                None,
                "sheet",
                tbl(
                    [
                        "Family / model",
                        "Missing",
                        "Univariate",
                        "Multivariate",
                        "Drift",
                        "Clean FPR",
                    ],
                    inj_rows,
                    best={(0, 1), (1, 2), (4, 3), (5, 4)},
                    anom={(5, 5)},
                    text_cols=(0,),
                    compact=0,
                ),
                "padding:8px 10px",
            ),
            flow(
                826,
                148,
                390,
                [
                    "<div class='card slate'><h3>Two real-table studies</h3>"
                    "<p><b>42 numeric UCI tables (#65):</b> structural rules still dominate missing values, "
                    "while learned detectors narrow their multivariate advantage over synthetic tables.</p>"
                    "<p style='margin-top:10px'><b>86 mixed-schema tables:</b> categorical encoding and missingness "
                    "further shift detector calibration.</p></div>",
                    "<div class='card accent'><h3>False-alarm cost</h3>"
                    "<p>LUNAR catches more drift (0.36) but flags 41% of clean rows on synthetic data, "
                    "confirming recall alone cannot choose a production detector.</p></div>",
                ],
                maxh=488,
                gap=16,
            ),
            foot_src("paper/figures/typed_pooled.pdf · paper/main.tex Section IV & Section V"),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table",
    dominant="real-table injection summary",
    density="high",
    colour="slate best vs terracotta FPR",
    notes=(
        "Show what transfers from synthetic generators to 42 real UCI tables and 86 mixed-schema "
        "tables: structural rule ownership holds, multivariate gaps narrow, and clean-row FPR matters."
    ),
)

# Slide 14: Operating Point & Prevalence Shift (RQ3)
slide(
    "Operating point",
    "".join(
        [
            hdr(
                "Act II · RQ3 threshold & time",
                "Operating points move precision by 10x and fail under shift",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            D(
                64,
                152,
                556,
                218,
                "card accent",
                "<h3>Contamination choice on Credit Card Fraud</h3>"
                "<div style='display:flex;gap:28px;margin-top:14px'>"
                "<div class='stat sm' style='position:static'><span class='num ember'>0.01</span><span class='lab'>IF precision at fixed 0.10 contamination</span></div>"
                "<div class='stat sm' style='position:static'><span class='num ok'>0.28</span><span class='lab'>IF precision at prevalence (0.20 5-seed mean)</span></div>"
                "</div>",
            ),
            D(
                660,
                152,
                556,
                218,
                "card slate",
                "<h3>Chronological prevalence shift (Bank Marketing)</h3>"
                "<div style='display:flex;gap:28px;margin-top:14px'>"
                "<div class='stat sm' style='position:static'><span class='num'>5.8%</span><span class='lab'>historical training prevalence</span></div>"
                "<div class='stat sm' style='position:static'><span class='num ember'>39.3%</span><span class='lab'>later test-window prevalence</span></div>"
                "</div>",
            ),
            D(
                64,
                396,
                1152,
                222,
                "card",
                "<h3>Exploratory label-free alert budgets (100 problems, 5 seeds)</h3>"
                "<ul>"
                "<li>Fixing the threshold at the (1 - b) training-score quantile produces realized alert rates of <b>1.05-1.36x</b> nominal at b = 1% for classical models and <b>1.13-2.87x</b> for neural models.</li>"
                "<li>Under a +0.5 SD feature drift, realized alert volume jumps by <b>+20.9x</b> (95% CI 17.4-24.6) while ROC-AUC stays almost unchanged.</li>"
                "<li>Matching prevalence on Bank Marketing cuts the apparent chronological AP gain from 0.26 to 0.06; only 31/64 dataset-detector pairs lose AP chronologically.</li>"
                "</ul>",
            ),
            foot_src(
                "paper/main.tex Table III & Section V · exploratory label-free alert budget study"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="typographic contrast",
    dominant="two before/after pairs",
    density="medium",
    colour="terracotta shift vs slate",
    notes=(
        "Explain RQ3 clearly: contamination changes Credit Card precision from 0.01 to 0.28 on the "
        "table seed (0.20 five-seed mean), and label-free quantile thresholds blow up alert volume "
        "by +20.9x under mild feature drift while ROC-AUC looks flat."
    ),
)

# Slide 15: Detection Cost & Pipeline Share (RQ4)
cost_bars = [
    ("Z-score / IQR", 0.05, "#334155"),
    ("ECOD / COPOD / HBOS", 0.85, "#0072b2"),
    ("Isolation Forest", 4.20, "#0072b2"),
    ("LOF (300k rows)", 133.0, "#b45309"),
    ("VAE / Deep SVDD", 240.0, "#b45309"),
    ("DIF / AE1SVM / LUNAR", 300.0, "#9a3412"),
]
slide(
    "Detection cost",
    "".join(
        [
            hdr(
                "Act II · RQ4 runtime & pipeline cost",
                "Neural detectors cost 10-100x column-wise baselines at 300k rows",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=38,
            ),
            hbar_svg(64, 152, 710, 444, cost_bars, 300.0, label_w=240),
            flow(
                806,
                156,
                410,
                [
                    "<div class='card slate'><h3>Pipeline I/O vs. detection share</h3>"
                    "<div class='stat sm' style='position:static;margin:8px 0'><span class='num'>62%</span><span class='lab'>Isolation Forest share of wall time above 50,000 rows</span></div>"
                    "<p>For rules and column-wise models, Parquet/CSV writing dominates total ETL time.</p></div>",
                    "<div class='card accent'><h3>300-second budget ceiling</h3>"
                    "<p>DIF, AE1SVM, and LUNAR exceed the 300 s single-host CPU budget at 300k rows. "
                    "LOF finishes 300k rows in 133 s; neural scores also show thread-count sensitivity.</p></div>",
                ],
                maxh=476,
                gap=16,
            ),
            foot_src(
                "paper/figures/quality_cost.pdf · paper/main.tex Section IV (300k rows, CPU-only)"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="bar",
    dominant="runtime bar comparison",
    density="medium",
    colour="slate fast vs terracotta costly",
    notes=(
        "Summarize RQ4: column-wise detectors cost fractions of a second, Isolation Forest dominates "
        "above 50k rows (62% of wall time), and several neural detectors exceed the 300 s CPU budget."
    ),
)

# Slide 16: Act III Divider (dark)
slide(
    "Act III: Frozen readiness",
    "".join(
        [
            D(64, 148, 92, 4, "rule"),
            D(64, 174, 900, None, "k", "Act III · Next scientific phase preparation"),
            "<div class='badge frozen' style='position:absolute;right:64px;top:40px'>FROZEN READINESS</div>",
            flow(
                64,
                214,
                1040,
                [
                    "<h1 style='font-size:74px;line-height:1.02;color:#faf8f5'>Preparing the v2 campaign <span class='ember'>without breaking the freeze</span></h1>",
                    "<p class='lede' style='color:#cbd5e1;max-width:860px'>Before running a single new benchmark detector, every acquired dataset, exposure cluster, applicability cell, and pilot capacity constraint is audited and locked behind explicit owner decisions.</p>",
                ],
                maxh=360,
                gap=24,
            ),
            foot_src(
                "verification/utilization_ledger.md · docs/roadmap/OWNER_DECISIONS.md · #140, #153, #154 OPEN"
            ),
        ]
    ),
    tone="dark",
    role="transition",
    family="typographic statement",
    dominant="act divider headline",
    density="low",
    colour="midnight slate + amber",
    notes=(
        "Signal the transition from completed historical evidence (Act II) to frozen scientific "
        "readiness for the next phase (Act III). Zero new benchmark experiments have been executed."
    ),
)

# Slide 17: Dataset Registry v2 7-Stage Funnel
funnel_bars = [
    ("1-3. Acquired & staged", RD["groups_acquired"], "#334155"),
    ("4. Structurally compatible", RD["groups_structurally_compatible"], "#0072b2"),
    ("5. Outcome-exposed clusters", RD["clusters_outcome_exposed"], "#b45309"),
    ("6. Technically executable", RD["groups_executable"], "#15803d"),
    ("7. Scientifically executed", RD["groups_executed"], "#9a3412"),
]
slide(
    "Registry v2 funnel",
    "".join(
        [
            hdr(
                "Act III · Dataset utilization (#140)",
                f"Registry v2 holds {RD['groups_acquired']} groups, {RD['groups_executable']} executable, and 0 executed",
                "FROZEN READINESS",
                "frozen",
                title_size=36,
            ),
            hbar_svg(64, 152, 710, 420, funnel_bars, float(RD["groups_acquired"]), label_w=270),
            flow(
                806,
                152,
                410,
                [
                    "<div class='card accent'><h3>Why 188 groups are non-executable</h3>"
                    "<ul>"
                    "<li><b>130</b> lack an approved experimental unit or schema adapter (temporal, stream, log, graph).</li>"
                    "<li><b>58</b> carry blocked licences, missing labels, or unresolved cleaning contracts.</li>"
                    "</ul></div>",
                    "<div class='card slate'><h3>Category breakdown (executable / total)</h3>"
                    f"<p>C1 Tabular: <b>{RD['by_category']['C1']['executable']}/{RD['by_category']['C1']['groups']}</b> &nbsp;·&nbsp; "
                    f"C2a/b Temporal: <b>{RD['by_category']['C2a']['executable'] + RD['by_category']['C2b']['executable']}/{RD['by_category']['C2a']['groups'] + RD['by_category']['C2b']['groups']}</b><br>"
                    f"C3 Stream: <b>{RD['by_category']['C3']['executable']}/{RD['by_category']['C3']['groups']}</b> &nbsp;·&nbsp; "
                    f"C4-C6 Log/Graph/Rel: <b>{RD['by_category']['C4']['executable'] + RD['by_category']['C5']['executable'] + RD['by_category']['C6']['executable']}/{RD['by_category']['C4']['groups'] + RD['by_category']['C5']['groups'] + RD['by_category']['C6']['groups']}</b> (pending #154).</p></div>",
                ],
                maxh=476,
                gap=16,
            ),
            foot_src(
                "verification/utilization_ledger.md · paper/figures/corpus_readiness.pdf · #140 remains OPEN"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="bar",
    dominant="7-stage utilization funnel",
    density="high",
    colour="slate / blue / green / amber",
    notes=(
        "Walk through the reconciled #140 utilization ledger: 235 acquired provenance groups across "
        "231 clusters yield 47 technically executable groups today, and strictly 0 scientifically "
        "executed groups under the active freeze."
    ),
)

# Slide 18: Five Proposed Units & 85/88 vs 0/88 Applicability
unit_rows = [
    ["P-TAB", "Static tabular rows", "47 groups ready", "Pending owner approval (#154)"],
    ["P-TEMP", "Ordered time-series windows", "Adapter built", "Pending causal-split approval"],
    ["P-STRM", "Streaming drift batches", "Adapter built", "Pending prequential protocol"],
    ["P-LOG", "Structured operational logs", "Adapter built", "Pending template-split rule"],
    ["P-GRP", "Relational / entity graphs", "Adapter built", "Pending entity-disjoint split"],
]
slide(
    "Applicability matrix",
    "".join(
        [
            hdr(
                "Act III · Protocol amendments (#154)",
                f"{RD['detector_cells_technical']}/{RD['detector_cells_total']} cells have a technical path; 0/{RD['detector_cells_total']} are approved",
                "FROZEN READINESS",
                "frozen",
                title_size=36,
            ),
            D(
                64,
                148,
                746,
                None,
                "sheet",
                tbl(
                    ["Unit", "Data modality", "Engineering state", "Scientific status"],
                    unit_rows,
                    text_cols=(0, 1, 2, 3),
                    compact=0,
                ),
                "padding:8px 10px",
            ),
            flow(
                842,
                148,
                374,
                [
                    f"<div class='card slate'><div class='stat sm' style='position:static'><span class='num ok'>{RD['detector_cells_technical']} / {RD['detector_cells_total']}</span><span class='lab'>detector-category cells with implemented adapter or existing path</span></div></div>",
                    f"<div class='card accent'><div class='stat sm' style='position:static'><span class='num ember'>{RD['detector_cells_approved']} / {RD['detector_cells_total']}</span><span class='lab'>cells scientifically approved (freeze active; #154 OPEN)</span></div></div>",
                    "<div class='card'><p><b>3 cells structurally N/A:</b> incompatible modality contracts documented explicitly rather than forced.</p></div>",
                ],
                maxh=488,
                gap=16,
            ),
            foot_src(
                "verification/evidence/dataset_registry_v2/detector_applicability.json · #154 OPEN"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table + two figures",
    dominant="85/88 vs 0/88 contrast",
    density="medium",
    colour="slate technical vs amber approved",
    notes=(
        "Draw the crisp boundary between engineering readiness (85/88 detector-modality cells have "
        "a technical path) and scientific approval (0/88 approved while #154 remains open)."
    ),
)

# Slide 19: Historical Exposure Inventory (57/231 Clusters)
slide(
    "Exposure inventory",
    "".join(
        [
            hdr(
                "Act III · Confirmatory anti-leakage audit",
                f"{RD['clusters_outcome_exposed']} of {RD['clusters_total']} provenance clusters are outcome-exposed",
                "FROZEN READINESS",
                "frozen",
                title_size=38,
            ),
            D(
                64,
                156,
                356,
                220,
                "card accent",
                f"<div class='stat' style='position:static'><span class='num ember'>{RD['clusters_outcome_exposed']}</span><span class='lab'>outcome-exposed clusters (previously inspected in historical runs)</span></div>",
            ),
            D(
                456,
                156,
                356,
                220,
                "card slate",
                f"<div class='stat' style='position:static'><span class='num ok'>{RD['clusters_total'] - RD['clusters_outcome_exposed']}</span><span class='lab'>unexposed clusters preserved for clean holdout evaluation</span></div>",
            ),
            D(
                848,
                156,
                368,
                220,
                "card",
                f"<div class='stat' style='position:static'><span class='num'>{RD['clusters_plumbing_exposed']}</span><span class='lab'>plumbing-only exposed clusters (schema inspected, no outcomes read)</span></div>",
            ),
            D(
                64,
                408,
                1152,
                214,
                "card",
                "<h3>Why cluster-level exposure accounting matters</h3>"
                "<ul>"
                "<li><b>No silent reuse:</b> any dataset cluster whose historical detector metrics were inspected cannot enter a fresh confirmatory holdout silently.</li>"
                "<li><b>Cluster deduplication:</b> 235 acquired groups collapse into 231 independent provenance clusters so twin derivations do not inflate effective sample size.</li>"
                "<li><b>Owner choice (D-06):</b> exclude only the 5 plumbing-exposed clusters vs. all 57 outcome-exposed clusters from confirmatory holdout capacity.</li>"
                "</ul>",
            ),
            foot_src(
                "verification/evidence/dataset_registry_v2/exposure_inventory.json · docs/roadmap/OWNER_DECISIONS.md"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="typographic contrast",
    dominant="three exposure counters",
    density="medium",
    colour="terracotta exposed vs slate clean",
    notes=(
        "Highlight the exposure audit: 57 of 231 provenance clusters were outcome-exposed in prior "
        "runs and must be accounted for explicitly before sizing the confirmatory holdout."
    ),
)

# Slide 20: Coupled Pilot vs Holdout Capacity (#153 & OWNER_DECISIONS)
cap_rows = [
    ["16 clusters", "127", "103", "102", "136", "Option A: k=1 fits both"],
    ["24 clusters", "119", "95", "84", "111", "Option B: k=3 tight if excl. 57"],
    ["32 clusters", "111", "87", "76", "101", "Option C: relaxes power or DE"],
]
slide(
    "Pilot capacity",
    "".join(
        [
            hdr(
                "Act III · Statistical pilot design (#153)",
                "Pilot size, exposure rule, and confirmatory power are coupled",
                "AWAITS REVIEW & OWNER",
                "frozen",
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
                        "Balanced pilot",
                        "Holdout (excl. 5)",
                        "Holdout (excl. 57)",
                        "Need k=1 (DE=1.3)",
                        "Need k=3 (DE=1.3)",
                        "Coupled trade-off (D-01 x D-06 x D-08)",
                    ],
                    cap_rows,
                    best={(0, 1), (1, 1)},
                    anom={(1, 2), (2, 2)},
                    text_cols=(0, 5),
                    compact=0,
                ),
                "padding:8px 10px",
            ),
            D(
                64,
                396,
                556,
                222,
                "card slate",
                "<h3>Design parameters</h3>"
                "<p>Effect size <b>&Delta; = 0.05</b>, power <b>0.80</b>, cluster SD <b>&sigma; = 0.10</b>, "
                "design effect <b>DE = 1.3</b> across paired contrasts (k=1 primary vs. k=3 Bonferroni family). "
                "Reconciled across <code>OWNER_DECISIONS.md</code> and <code>reviewer_package_153.md</code>.</p>",
            ),
            D(
                660,
                396,
                556,
                222,
                "card accent",
                "<h3>Governance lock (zero approvals recorded)</h3>"
                "<p>Issues <b>#140</b>, <b>#153</b>, and <b>#154</b> remain <b>OPEN</b>. "
                "No owner decision (D-01 through D-17) has been signed, no independent methodological "
                "attestation has been fabricated, and no pilot run has started.</p>",
            ),
            foot_src(
                "docs/roadmap/OWNER_DECISIONS.md Section 1a · verification/reviewer_package_153.md"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table",
    dominant="coupled capacity matrix",
    density="high",
    colour="slate feasible vs amber tight",
    notes=(
        "Show the exact coupled capacity reconciliation from Phase M: excluding all 57 outcome-exposed "
        "clusters leaves 103/95/87 holdout clusters, which accommodates k=1 contrasts (102/84/76) "
        "but makes k=3 (136/111/101) tight, framing Options A/B/C cleanly for the owner and reviewer."
    ),
)

# Slide 21: Act IV Divider (dark)
slide(
    "Act IV: Industrial platform",
    "".join(
        [
            D(64, 148, 92, 4, "rule"),
            D(64, 174, 900, None, "k", "Act IV · Real-service ETL, MLOps & observability"),
            "<div class='badge live' style='position:absolute;right:64px;top:40px'>LIVE SYNTHETIC E2E</div>",
            flow(
                64,
                214,
                1040,
                [
                    "<h1 style='font-size:74px;line-height:1.02;color:#faf8f5'>From research scripts to a <span class='ember'>live observable data platform</span></h1>",
                    "<p class='lede' style='color:#cbd5e1;max-width:860px'>Real containerized engines, dbt transformations, Airflow orchestration, MLflow tracking, and an OpenTelemetry + Grafana observability stack verified live on synthetic streams.</p>",
                ],
                maxh=360,
                gap=24,
            ),
            foot_src(
                "platform/docker-compose.yml · docs/roadmap/OBSERVABILITY_E2E.md · #167 CLOSED"
            ),
        ]
    ),
    tone="dark",
    role="transition",
    family="typographic statement",
    dominant="act divider headline",
    density="low",
    colour="midnight slate + green",
    notes=(
        "Transition to Act IV: every service shown here ran live in Docker Compose against synthetic "
        "streams only, strictly outside the frozen scientific benchmark."
    ),
)

# Slide 22: Data, Analytics, Quality & MLOps Stack
stack_rows = [
    [
        "Compute & ELT",
        "DuckDB & PySpark marts",
        f"DuckDB {OBS['duckdb_100k_s']:.3f} s vs. Spark {OBS['spark_100k_s']:.3f} s (100k synthetic rows)",
    ],
    [
        "Analytics Eng.",
        "dbt + PostgreSQL warehouse",
        "Bronze / silver / gold medallion layers, schema tests, lineage DAG",
    ],
    [
        "Data Quality",
        "Great Expectations + drift checks",
        "Null ratio, duplicate rate, schema-drift gauge, freshness age gauge",
    ],
    [
        "Orchestration",
        "Apache Airflow (compose profile)",
        "Scheduled DAG runs, retries, failure hooks, backfill controls",
    ],
    [
        "MLOps",
        "MLflow tracking & registry",
        "Run params, metrics, model artifacts, isolated from scientific archives",
    ],
]
slide(
    "Platform stack",
    "".join(
        [
            hdr(
                "Act IV · Data & MLOps engineering",
                "Containerized medallion ETL, quality gates, and MLOps stack",
                "LIVE SYNTHETIC E2E",
                "live",
                title_size=38,
            ),
            D(
                64,
                148,
                1152,
                None,
                "sheet",
                tbl(
                    ["Layer", "Real service / engine", "Verified synthetic benchmark & contract"],
                    stack_rows,
                    best={(0, 2)},
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                474,
                556,
                144,
                "card slate",
                f"<div class='stat sm' style='position:static'><span class='num ok'>{OBS['duckdb_100k_s']:.3f} s vs. {OBS['spark_100k_s']:.3f} s</span><span class='lab'>100k-row synthetic mart wall time (DuckDB 8.7x faster single-node)</span></div>",
            ),
            D(
                660,
                474,
                556,
                144,
                "card",
                "<h3>Compose profiles & clean teardown</h3>"
                "<p>Modular Docker Compose profiles isolate core storage, orchestration, MLOps, and observability so developers run only the needed stack locally.</p>",
            ),
            foot_src(
                "platform/docker-compose.yml · research/kpi_catalog.py · docs/portfolio/CASE_STUDY.md"
            ),
        ]
    ),
    tone="bone",
    role="context",
    family="table",
    dominant="five-layer platform table",
    density="medium",
    colour="slate highlight",
    notes=(
        "Walk through the five platform layers and highlight the measured single-node DuckDB vs. "
        "PySpark 100k-row synthetic mart latency (0.569 s vs. 4.974 s)."
    ),
)

# Slide 23: OpenTelemetry Observability Architecture & 11-Step E2E (#167)
e2e_steps = [
    ["1-3", "Stack health, nominal run & Grafana panels", "PASS · 3 dashboards provisioned"],
    [
        "4-5",
        "Injected failure & Alertmanager webhook",
        f"PASS · {OBS['alerts_received']} live alerts received",
    ],
    ["6-7", "Schema drift & stale freshness gauges", "PASS · drift 0.0->1.0; age 91,503,613 s"],
    [
        "8-9",
        "Synthetic unit_runner drill & non-synthetic refusal",
        "PASS · P-TAB 80 units, 3 faults, 4 Tempo spans",
    ],
    [
        "10-11",
        "Collector outage, Alloy restart & live browser capture",
        "PASS · 3 spans resumed + 3 Grafana PNGs",
    ],
]
slide(
    "Observability E2E",
    "".join(
        [
            hdr(
                "Act IV · Observability & alerting (#167)",
                f"All {OBS['e2e_steps_verified']} live OpenTelemetry E2E checks pass including collector recovery",
                "LIVE SYNTHETIC E2E",
                "live",
                title_size=36,
            ),
            D(
                64,
                148,
                776,
                None,
                "sheet",
                tbl(
                    ["Steps", "Live verification scenario", "Observed result (2026-11-29)"],
                    e2e_steps,
                    best={(0, 2), (1, 2), (2, 2), (3, 2), (4, 2)},
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
                "padding:8px 10px",
            ),
            flow(
                872,
                148,
                344,
                [
                    f"<div class='card slate'><div class='stat sm' style='position:static'><span class='num ok'>+{OBS['telemetry_overhead_1k_pct']:.2f}%</span><span class='lab'>measured OTel instrumentation overhead on 1k-row synthetic run</span></div></div>",
                    f"<div class='card accent'><div class='stat sm' style='position:static'><span class='num'>{OBS['e2e_steps_verified']} / {OBS['e2e_steps_verified']}</span><span class='lab'>E2E steps verified live with clean Docker teardown</span></div></div>",
                    "<div class='card'><p><b>Pipeline:</b> App OTel SDK &rarr; Grafana Alloy &rarr; Prometheus, Loki, Tempo &rarr; Grafana 13.3.2 &amp; Alertmanager.</p></div>",
                ],
                maxh=488,
                gap=16,
            ),
            foot_src(
                "platform/e2e_check.py · docs/thesis-remediation/evidence/observability-e2e-2026-11-29/e2e_report.json"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="flow diagram",
    dominant="11-step E2E table + overhead stat",
    density="high",
    colour="green / slate verified",
    notes=(
        "Present the live #167 E2E verification: 11/11 steps passed against real containers, "
        "including positive schema drift, stale freshness, synthetic unit_runner drill with "
        "non-synthetic origin refusal, and Alloy collector outage recovery."
    ),
)

# Slide 24: Live Grafana Render 1 (Pipeline Overview)
slide(
    "Grafana: overview",
    "".join(
        [
            hdr(
                "Act IV · Genuine live dashboard capture (1 of 2)",
                "Grafana 13.3.2 Pipeline Overview during synthetic E2E execution",
                "LIVE SYNTHETIC E2E",
                "live",
                title_size=36,
            ),
            D(
                64,
                142,
                848,
                492,
                "shot-frame",
                "<img src='assets/grafana_pipeline_overview.png' alt='Live Grafana Pipeline Overview dashboard'/>",
            ),
            flow(
                936,
                148,
                280,
                [
                    "<div class='card slate'><h3>Verified live signals</h3>"
                    "<ul>"
                    "<li>Real Prometheus scrape of synthetic ETL runs.</li>"
                    "<li>Run counts, latency histograms, and stage throughput rendered in headless Chromium (1440x900).</li>"
                    "</ul></div>",
                    "<div class='card accent'><h3>Zero synthetic mockups</h3>"
                    "<p>Captured directly from the running Docker Compose stack during <code>platform/e2e_check.py</code> (PR #255).</p></div>",
                ],
                maxh=480,
                gap=16,
            ),
            foot_src(
                "docs/thesis-remediation/evidence/observability-e2e-2026-11-29/screenshots/pipeline-overview.png"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="image-led",
    dominant="live Grafana screenshot",
    density="low",
    image="live Grafana PNG 1440x900",
    colour="real telemetry render",
    notes=(
        "Point out that this is a genuine headless-Chromium screenshot captured from the live "
        "Grafana 13.3.2 instance during the 11-step E2E run, not a hand-drawn mockup."
    ),
)

# Slide 25: Live Grafana Render 2 (Alerting + Data Observability)
slide(
    "Grafana: alerts & DQ",
    "".join(
        [
            hdr(
                "Act IV · Genuine live dashboard capture (2 of 2)",
                "Alerting and Data Observability panels confirm live drift and freshness",
                "LIVE SYNTHETIC E2E",
                "live",
                title_size=34,
            ),
            D(
                64,
                146,
                560,
                366,
                "shot-frame",
                "<img src='assets/grafana_pipeline_reliability_alerting.png' alt='Live Grafana Pipeline Reliability and Alerting dashboard'/>",
            ),
            D(
                656,
                146,
                560,
                366,
                "shot-frame",
                "<img src='assets/grafana_data_observability.png' alt='Live Grafana Data Observability dashboard'/>",
            ),
            D(
                64,
                528,
                560,
                96,
                "card slate",
                "<p><b>Reliability &amp; Alerting:</b> live alert firing state, error-rate panels, and Alertmanager webhook receipt verified on injected failure.</p>",
            ),
            D(
                656,
                528,
                560,
                96,
                "card accent",
                "<p><b>Data Observability (4 new panels):</b> positive schema drift (0.0 &rarr; 1.0), stale freshness age (91,503,613 s), null ratio, and duplicate rate.</p>",
            ),
            foot_src(
                "platform/config/grafana/dashboards/ · observability-e2e-2026-11-29/screenshots/"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="image-led",
    dominant="two live Grafana dashboards",
    density="medium",
    image="two live Grafana PNGs",
    colour="real telemetry renders",
    notes=(
        "Highlight the four new Data Observability stat panels added in PR #255 showing non-zero "
        "schema drift and stale freshness age alongside the reliability and alerting dashboard."
    ),
)

# Slide 26: 11 Runbooks & Synthetic Detector-Contract Drill
rb_rows = [
    ["Ingestion & storage", "Source failure, schema drift, freshness SLA breach, partial load"],
    ["Compute & pipeline", "Null/duplicate spike, task timeout, DuckDB/Spark OOM, dbt failure"],
    ["Observability & ops", "Collector outage (Alloy), alert storm suppression, MLflow failure"],
]
slide(
    "Runbooks & drill",
    "".join(
        [
            hdr(
                "Act IV · Operational readiness (#167)",
                "Eleven failure runbooks and synthetic detector-contract drill",
                "LIVE SYNTHETIC E2E",
                "live",
                title_size=38,
            ),
            D(
                64,
                148,
                690,
                None,
                "sheet",
                tbl(
                    ["Runbook domain", "Documented procedures (11 total)"],
                    rb_rows,
                    text_cols=(0, 1),
                    compact=0,
                ),
                "padding:8px 10px",
            ),
            D(
                64,
                404,
                690,
                214,
                "card",
                "<h3>Every runbook follows one deterministic template</h3>"
                "<p>Symptom query (PromQL / LogQL / TraceQL), immediate blast-radius triage, "
                "root-cause confirmation, safe rollback or collector recovery command, and post-incident "
                "verification check without touching frozen scientific datasets.</p>",
            ),
            flow(
                786,
                148,
                430,
                [
                    "<div class='card slate'><h3>Synthetic unit_runner drill (Step 8)</h3>"
                    "<ul>"
                    "<li>Modality: <b>P-TAB</b> synthetic stream only.</li>"
                    "<li>Evaluated <b>80</b> units with <b>3</b> injected faults.</li>"
                    "<li>Exported <b>4</b> correlated Tempo trace spans.</li>"
                    "</ul></div>",
                    "<div class='card accent'><h3>Guardrail proof (Step 9)</h3>"
                    "<p>Passing any non-synthetic origin to <code>unit_runner</code> fails closed immediately, "
                    "proving the platform cannot accidentally execute on acquired scientific datasets.</p></div>",
                ],
                maxh=476,
                gap=16,
            ),
            foot_src("docs/roadmap/RUNBOOKS.md · docs/roadmap/OBSERVABILITY_E2E.md · #167 CLOSED"),
        ]
    ),
    tone="bone",
    role="evidence",
    family="editorial",
    dominant="runbook inventory + drill proof",
    density="medium",
    colour="slate drill vs amber guardrail",
    notes=(
        "Close Act IV by highlighting the 11 operational runbooks and the Step 8/9 fail-closed "
        "detector-contract drill proving non-synthetic origins are rejected at runtime."
    ),
)
