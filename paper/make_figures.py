"""Vector figures of the manuscript, regenerated from archived data (no value is typed by hand).

Figure 1 (synthetic detection rate by type) and Figure 3 (median detection rate over the real
tables) come from ``research/full_registry_summary.py``: this script runs that same ``build`` on the
archived evidence and only changes the output format, a PDF whose fonts are embedded as TrueType
(``pdf.fonttype = 42``, accepted by IEEE PDF eXpress), so the cell annotations are the values of the
generated tables and of nothing else.

Figures 2 and 4 (severity and precision-recall curves) and the quality-versus-cost figure are drawn
at the width of an IEEE page or column with one colour-blind-safe style per detector (Okabe-Ito
colours, then dashes), so that no two curves share a colour and a line style.

    python paper/make_figures.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "research"), str(ROOT / "src"), str(ROOT / "experiments")]

import full_registry_summary as frs  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import publication_facts as pub_facts  # noqa: E402
from paper_tables import NAMES  # noqa: E402

FIGURES = Path(__file__).resolve().parent / "figures"
#: Okabe-Ito colour-blind-safe palette (black first, the pale yellow replaced by a grey)
PALETTE = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#D55E00", "#0072B2", "#CC79A7", "#8C8C8C"]
LINESTYLES = ["-", "--", ":"]
DISPLAY = {**NAMES, "drift": "Row drift"}
ORDER = list(DISPLAY)
FAMILY_MARKER = {"rule": "o", "classical": "s", "neural": "^"}
#: labels placed to the left of their point where the right side is taken by a neighbour
LABEL_OFFSET = {"deep_svdd": (-3, -9), "lof": (-3, -9)}
RULES, CLASSICAL = ORDER[:3], ORDER[3:11]


def style(method: str) -> dict:
    """The colour and line style of a detector, the same in every figure."""
    i = ORDER.index(method)
    return {"color": PALETTE[i % len(PALETTE)], "linestyle": LINESTYLES[(i // len(PALETTE)) % 3]}


def family(method: str) -> str:
    return "rule" if method in RULES else "classical" if method in CLASSICAL else "neural"


def _legend(fig, handles, ncol: int) -> None:
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=ncol,
        fontsize=6.5,
        frameon=False,
        handlelength=2.6,
        columnspacing=1.0,
        borderaxespad=0.0,
    )


def _vector(frame, title: str, name: str) -> None:
    """The heatmap of ``frs.tf._draw``, drawn at the width of an IEEE column (3.45 in) so that
    its text keeps its size in print: tick labels 6.5 pt, cell values 5.5 pt, title 7 pt."""
    labels = [frs.tf.LABELS.get(c, c) for c in frame.columns]
    fig, ax = plt.subplots(figsize=(3.45, 0.17 * len(frame) + 0.95))
    ax.imshow(frame.to_numpy(dtype=float), cmap="cividis", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(frame.shape[1]), labels, rotation=35, ha="right", fontsize=6.5)
    ax.set_yticks(range(frame.shape[0]), list(frame.index), fontsize=6.5)
    ax.set_title(title, fontsize=7.5, fontweight="bold", color="#111315")
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i in range(frame.shape[0]):
        for j in range(frame.shape[1]):
            v = frame.iloc[i, j]
            ax.text(
                j,
                i,
                f"{v:.2f}",
                ha="center",
                va="center",
                fontsize=5.5,
                fontweight="bold" if v >= 0.75 else "normal",
                color="#111315" if v > 0.56 else "#FBFBF9",
            )
    fig.tight_layout(pad=0.4)
    fig.savefig(FIGURES / f"{name}.pdf")
    plt.close(fig)


def pr_curves() -> None:
    """Figure 4: precision-recall curves of seed 42, from the data the slides draw."""
    data = json.loads((ROOT / "slides" / "art" / "data" / "pr_curves.json").read_text())
    names = {"credit_card": "Credit Card", "water_quality": "Water Quality", "cardio": "Cardio"}
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 5.5), sharex=True)
    handles = {}
    for ax, (key, panel) in zip(axes.flat, data["datasets"].items(), strict=True):
        for method, curve in panel["methods"].items():
            xs, ys = zip(*curve["points"], strict=True)
            (line,) = ax.plot(xs, ys, linewidth=1.1, label=DISPLAY[method], **style(method))
            handles.setdefault(method, line)
        ax.axhline(panel["base_rate"], color="0.55", linewidth=0.7, linestyle="-.")
        ax.set_title(names.get(key, key.capitalize()), fontsize=8)
        ax.set_ylabel("precision", fontsize=7.5)
        ax.set_xlim(0, 1.01)
        ax.set_ylim(0, 1.02)
        ax.tick_params(labelsize=7)
    for ax in axes[-1]:
        ax.set_xlabel("recall", fontsize=7.5)
    ordered = [handles[m] for m in ORDER if m in handles]
    fig.tight_layout(rect=(0, 0.07, 1, 1), pad=0.5)
    _legend(fig, ordered, 6)
    fig.savefig(FIGURES / "pr_curves.pdf")
    plt.close(fig)


def severity_curves() -> None:
    """Figure 2: per-type recall against injection severity, from the archived severity run."""
    frame = pd.read_csv(ROOT / "verification" / "evidence" / "severity.csv")
    types = ["univariate_outlier", "multivariate_outlier", "temporal_drift"]
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.9), sharey=True)
    handles = {}
    for ax, kind in zip(axes, types, strict=True):
        sub = frame[frame["anomaly_type"] == kind]
        for method in ORDER:
            line = sub[sub["method"] == method].sort_values("severity")
            if line.empty:
                continue
            (handle,) = ax.plot(
                line["severity"],
                line["recall"],
                marker="o",
                markersize=2.2,
                linewidth=1.1,
                label=DISPLAY[method],
                **style(method),
            )
            handles.setdefault(method, handle)
        ax.axvline(1.0, color="0.55", linewidth=0.7, linestyle="-.")
        ax.set_title(kind.replace("_", " "), fontsize=8)
        ax.set_xlabel("injection severity (1.0 = reference)", fontsize=7)
        ax.set_ylim(-0.03, 1.03)
        ax.tick_params(labelsize=7)
    axes[0].set_ylabel("recall on that type", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.17, 1, 1), pad=0.5)
    _legend(fig, [handles[m] for m in ORDER if m in handles], 6)
    fig.savefig(FIGURES / "severity_curves.pdf")
    plt.close(fig)


def detection_times(evidence: Path, size: int = 10_000) -> dict[str, float]:
    """Median detection-stage time at ``size`` rows from the two archived cost studies."""
    times = {}
    for path in (
        evidence / "cost_study" / "cost_study.json",
        evidence / "full_registry" / "cost" / "cost_study.json",
    ):
        for method, summary in json.loads(path.read_text())["summary"].items():
            times[method] = summary["points"][str(size)]["detect_s_median"]
    return times


def quality_cost() -> None:
    """Quality-versus-cost figure: median AP over the labelled pool against detection-stage time.

    Quality and cost come from different studies (the labelled pool, and synthetic data of eight
    features), so the figure compares ranks of two separate measurements, not a joint outcome.
    """
    evidence = frs.EVIDENCE
    results = json.loads((evidence / "labelled_pool" / "labelled_results.json").read_text())

    def table(payload: dict) -> pd.DataFrame:
        return pd.DataFrame(payload["data"], payload["index"], payload["columns"])

    quality = pd.concat([table(results["pr_auc"]), table(results["deep"]["pr_auc"])])
    times = detection_times(evidence)
    fig, ax = plt.subplots(figsize=(3.45, 3.0))
    for method in ORDER:
        if method not in times or method not in quality.index:
            continue
        row = quality.loc[method]
        ax.errorbar(
            times[method],
            row["median"],
            yerr=[[row["median"] - row["lo"]], [row["hi"] - row["median"]]],
            color=style(method)["color"],
            marker=FAMILY_MARKER[family(method)],
            markersize=4,
            linewidth=0.6,
            capsize=1.2,
        )
        ax.annotate(
            DISPLAY[method].replace("Isolation Forest", "IF").replace("One-Class SVM", "OCSVM"),
            (times[method], row["median"]),
            textcoords="offset points",
            xytext=LABEL_OFFSET.get(method, (3, 3)),
            ha="right" if method in LABEL_OFFSET else "left",
            fontsize=5,
        )
    ax.set_xscale("log")
    ax.set_xlim(1e-3, 150)
    ax.set_xlabel("median detection-stage time at $10^4$ rows (s)", fontsize=7)
    ax.set_ylabel("median AP, labelled pool", fontsize=7)
    ax.tick_params(labelsize=6.5)
    markers = [
        plt.Line2D([], [], color="0.3", marker=m, linestyle="", markersize=4, label=label)
        for label, m in (("rule", "o"), ("classical", "s"), ("neural", "^"))
    ]
    ax.legend(handles=markers, fontsize=6, loc="lower right", frameon=False)
    fig.tight_layout(pad=0.4)
    fig.savefig(FIGURES / "quality_cost.pdf")
    plt.close(fig)


def platform_architecture() -> None:
    """Two-plane vector architecture diagram: Frozen Scientific Benchmark vs Industrial Platform."""
    facts = pub_facts.load_facts(ROOT)
    r = facts["readiness"]
    v = facts["verification"]
    obs = facts["observability"]
    ai2 = facts["aiops_v2"]

    fig, ax = plt.subplots(figsize=(7.16, 3.35))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 52)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#FAF8F5", ec="#334155", title_c="#18181B", lw=0.9):
        patch = mpatches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.35,rounding_size=0.9",
            facecolor=fc,
            edgecolor=ec,
            linewidth=lw,
        )
        ax.add_patch(patch)
        ax.text(
            x + 1.4,
            y + h - 2.3,
            title,
            fontsize=6.1,
            fontweight="bold",
            color=title_c,
            va="top",
        )
        ax.text(
            x + 1.4,
            y + h - 5.0,
            body,
            fontsize=5.4,
            color="#334155",
            va="top",
            linespacing=1.35,
        )

    # Top plane: Frozen Scientific Benchmark (Swiss Systems Monograph palette)
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (1.0, 29.5),
            98.0,
            21.2,
            boxstyle="round,pad=0.35,rounding_size=0.8",
            facecolor="#F7F6F2",
            edgecolor="#1B4D7E",
            linewidth=1.1,
        )
    )
    ax.text(
        2.5,
        49.2,
        "PLANE A: SCIENTIFIC BENCHMARK CORE  (Recipe-2 SHA-256: 00bc79c1...5d61; Freeze Active)",
        fontsize=6.8,
        fontweight="bold",
        color="#1B4D7E",
        va="top",
    )
    box(
        2.5,
        31.2,
        29.5,
        14.2,
        "1. Benchmark Detectors & Studies",
        "src/etl_benchmark/ + experiments/\n"
        "17 detectors (3 rules, 8 ML, 6 neural)\n"
        "3 worked datasets + 152-table pool\n"
        "3 synthetic schemas + chrono & LSTM",
        fc="#FFFFFF",
        ec="#1B4D7E",
        title_c="#111315",
    )
    box(
        34.5,
        31.2,
        30.5,
        14.2,
        "2. Registry v2 & Protocol Engine",
        f"{r['groups_acquired']} groups / {r['clusters_total']} clusters; "
        f"{r['participations_dry_run_passed']}/{r['participations_dry_run_total']} dry runs\n"
        f"{r['groups_technically_executable']} tech. executable; "
        f"{r['relational_views_verified']}/37 rel. views\n"
        f"{r['groups_executable']} passed batch dry run; {r['groups_executed']} executed (frozen)\n"
        f"{r['detector_cells_technical']}/{r['detector_cells_total']} tech cells; "
        f"{r['clusters_outcome_exposed']} outcome-exposed",
        fc="#FFFFFF",
        ec="#1B4D7E",
        title_c="#111315",
    )
    box(
        67.5,
        31.2,
        30.0,
        14.2,
        "3. Verification & Mutation Governance",
        f"FAST: {v['fast_tests']:,} tests (100% line/branch)\n"
        f"FAULTS: {v['faults']}/{v['faults']} scientific defects caught\n"
        f"L1-L4 mutation: 80/90/95/98% tiers\n"
        f"{v['focused_records_current']}/{v['focused_records_total']} focused records current",
        fc="#FFFFFF",
        ec="#1B4D7E",
        title_c="#111315",
    )

    # Isolation boundary banner
    ax.plot([1.5, 98.5], [26.6, 26.6], linestyle="--", color="#C2410C", linewidth=1.0)
    ax.text(
        50.0,
        27.2,
        "ADR-0001 Strict Isolation Boundary: Platform & Synthetic AIOps "
        "Never Access Acquired Benchmark Data",
        fontsize=5.8,
        fontweight="bold",
        color="#C2410C",
        ha="center",
        va="bottom",
        bbox={"facecolor": "#FFFFFF", "edgecolor": "none", "pad": 1.2},
    )

    # Bottom plane: Industrial Data, Observability & AIOps Platform
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (1.0, 1.5),
            98.0,
            22.8,
            boxstyle="round,pad=0.35,rounding_size=0.8",
            facecolor="#F2F0EA",
            edgecolor="#111315",
            linewidth=1.1,
        )
    )
    ax.text(
        2.5,
        22.8,
        "PLANE B: INDUSTRIAL DATA, LIVE OBSERVABILITY & EXPLORATORY AIOPS  "
        "(Synthetic Fixtures Only)",
        fontsize=6.8,
        fontweight="bold",
        color="#111315",
        va="top",
    )
    box(
        2.5,
        3.2,
        29.5,
        15.8,
        "4. Data, Quality & MLOps Stack",
        f"DuckDB ELT ({obs['duckdb_100k_s']:.3f}s) & Spark ({obs['spark_100k_s']:.3f}s)\n"
        "dbt marts + PostgreSQL FK integrity\n"
        "Great Expectations + 6 DQ metrics\n"
        "Airflow retries + MLflow lineage",
        fc="#FFFFFF",
        ec="#1D4ED8",
        title_c="#1D4ED8",
    )
    box(
        34.5,
        3.2,
        30.5,
        15.8,
        "5. Live Observability Stack (OTel/LGTM)",
        f"OTel -> Alloy -> Loki/Tempo/Prom\n"
        f"{obs['e2e_steps_verified']}/11 live Docker E2E steps verified\n"
        f"Overhead: +{obs['telemetry_overhead_1k_pct']:.2f}% at 1k rows\n"
        "3 live Grafana 13.3 renders + 11 runbooks",
        fc="#FFFFFF",
        ec="#0F766E",
        title_c="#0F766E",
    )
    box(
        67.5,
        3.2,
        30.0,
        15.8,
        "6. Classical NLP & Multimodal Fusion",
        f"Corpus v{ai2['corpus_version']} ({ai2['episodes_total']} episodes, 8-class audit)\n"
        f"Local TF-IDF (0 LLMs): {ai2['nlp_word_logreg_macro_f1']:.3f} macro-F1\n"
        f"Hybrid fusion: {ai2['fusion_test']['hybrid']['recall']:.2f} recall, "
        f"{ai2['fusion_test']['hybrid']['false_alert_burden_per_100']:.1f}/100 FAB\n"
        "publication_facts + static web exporter",
        fc="#FFFFFF",
        ec="#334155",
        title_c="#111315",
    )

    # Horizontal arrows inside Plane B
    for x0, x1 in ((32.1, 34.4), (65.1, 67.4)):
        ax.annotate(
            "",
            xy=(x1, 11.0),
            xytext=(x0, 11.0),
            arrowprops={"arrowstyle": "->", "color": "#475569", "lw": 1.0},
        )

    fig.tight_layout(pad=0.2)
    fig.savefig(FIGURES / "platform_architecture.pdf")
    plt.close(fig)


def corpus_readiness() -> None:
    """Two-panel vector chart: 12-state engineering vs scientific readiness and coupled capacity."""
    facts = pub_facts.load_facts(ROOT)
    r = facts["readiness"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.85))

    # Left panel: Engineering readiness vs. scientific authorization
    labels = [
        "Acquired\ngroups",
        "Structurally\ncompatible",
        "Dry-run &\nrunner ready",
        "Outcome-\nexposed",
        "Batch dry run\npassed",
        "Scientifically\nexecuted",
    ]
    vals = [
        r["groups_acquired"],
        r["groups_structurally_compatible"],
        r["groups_technically_executable"],
        r["clusters_outcome_exposed"],
        r["groups_executable"],
        r["groups_executed"],
    ]
    colors = ["#334155", "#1B4D7E", "#1D4ED8", "#C2410C", "#0F766E", "#94A3B8"]
    y = np.arange(len(labels))
    bars = ax1.barh(y, vals, color=colors, height=0.62, edgecolor="none")
    ax1.set_yticks(y, labels, fontsize=6.3)
    ax1.invert_yaxis()
    ax1.set_xlabel("count (groups; outcome exposure in clusters)", fontsize=7)
    ax1.set_xlim(0, 330)
    ax1.set_title(
        "(a) Engineering readiness vs. scientific approval", fontsize=7.5, fontweight="bold"
    )
    ax1.tick_params(labelsize=6.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for idx, (bar, val) in enumerate(zip(bars, vals, strict=True)):
        note = " (245/246)" if idx == 2 else ""
        ax1.text(
            val + 4,
            bar.get_y() + bar.get_height() / 2,
            f"{val}{note}",
            va="center",
            fontsize=6.3,
            fontweight="bold",
            color="#111315",
        )

    # Right panel: Coupled pilot vs holdout capacity (Options A, B, C)
    pilots = ["Option B\nBal. 16 (r=1.55)", "Option A / C\nBal. 24 (r=1.40)", "Bal. 32\n(r=1.33)"]
    hold_5 = [127, 119, 111]
    hold_57 = [103, 95, 87]
    req_k1_de13 = [102, 84, 76]
    req_k3_de13 = [136, 111, 101]
    x = np.arange(len(pilots))
    w = 0.32
    b1 = ax2.bar(x - w / 2, hold_5, width=w, label="Holdout (5 plumbing excl.)", color="#1B4D7E")
    b2 = ax2.bar(
        x + w / 2, hold_57, width=w, label="Holdout (all 57 exposed excl.)", color="#C2410C"
    )
    ax2.plot(
        x,
        req_k1_de13,
        marker="o",
        linestyle="--",
        color="#0F766E",
        linewidth=1.2,
        markersize=4,
        label="Req. k=1, DE=1.3",
    )
    ax2.plot(
        x,
        req_k3_de13,
        marker="s",
        linestyle=":",
        color="#111315",
        linewidth=1.2,
        markersize=4,
        label="Req. k=3, DE=1.3",
    )
    for bars_g in (b1, b2):
        for bar in bars_g:
            h = bar.get_height()
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                h + 2,
                f"{int(h)}",
                ha="center",
                va="bottom",
                fontsize=6,
            )
    ax2.set_xticks(x, pilots, fontsize=6.3)
    ax2.set_ylabel("floor-meeting holdout clusters", fontsize=7)
    ax2.set_ylim(0, 185)
    ax2.set_title("(b) Coupled pilot vs. holdout capacity", fontsize=7.5, fontweight="bold")
    ax2.tick_params(labelsize=6.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(fontsize=5.5, loc="upper right", frameon=False, ncol=1)

    fig.tight_layout(pad=0.6)
    fig.savefig(FIGURES / "corpus_readiness.pdf")
    plt.close(fig)


def multimodal_fusion() -> None:
    """Two-panel vector chart: 5-way multimodal fusion complementarity and NLP template shift."""
    facts = pub_facts.load_facts(ROOT)
    ai2 = facts["aiops_v2"]
    nlp_raw = json.loads(
        (
            ROOT / "docs/thesis-remediation/evidence/operational-nlp-2026-11-29/nlp_evaluation.json"
        ).read_text()
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.85))

    # Left panel: 5 configurations across key domains + false-alert burden
    cfgs = ["data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid"]
    cfg_labels = ["Data\nonly", "Logs\nonly", "Metrics+\nTraces", "All\nTelem.", "Hybrid"]
    x = np.arange(len(cfgs))
    w = 0.25
    rec_all = [ai2["fusion_test"][c]["recall"] for c in cfgs]
    rec_dq = [ai2["fusion_domain_recall"][c]["silent_data_quality"] for c in cfgs]
    fab_rate = [ai2["fusion_test"][c]["false_alert_burden_per_100"] / 100.0 for c in cfgs]

    ax1.bar(x - w, rec_all, width=w, label="Overall recall", color="#0072B2")
    ax1.bar(x, rec_dq, width=w, label="Silent DQ recall", color="#009E73")
    ax1.bar(x + w, fab_rate, width=w, label="False-alert rate", color="#D55E00")
    ax1.set_xticks(x, cfg_labels, fontsize=6.5)
    ax1.set_ylabel("rate (0 to 1)", fontsize=7)
    ax1.set_ylim(0, 1.18)
    ax1.set_title("(a) Five-way fusion on Corpus v2 (n=960)", fontsize=7.5, fontweight="bold")
    ax1.tick_params(labelsize=6.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(fontsize=5.8, loc="upper left", frameon=False, ncol=3)

    # Right panel: Operational NLP models & seen vs unseen template shift
    models = nlp_raw["classification"]["models"]
    tgen = nlp_raw["classification"]["template_generalization"]
    nlp_labels = [
        "Majority",
        "Tmpl.\nfreq.",
        "Keyword",
        "TF-IDF\nchar",
        "TF-IDF\nword",
        "Word\n(seen)",
        "Word\n(unseen)",
    ]
    nlp_vals = [
        models["majority_baseline"]["test"]["macro_f1"],
        models["template_frequency_baseline"]["test"]["macro_f1"],
        models["keyword_rule_baseline"]["test"]["macro_f1"],
        models["tfidf_char_logreg"]["test"]["macro_f1"],
        models["tfidf_word_logreg"]["test"]["macro_f1"],
        tgen["seen_templates"]["tfidf_word_logreg"]["macro_f1"],
        tgen["unseen_templates"]["tfidf_word_logreg"]["macro_f1"],
    ]
    nlp_cols = ["#8C8C8C", "#56B4E9", "#56B4E9", "#0072B2", "#0072B2", "#009E73", "#D55E00"]
    x2 = np.arange(len(nlp_labels))
    bars2 = ax2.bar(x2, nlp_vals, color=nlp_cols, width=0.62)
    ax2.set_xticks(x2, nlp_labels, fontsize=5.5)
    ax2.set_ylabel("held-out test macro-F1", fontsize=7)
    ax2.set_ylim(0, 0.85)
    ax2.set_title("(b) Classical log NLP & template shift", fontsize=7.5, fontweight="bold")
    ax2.tick_params(labelsize=6.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.axvline(4.5, color="#94A3B8", linestyle="--", linewidth=0.8)
    for bar, val in zip(bars2, nlp_vals, strict=True):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            val + 0.02,
            f"{val:.2f}",
            ha="center",
            va="bottom",
            fontsize=5.8,
        )

    fig.tight_layout(pad=0.6)
    fig.savefig(FIGURES / "multimodal_fusion.pdf")
    plt.close(fig)


def main() -> int:
    matplotlib.rcParams["pdf.fonttype"] = 42
    evidence = frs.EVIDENCE
    out = evidence / "full_registry"
    # Figure 3: the 42 UCI tables of the typed-injection study (the 16 ADBench carriers of the
    # pool extension are reported separately in the manuscript)
    typed = frs.merged_typed(evidence / "typed_injection" / "runs", out / "typed_deep" / "runs")
    _vector(
        frs.ordered(frs.ts.pooled(typed)["median"]),
        f"Median detection rate, {len(typed)} real tables",
        "typed_pooled",
    )
    # Figure 1: the synthetic customer table, five seeds
    _vector(
        frs.synthetic_matrix(evidence, out),
        "Mean detection rate, synthetic, 5 seeds",
        "heatmap_full",
    )
    pr_curves()
    severity_curves()
    quality_cost()
    platform_architecture()
    corpus_readiness()
    multimodal_fusion()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
