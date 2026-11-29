# ruff: noqa: E501
"""Act V Exploratory AIOps (Slides 27-30), Act VI Governance & Conclusion (Slides 31-32), and Backup Q&A (Slides 33-38)."""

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
    tbl,
)

FACTS = publication_facts.load_facts(ROOT, include_aiops_v1=False)
RD = FACTS["readiness"]
VER = FACTS["verification"]
V2 = FACTS["aiops_v2"]
FT = V2["fusion_test"]
FD = V2["fusion_domain_recall"]
REAS = V2["reassessment"]
MM = V2["missing_modality"]


def _load_campaign_archive() -> dict:
    archive = ROOT / "docs/thesis-remediation/evidence/release-44303335021/mutation-campaign.tar.gz"
    with tarfile.open(archive) as tar:
        member = next(m for m in tar.getmembers() if m.name.endswith("mutation-campaign.json"))
        return json.load(io.TextIOWrapper(tar.extractfile(member)))["analysis"]


CAMP = _load_campaign_archive()

# Slide 27: Act V Divider (dark)
slide(
    "Act V: Exploratory AIOps",
    "".join(
        [
            D(64, 148, 92, 4, "rule"),
            D(64, 174, 900, None, "k", "Act V · Multimodal synthetic AIOps without LLMs"),
            "<div class='badge aiops' style='position:absolute;right:64px;top:40px'>EXPLORATORY AIOPS</div>",
            flow(
                64,
                214,
                1040,
                [
                    "<h1 style='font-size:74px;line-height:1.02;color:#faf8f5'>What logs, metrics, and data checks <span class='ember'>see and miss</span></h1>",
                    "<p class='lede' style='color:#cbd5e1;max-width:860px'>A leak-audited 960-episode synthetic operational corpus tests classical local log NLP (#172), five-way multimodal fusion (#180), and failure-prediction limits with zero LLM dependencies.</p>",
                ],
                maxh=360,
                gap=24,
            ),
            foot_src(
                "research/operational_corpus.py · research/operational_nlp.py · research/multimodal_fusion.py"
            ),
        ]
    ),
    tone="dark",
    role="transition",
    family="typographic statement",
    dominant="act divider headline",
    density="low",
    colour="midnight slate + violet",
    notes=(
        "Introduce Act V and reiterate the evidence tier: exploratory synthetic AIOps on Corpus v2 "
        "(960 episodes), strictly distinct from real production telemetry and the frozen benchmark."
    ),
)

# Slide 28: Corpus v2 & 8-Class Leakage Audit
c2_rows = [
    ["Chronological split", "train = 553 · val = 205 · test = 202 (960 total episodes)"],
    ["Regime coverage", "20 fault & complex regimes + 220 normal + 100 benign warnings"],
    ["Silent DQ realism", "5 silent data-quality faults emit identical nominal INFO logs"],
    ["Surface-form shift", "Held-out test separates seen (n=89) vs. unseen (n=113) templates"],
    ["Degraded telemetry", "Missing logs/traces/metrics slice (n=30) + delayed/ambiguous runs"],
]
slide(
    "Corpus v2 & leakage",
    "".join(
        [
            hdr(
                "Act V · Multimodal operational benchmark",
                f"Corpus v2 ({V2['episodes_total']} episodes) enforces strict 8-class leakage isolation",
                "EXPLORATORY AIOPS",
                "aiops",
                title_size=36,
            ),
            D(
                64,
                148,
                744,
                None,
                "sheet",
                tbl(
                    ["Design property", "Corpus v2.0.0 specification"],
                    c2_rows,
                    text_cols=(0, 1),
                    compact=0,
                ),
                "padding:8px 10px",
            ),
            flow(
                840,
                148,
                376,
                [
                    "<div class='card slate'><h3>Physical directory isolation</h3>"
                    "<p><code>telemetry/</code> and <code>ground_truth/</code> are written to separate trees. "
                    "Feature extractors never open ground-truth files.</p></div>",
                    "<div class='card accent'><h3>8-class leakage audit: 0 findings</h3>"
                    "<p><code>research/leakage.py</code> checks ground-truth access, run names, file paths, "
                    "duplicates, temporal windows, source reuse, repeated realizations, and fit-split scope.</p></div>",
                ],
                maxh=488,
                gap=16,
            ),
            foot_src(
                "docs/roadmap/INCIDENT_CATALOG.md · docs/roadmap/LEAKAGE.md · research/leakage.py"
            ),
        ]
    ),
    tone="bone",
    role="context",
    family="table",
    dominant="corpus specification + audit",
    density="medium",
    colour="slate isolation vs amber audit",
    notes=(
        "Explain how Corpus v2 closes the trivial shortcuts of the earlier 14-incident v1 set: "
        "silent data-quality faults now emit identical nominal INFO logs and test logs shift templates."
    ),
)

# Slide 29: Classical Local Operational NLP Without LLMs (#172)
nlp_bars = [
    ("Seen templates (n=89)", V2["nlp_seen_macro_f1"], "#0072b2"),
    ("TF-IDF word LogReg (all)", V2["nlp_word_logreg_macro_f1"], "#334155"),
    ("Keyword rule baseline", 0.4908, "#475569"),
    ("Template frequency", 0.4346, "#64748b"),
    ("TF-IDF char LogReg", 0.4235, "#64748b"),
    ("Unseen templates (n=113)", V2["nlp_unseen_macro_f1"], "#b45309"),
]
slide(
    "Operational NLP",
    "".join(
        [
            hdr(
                "Act V · Classical local log NLP (#172)",
                "Local TF-IDF handles seen templates (0.69) but drops on unseen text (0.20)",
                "EXPLORATORY AIOPS",
                "aiops",
                title_size=34,
            ),
            hbar_svg(64, 152, 710, 444, nlp_bars, 0.80, label_w=260),
            flow(
                800,
                144,
                416,
                [
                    "<div class='card slate' style='padding:14px 18px'><h3>Zero LLMs, sub-150 ms CPU fit</h3>"
                    "<p>Train-only TF-IDF and Drain miners (<code>uses_llm_or_external_api: false</code>).</p></div>",
                    "<div class='card' style='padding:14px 18px'><h3>Query-excluded incident retrieval</h3>"
                    f"<p><b>Exact kind:</b> P@1 = 0.4825, MRR = <b>{V2['retrieval_mrr']:.4f}</b><br>"
                    f"<b>Domain:</b> P@1 = 0.7544, MRR = <b>{V2['retrieval_domain_mrr']:.4f}</b><br>"
                    "<b>Clustering:</b> Aggl. ARI 0.3306 / NMI 0.6833 (exploratory only).</p></div>",
                    "<div class='card accent' style='padding:14px 18px'><h3>Key negative finding</h3>"
                    "<p>Silent DQ faults emit nominal INFO logs, so text models cannot separate them from healthy runs.</p></div>",
                ],
                maxh=508,
                gap=12,
            ),
            foot_src(
                "docs/roadmap/OPERATIONAL_NLP.md · operational-nlp-2026-11-29/nlp_evaluation.json"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="bar",
    dominant="macro-F1 bar breakdown",
    density="high",
    colour="blue seen vs terracotta unseen",
    notes=(
        "Present both the strength and the honest failure modes of classical local NLP (#172): "
        "fast, deterministic, strong on seen templates (0.6946 macro-F1) and domain retrieval "
        "(0.7719 MRR), but brittle on unseen phrasing templates (0.1989) and blind to silent DQ."
    ),
)

# Slide 30: Five-Way Multimodal Fusion & Phase H Reassessment (#180)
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
                "Act V · Multimodal fusion & reassessment (#180)",
                f"Hybrid fusion reaches 1.00 recall across domains, at {FT['hybrid']['false_alert_burden_per_100']:.2f} FAB/100",
                "EXPLORATORY AIOPS",
                "aiops",
                title_size=35,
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
                "padding:8px 10px",
            ),
            flow(
                848,
                148,
                368,
                [
                    "<div class='card slate'><h3>Structural complementarity</h3>"
                    "<p><code>data_only</code> catches 100% of silent DQ but misses 90% of infra faults; "
                    "<code>metrics_traces</code> achieves 0.0 FAB/100 but 0.00 silent-DQ recall. "
                    "Only <code>hybrid</code> covers all 4 domains (1.00).</p></div>",
                    "<div class='card accent'><h3>Phase H v2 reassessment</h3>"
                    f"<ul><li><b>Pre-onset:</b> {REAS['pre_onset_prediction']['progressive_degradation_recall']:.2f} progressive vs. "
                    f"{REAS['pre_onset_prediction']['sudden_fault_recall']:.2f} sudden (9.4% FPR).</li>"
                    f"<li><b>Root cause:</b> {REAS['root_cause_abstention']['coverage']:.2f} coverage, "
                    f"{REAS['root_cause_abstention']['top1_precision_over_diagnosed']:.2f} prec., "
                    f"{REAS['root_cause_abstention']['ambiguous_or_unknown_abstention_rate']:.2f} abstention.</li>"
                    "</ul></div>",
                ],
                maxh=488,
                gap=14,
            ),
            foot_src(
                "docs/roadmap/MULTIMODAL_FUSION.md · paper/figures/multimodal_fusion.pdf · n=202 test"
            ),
        ]
    ),
    tone="bone",
    role="evidence",
    family="table",
    dominant="five-config fusion table",
    density="high",
    colour="slate best vs terracotta blind spots",
    notes=(
        "Highlight the exact complementarity trade-off: neither data checks nor runtime telemetry "
        "alone covers all fault classes, while combining them raises recall to 1.00 at the cost of "
        "unseen-template false alerts inherited from logs (56.25 FAB/100)."
    ),
)

# Slide 31: Risk-Tiered Verification & Mutation Governance (role="mutation-governance")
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
    "Mutation governance",
    "".join(
        [
            hdr(
                "Act VI · Research & software quality governance (#109-#112)",
                "Risk-tiered L1-L4 mutation governance and 88/88 current records",
                "SOFTWARE GOVERNANCE",
                "gov",
                title_size=36,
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
                "padding:8px 10px",
            ),
            D(
                64,
                396,
                744,
                224,
                "card",
                "<h3>What verification proves and does not prove</h3>"
                f"<p>Linux controller archive (<code>release-44303335021</code>): <b>{c_tot['eligible']:,}</b> eligible mutants, "
                f"<b>{c_tot['killed']:,}</b> killed, <b>{c_tot['survived']:,}</b> survived, <b>{c_tot['timeout']} timed out</b> "
                f"(never counted as kills), and <b>{c_excl}</b> owner-reviewed equivalent exclusions. "
                "Separately, all <b>23/23</b> injected scientific faults are caught and "
                f"<b>{VER['focused_records_current']}/{VER['focused_records_total']}</b> supplementary focused records match live source hashes.</p>"
                "<p class='note' style='margin-top:8px'>Bounded code-integrity evidence only: never proves statistical validity or independent attestation.</p>",
            ),
            flow(
                838,
                148,
                378,
                [
                    f"<div class='card slate'><div class='stat sm' style='position:static'><span class='num ok'>{c_tot['eligible']:,}</span><span class='lab'>archive mutants ({c_tot['killed']:,} killed, {c_tot['survived']:,} survived, {c_tot['timeout']} timed out)</span></div></div>",
                    f"<div class='card accent'><div class='stat sm' style='position:static'><span class='num ember'>{VER['focused_records_current']} / {VER['focused_records_total']}</span><span class='lab'>focused records matching live source_sha256 (0 stale)</span></div></div>",
                    "<div class='card'><p><b>DoR / DoD (#109-#112):</b> separate experiment vs. code-change gates in <code>GOVERNANCE_DOR_DOD.md</code>.</p></div>",
                ],
                maxh=476,
                gap=14,
            ),
            foot_src(
                "release-44303335021/mutation-campaign.tar.gz · docs/thesis-remediation/GOVERNANCE_DOR_DOD.md"
            ),
        ]
    ),
    tone="bone",
    role="mutation-governance",
    family="table + two figures",
    dominant="L2-L4 governance table",
    density="high",
    colour="slate pass vs terracotta caveats",
    notes=(
        "Present the exact archived campaign counts alongside the 88/88 current supplementary "
        "focused records and state clearly that mutation testing guards implementation fidelity "
        "rather than proving scientific hypotheses."
    ),
)

# Slide 32: Main Defense Conclusion & Practitioner Decision Guide (dark)
guide_rows = [
    [
        "Missing / invalid schema",
        "Great Expectations + dbt",
        "Zero label cost; 1.00 structural recall",
    ],
    ["Univariate spikes", "Z-score / IQR + bounds", "Millisecond latency; explicit audit trail"],
    [
        "Multivariate combinations",
        "ECOD/HBOS + Isolation Forest",
        "Add VAE/DIF only when CPU budget allows",
    ],
    [
        "Distribution / time shift",
        "Windowed drift monitor",
        "Monitor prevalence; never freeze thresholds",
    ],
    [
        "Silent DQ + infra ops",
        "Hybrid DQ + OTel telemetry",
        "Control log FAB via template drift monitoring",
    ],
]
slide(
    "Conclusion",
    "".join(
        [
            hdr(
                "Act VI · Defense synthesis",
                "Match the detector family to the fault, and govern the boundary",
                "DEFENSE TAKEAWAYS",
                "gov",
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
                        "Operational fault class",
                        "Evidence-backed choice",
                        "Bounded caveat / operational rule",
                    ],
                    guide_rows,
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                458,
                556,
                164,
                "card",
                "<h3>Completed without violating the freeze</h3>"
                "<p>End-to-end platform observability (#167), classical local NLP (#172), 5-way multimodal "
                "fusion (#180), DoR/DoD governance (#109-#112), and reconstructed paper &amp; slides with "
                "bit-identical scientific fingerprints.</p>",
            ),
            D(
                660,
                458,
                556,
                164,
                "card accent",
                "<h3>Next authorized scientific step</h3>"
                "<p>Complete independent methodological review of <b>#153</b>, record explicit owner decisions "
                "<b>D-01..D-17</b> (including #154 units and #140 scope), and only then lift the freeze for the v2 pilot.</p>",
            ),
            foot_src(
                "paper/main.tex Section VI & Table X (Practitioner Guide) · Backup slides 33-38 follow for Q&A"
            ),
        ]
    ),
    tone="dark",
    role="summary",
    family="table",
    dominant="practitioner decision guide",
    density="medium",
    colour="midnight slate + amber next step",
    notes=(
        "Deliver the closing message for the main 32-slide defense: match detector families to "
        "concrete fault classes, combine data checks with runtime telemetry carefully, and gate "
        "the next scientific campaign behind #153 review and owner decisions."
    ),
)

# ---------------- BACKUP Q&A SLIDES (33-38) ----------------

# Slide 33: B1 Multi-Schema & Neural Matrix
b1_rows = [
    [
        "Customer table (reference)",
        "0.93 rank corr. across schemas",
        "IF 0.89 / VAE 0.92 / DIF 1.00 multivar",
    ],
    [
        "E-commerce orders schema",
        "Same family specialization",
        "Scaling shifts drift & multivar magnitudes",
    ],
    [
        "IoT sensor stream schema",
        "Rules keep structural edge",
        "Column-wise ML trails on joint faults",
    ],
    [
        "Neural models (6 PyOD)",
        "Default CPU hyperparameters",
        "Below +0.02 AP bar on 100-problem pool",
    ],
]
slide(
    "Backup B1",
    "".join(
        [
            hdr(
                "Backup B1 · Multi-schema & neural scope",
                "Cross-schema structure holds (rho = 0.93); magnitudes depend on scaling",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=35,
            ),
            D(
                64,
                156,
                1152,
                None,
                "sheet",
                tbl(
                    ["Study slice", "Observed structural pattern", "Recorded boundary"],
                    b1_rows,
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                466,
                1152,
                148,
                "card slate",
                "<h3>Q&amp;A note on neural tuning</h3>"
                "<p>All six neural detectors ran on CPU with default PyOD hyperparameters to match the untuned "
                "classical baselines fairly. Tuned neural architectures or GPU training remain explicit out-of-scope "
                "follow-ups tracked in #80 rather than negative claims against deep anomaly detection in general.</p>",
            ),
            foot_src("paper/main.tex Section IV & Appendix C · issue #80 OPEN"),
        ]
    ),
    tone="bone",
    role="backup",
    family="table",
    dominant="multi-schema summary",
    density="medium",
    colour="slate",
    notes="Backup slide for committee questions on multi-schema generality and untuned neural baselines.",
)

# Slide 34: B2 Chronological Credit Card & LSTM Pilot
b2_rows = [
    [
        "Credit Card chronological",
        "HBOS / ECOD remain competitive",
        "Train on early time, test on late window",
    ],
    [
        "Bank Marketing chronological",
        "Prevalence 5.8% -> 39.3%",
        "Matched control cuts AP gain 0.26 -> 0.06",
    ],
    [
        "LSTM Autoencoder pilot",
        "0.25 drift recall vs. 0.50 LOF",
        "Sequence model adds cost without beating LOF",
    ],
    [
        "64 pool dataset-detector pairs",
        "31 / 64 lose AP chronologically",
        "Temporal degradation is not universal",
    ],
]
slide(
    "Backup B2",
    "".join(
        [
            hdr(
                "Backup B2 · Temporal splits & sequence pilot",
                "Chronological validation exposes threshold failure more than rank collapse",
                "HISTORICAL BENCHMARK",
                "hist",
                title_size=34,
            ),
            D(
                64,
                156,
                1152,
                None,
                "sheet",
                tbl(
                    ["Temporal study", "Measured outcome", "Interpretation & caveat"],
                    b2_rows,
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                466,
                1152,
                148,
                "card accent",
                "<h3>Why chronological splits are kept separate</h3>"
                "<p>Window-based drift detection and chronological splits use a separate protocol so row-level "
                "stratified AP is never pooled with temporal alert delay or prevalence-shift rates (#78 OPEN).</p>",
            ),
            foot_src("paper/main.tex Section IV & Appendix D · issue #78 OPEN"),
        ]
    ),
    tone="bone",
    role="backup",
    family="editorial",
    dominant="temporal pilot summary",
    density="medium",
    colour="terracotta",
    notes="Backup slide for questions on chronological splits, Bank Marketing shift, and the LSTM pilot.",
)

# Slide 35: B3 Owner Decisions D-01..D-17 Readiness Map
d_rows = [
    ["D-01, D-02, D-06, D-08", "Coupled pilot size, exposure exclusion, contrast family k, power"],
    [
        "D-03, D-04, D-05",
        "Experimental unit approval (P-TAB..P-GRP), detector cells (85/88), seeds",
    ],
    ["D-07, D-09, D-10", "Operating-point protocol, missing/timeout scoring rule, compute budget"],
    ["D-11 through D-17", "Freeze lift authority, external attestation scope, archive publication"],
]
slide(
    "Backup B3",
    "".join(
        [
            hdr(
                "Backup B3 · Owner decision register",
                "Seventeen explicit owner decisions gate lifting the scientific freeze",
                "AWAITS OWNER APPROVAL",
                "frozen",
                title_size=35,
            ),
            D(
                64,
                152,
                1152,
                None,
                "sheet",
                tbl(
                    ["Decision IDs", "Scope gated before confirmatory execution"],
                    d_rows,
                    text_cols=(0, 1),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                448,
                1152,
                166,
                "card accent",
                "<h3>Zero approvals fabricated</h3>"
                "<p>Every decision row in <code>docs/roadmap/OWNER_DECISIONS.md</code> currently records "
                "<code>Status: pending owner decision</code>. Coupled capacity Options A, B, and C make the "
                "trade-off explicit without pre-committing the thesis author or independent reviewer (#153).</p>",
            ),
            foot_src("docs/roadmap/OWNER_DECISIONS.md · verification/reviewer_package_153.md"),
        ]
    ),
    tone="bone",
    role="backup",
    family="ledger",
    dominant="decision register",
    density="medium",
    colour="amber pending",
    notes="Backup slide listing the grouped owner decisions D-01 through D-17.",
)

# Slide 36: B4 Multimodal Ablations & Missing-Modality Sensitivity
mm_rows = [
    ["rule_or (hybrid)", "1.00", "0.8932", "High recall; simple interpretable OR gate"],
    [
        "calibrated_score_mean",
        f"{FT['hybrid']['recall']:.2f}",
        f"{FT['hybrid']['f1']:.4f}",
        f"AUPRC {FT['hybrid']['auprc']:.4f}; FAB {FT['hybrid']['false_alert_burden_per_100']:.2f}/100",
    ],
    [
        "logistic_stacking",
        "1.00",
        "0.99+",
        "AUPRC 1.0000 on synthetic test; risk of overfit on synthetic",
    ],
    [
        f"missing_modality (n={MM['missing_modality_test_count']})",
        f"{MM['missing_recall']:.2f}",
        "degraded",
        "Fallback keeps 1.00 recall when one telemetry stream drops",
    ],
]
slide(
    "Backup B4",
    "".join(
        [
            hdr(
                "Backup B4 · Fusion ablations & degraded telemetry",
                "Fusion strategies agree on complementarity; synthetic stacking risks overfit",
                "EXPLORATORY AIOPS",
                "aiops",
                title_size=34,
            ),
            D(
                64,
                156,
                1152,
                None,
                "sheet",
                tbl(
                    ["Fusion strategy / slice", "Recall", "F1 / slice", "Interpretation & caveat"],
                    mm_rows,
                    text_cols=(0, 3),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                466,
                1152,
                148,
                "card slate",
                "<h3>Why calibrated_score_mean is reported in the main table</h3>"
                "<p><code>logistic_stacking</code> reaches 1.0000 AUPRC on synthetic Corpus v2 because synthetic "
                "feature combinations are clean. Reporting <code>calibrated_score_mean</code> in the main table "
                "avoids overstating AIOps skill on synthetic telemetry.</p>",
            ),
            foot_src(
                "docs/thesis-remediation/evidence/multimodal-fusion-2026-11-29/fusion_evaluation.json"
            ),
        ]
    ),
    tone="bone",
    role="backup",
    family="table",
    dominant="ablation table",
    density="medium",
    colour="slate",
    notes="Backup slide explaining the three fusion strategies and the n=30 missing-modality slice.",
)

# Slide 37: B5 Fail-Closed Certification Semantics & Fingerprint Lineage
cert_rows = [
    [
        "CERTIFIED",
        "All 7 required profiles pass on one clean revision and locked dependency set.",
        "Binds one revision only; CI run, not external attestation.",
    ],
    [
        "INCOMPLETE",
        "One or more required profiles missing, stale, or not yet run.",
        "Never upgraded by passing unrelated profiles.",
    ],
    [
        "REJECTED",
        "Any profile fails, hash mismatches, or dependency lock diverges.",
        "Fail-closed: blocks release certification automatically.",
    ],
]
slide(
    "Backup B5",
    "".join(
        [
            hdr(
                "Backup B5 · Fail-closed certification semantics (#111)",
                "Release verdicts recompute raw evidence and bind one exact revision",
                "SOFTWARE GOVERNANCE",
                "gov",
                title_size=35,
            ),
            D(
                64,
                152,
                1152,
                None,
                "sheet",
                tbl(
                    ["Verdict", "Machine-checked condition", "Explicit trust boundary"],
                    cert_rows,
                    best={(0, 0)},
                    anom={(2, 0)},
                    text_cols=(0, 1, 2),
                    compact=0,
                ),
                "padding:8px 12px",
            ),
            D(
                64,
                448,
                1152,
                166,
                "card",
                "<h3>Immutable fingerprint lineage verified across this session</h3>"
                "<p><code>scientific_fingerprint() = 00bc79c11881ea6d...bf15d61</code><br>"
                "<code>measurement_fingerprint() = 9cd603c619d15e17...4d7285d</code><br>"
                "Zero bytes in <code>src/etl_benchmark/</code>, <code>experiments/*.py</code>, or sealed scientific archives were altered.</p>",
            ),
            foot_src(
                "verification/certification.md · verification/release_policy.json · experiments/provenance.py"
            ),
        ]
    ),
    tone="bone",
    role="backup",
    family="comparison",
    dominant="fail-closed verdict table",
    density="medium",
    colour="slate certified vs terracotta rejected",
    notes="Backup slide detailing CERTIFIED / INCOMPLETE / REJECTED semantics and fingerprint invariance.",
)

# Slide 38: B6 Data Governance, Ethics & Claim-to-Evidence Close (role="close", tone="dark")
slide(
    "Close",
    "".join(
        [
            D(64, 108, 92, 4, "rule"),
            D(64, 134, 860, None, "k", "Backup B6 · Data governance, ethics & traceability (#101)"),
            "<div class='badge gov' style='position:absolute;right:64px;top:40px'>ACADEMIC INTEGRITY</div>",
            flow(
                64,
                178,
                1152,
                [
                    "<h1 style='font-size:56px;line-height:1.05;color:#faf8f5'>Reproducible code, non-redistributed data, and <span class='ember'>traceable claims</span></h1>",
                    "<div style='display:flex;gap:24px;margin-top:8px'>"
                    "<div class='card' style='flex:1'><h3>Licensing &amp; privacy</h3>"
                    "<p>No raw Kaggle or third-party datasets are redistributed in Git; checksums and retrieval instructions only. "
                    "PCA-transformed banking features carry known re-identification limits.</p></div>"
                    "<div class='card' style='flex:1'><h3>Funding &amp; disclosures</h3>"
                    "<p>Unfunded ESILV master thesis with zero competing interests. Every reference is verified 1-to-1 in "
                    "<code>verification/references.md</code> and linked in Appendix F.</p></div>"
                    "</div>",
                    "<p class='src' style='margin-top:16px;color:#cbd5e1'>Thank you &nbsp;·&nbsp; github.com/theobigand/etl-anomaly-benchmark &nbsp;·&nbsp; Press N to toggle speaker notes</p>",
                ],
                maxh=468,
                gap=18,
            ),
        ]
    ),
    tone="dark",
    role="close",
    family="close",
    dominant="closing statement + disclosures",
    density="medium",
    colour="midnight slate + terracotta",
    notes=(
        "Closing slide covering T371-T378 academic declarations (non-redistribution, PCA banking "
        "anonymization limits, unfunded thesis, zero competing interests) and Appendix F claim-to-evidence traceability."
    ),
)
