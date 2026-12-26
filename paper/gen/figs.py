"""Vector figures (PDF) of the manuscript, drawn from evidence by script.

Style: Ledger direction : ink, one oxblood accent per figure, hairline rules, hatch for
pending or sealed, direct labels, no gradients. Run after facts.py:  python gen/figs.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from common import ACCENT, BUILD, EVID, FIGS, HAIR, INK, MUTED, NAMES  # noqa: E402

for f in Path("/opt/homebrew/Cellar/texlive").glob("*/share/texmf-dist/fonts/opentype/public/tex-gyre/texgyreheros-*.otf"):
    fm.fontManager.addfont(str(f))
plt.rcParams.update({
    "font.family": "TeX Gyre Heros", "font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "axes.edgecolor": INK, "axes.linewidth": 0.5, "xtick.color": INK,
    "ytick.color": INK, "text.color": INK, "axes.labelcolor": INK, "pdf.fonttype": 3,
    "hatch.linewidth": 0.4, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False, "axes.spines.right": False,
})
FACT = json.loads((BUILD / "facts.json").read_text())
RAMP = LinearSegmentedColormap.from_list("ink", ["#ffffff", "#d9d6cb", "#8f8d84", "#34332f"])
FAMS = [3, 11]  # row index where a new family begins (rule | classical | neural)


def save(fig, name):
    fig.savefig(FIGS / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def heat(ax, frame, title, cbar=False, mark_best=True):
    ax.imshow(frame.to_numpy(float), cmap=RAMP, vmin=0, vmax=1, aspect="auto")
    cols = {"missing_value": "missing", "duplicate": "duplicate", "univariate_outlier": "univar.",
            "multivariate_outlier": "multivar.", "temporal_drift": "drift", "invalid_format": "format"}
    ax.set_xticks(range(frame.shape[1]), [cols[c] for c in frame.columns], rotation=40, ha="right")
    ax.set_yticks(range(frame.shape[0]), [NAMES.get(i, i) for i in frame.index])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    for i in range(frame.shape[0]):
        for j in range(frame.shape[1]):
            v = frame.iloc[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if v > 0.55 else INK)
    for r in FAMS:
        ax.axhline(r - 0.5, color="white", lw=1.6)
    if mark_best:
        for j in range(frame.shape[1]):
            col = frame.iloc[:, j]
            for i in np.flatnonzero(col.to_numpy() >= col.max() - 0.005):
                ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, fill=False, ec=ACCENT, lw=1.1))
    ax.set_title(title, loc="left", fontsize=7.5, fontweight="bold")


def fig_heat():
    syn = pd.DataFrame(FACT["syn"])
    typ = pd.DataFrame(FACT["typed_med"])
    order = [d for d in NAMES]
    tcols = ["missing_value", "duplicate", "univariate_outlier", "multivariate_outlier", "temporal_drift", "invalid_format"]
    syn, typ = syn.loc[order, tcols], typ.loc[order, tcols]
    fig, axes = plt.subplots(1, 2, figsize=(7.16, 3.05), sharey=True)
    heat(axes[0], syn, "(a) Synthetic customers: mean recall, 5 seeds")
    heat(axes[1], typ, f"(b) {FACT['nTyped']} real tables, typed injection: median recall")
    axes[1].tick_params(labelleft=False)
    fig.subplots_adjust(wspace=0.04)
    save(fig, "heat")


def fig_severity():
    df = pd.read_csv(EVID / "severity.csv")
    types = [("univariate_outlier", "univariate outliers"), ("multivariate_outlier", "multivariate outliers"),
             ("temporal_drift", "temporal drift")]
    hl = {"isolation_forest": (INK, "-", "Isolation Forest"), "iqr": (ACCENT, "-", "IQR"),
          "lof": (INK, (0, (3, 1.5)), "LOF"), "ocsvm": (INK, (0, (1, 1.2)), "One-Class SVM")}
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.0), sharey=True)
    for ax, (t, label) in zip(axes, types):
        sub = df[df.anomaly_type == t]
        for m, g in sub.groupby("method"):
            g = g.sort_values("severity")
            if m in hl:
                continue
            ax.plot(g.severity, g.recall, color="#b9b6aa", lw=0.6, zorder=1)
        for m, (c, ls, lab) in hl.items():
            g = sub[sub.method == m].sort_values("severity")
            ax.plot(g.severity, g.recall, color=c, ls=ls, lw=1.1, zorder=3)
        ax.axvline(1.0, color=HAIR, lw=0.6, zorder=0)
        ax.set_xscale("log", base=2)
        ax.set_xticks([0.5, 1, 2, 4], ["0.5", "1", "2", "4"])
        ax.set_xlim(0.5, 5.2)
        ax.set_title(label, loc="left", fontsize=7.5, fontweight="bold")
        ax.set_xlabel("injection severity (1 = reference)")
        ax.set_ylim(-0.03, 1.05)
    axes[0].set_ylabel("recall on that type")
    # direct labels in the multivariate panel
    ax = axes[1]
    ends = {"isolation_forest": ("Isolation Forest", 0.0), "iqr": ("IQR", 0.0), "ocsvm": ("One-Class SVM", -0.07)}
    for m, (lab, dy) in ends.items():
        g = df[(df.anomaly_type == "multivariate_outlier") & (df.method == m)].sort_values("severity")
        ax.text(1.0, g.recall.iloc[-1] + dy, lab, fontsize=7, color=hl[m][0], va="center", ha="left",
                transform=ax.get_yaxis_transform()) if False else None
    ax = axes[2]
    ax.text(0.99, 0.04, "grey: the other nine classical\ndetectors and rules", transform=ax.transAxes,
            fontsize=7, ha="right", va="bottom", color=MUTED)
    ax = axes[0]
    ax.text(0.99, 0.30, "ink: Isolation Forest, LOF (dashed),\nOne-Class SVM (dotted); oxblood: IQR",
            transform=ax.transAxes, fontsize=7, ha="right", va="bottom", color=MUTED)
    fig.subplots_adjust(wspace=0.08)
    save(fig, "severity")


def fig_corpus():
    bc = FACT["bycat"]
    cats = list(bc)
    names = {"C1": "C1 flat tables", "C2a": "C2a mixed, categorical", "C2b": "C2b transactional",
             "C3": "C3 time series", "C4": "C4 event sequences", "C5": "C5 relational", "C6": "C6 nested documents"}
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    y = np.arange(len(cats))[::-1]
    for yi, c in zip(y, cats):
        g, e = bc[c]["groups"], bc[c]["exec"]
        ax.barh(yi, g, height=0.52, color="#e9e6dc", ec=INK, lw=0.4)
        ax.barh(yi, e, height=0.52, color=INK, ec=INK, lw=0.4)
        ax.text(g + 1.2, yi, f"{g}", va="center", ha="left", fontsize=7)
    ax.set_yticks(y, [names[c] for c in cats])
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 66)
    ax.set_xlabel("provenance groups (participations by category)")
    ax.text(0, 1.20, f"filled: accepted by the temporal-batch path ({FACT['nTBgroups']}); light: all groups",
            transform=ax.transAxes, fontsize=7, color=MUTED, va="bottom")
    ax.text(0, 1.06, f"ledger evaluated stage, exploratory runs excluded: {FACT['nExecuted']} of {FACT['nGroups']}",
            transform=ax.transAxes, fontsize=7, color=ACCENT, fontweight="bold", va="bottom")
    save(fig, "corpus")


def fig_cohorts():
    c = FACT["cohorts"]
    parts = [("strict_confirmatory_holdout", "confirmatory holdout", INK, None, 0),
             ("unit_pilot_candidate", "pilot", "#8f8d84", None, 0),
             ("technical_plumbing_calibration", "plumbing", "#d9d6cb", None, 1),
             ("below_floor_descriptive_or_sensitivity", "below\nfloor", "#ffffff", "", 0),
             ("outcome_exposed_exploratory", "outcome-\nexposed", "#ffffff", "//////", 0)]
    fig, ax = plt.subplots(figsize=(3.5, 1.0))
    x = 0
    total = sum(c[k]["clusters"] for k, *_ in parts)
    for k, lab, col, hatch, row in parts:
        n = c[k]["clusters"]
        ax.barh(0, n, left=x, height=0.5, color=col, ec=INK, lw=0.5, hatch=hatch or None)
        if row:
            ax.plot([x + n / 2] * 2, [0.27, 0.62], color=MUTED, lw=0.4)
            ax.text(x + n / 2, 0.66, f"{lab}, {n}", ha="center", va="bottom", fontsize=7, color=MUTED)
        else:
            ax.text(x + n / 2, 0.40, f"{n}", ha="center", va="bottom", fontsize=7)
            ax.text(x + n / 2, -0.36, lab, ha="center", va="top", fontsize=7, color=MUTED, linespacing=1.1)
        x += n
    ax.set_xlim(0, total); ax.set_ylim(-0.95, 1.2)
    ax.axis("off")
    save(fig, "cohorts")


def fig_pending():
    protos = [("P-TAB", "row", "proPTABG"), ("P-TS", "time window", "proPTSG"),
              ("P-SEQ", "event sequence", "proPSEQG"), ("P-REL", "relationship", "proPRELG"),
              ("P-NEST", "nested path", "proPNESTG"), ("TB", "temporal batch", None)]
    bp = FACT["byproto"]
    fig, axes = plt.subplots(2, 3, figsize=(7.16, 3.0), sharex=True, sharey=True)
    for ax, (p, unit, _) in zip(axes.flat, protos):
        n = bp.get(p, FACT["nTBgroups"])
        ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, hatch="//////", ec="#bdb9ac", lw=0))
        ax.text(0.5, 0.5, "pending", ha="center", va="center", fontsize=8, color=MUTED,
                bbox=dict(fc="white", ec="none", pad=1.5))
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.set_xticks([0, 0.01, 0.05, 1][:0] or [0, 0.5, 1], ["0", "", "budget"] if False else ["0", "", "1"])
        ax.set_title(f"{p}: {unit}", loc="left", fontsize=7.5, fontweight="bold")
        ax.text(0.5, 0.36, f"0 of {n} groups in the ledger executed stage", ha="center", va="center", fontsize=7, color=ACCENT,
                bbox=dict(fc="white", ec="none", pad=1.5))
    for ax in axes[-1]:
        ax.set_xlabel("alert volume (share of units)")
    for ax in axes[:, 0]:
        ax.set_ylabel("recall")
    fig.subplots_adjust(hspace=0.45, wspace=0.12)
    save(fig, "pending")


def fig_costq():
    cost = []
    for p in (EVID / "cost_study" / "cost_study.json", EVID / "full_registry" / "cost" / "cost_study.json"):
        cost.append(json.loads(p.read_text())["summary"])
    times = {m: s["points"]["10000"]["detect_s_median"] for c in cost for m, s in c.items()}
    ap = pd.DataFrame(FACT["pool_ap"])
    mk = {"rule": "o", "classical": "s", "neural": "^"}
    fam = {k: ("rule" if i < 3 else "classical" if i < 11 else "neural") for i, k in enumerate(NAMES)}
    fig, ax = plt.subplots(figsize=(3.5, 2.55))
    short = {"isolation_forest": "IF", "ocsvm": "OCSVM", "great_expectations": "GE", "deep_svdd": "DSVDD"}
    top = round(ap["median"].max(), 3)
    pts = {}
    for m in NAMES:
        if m not in times or m not in ap.index:
            continue
        r = ap.loc[m]
        col = ACCENT if round(r["median"], 3) >= top else INK
        ax.plot([times[m]] * 2, [r["lo"], r["hi"]], color=col, lw=0.5)
        ax.plot(times[m], r["median"], marker=mk[fam[m]], ms=3.6, color=col,
                mfc=col if fam[m] != "rule" else "white", mew=0.7, ls="")
        pts[m] = (times[m], r["median"])
    ax.set_xscale("log"); ax.set_xlim(1.5e-3, 300); ax.set_ylim(0.10, 0.37)
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    placed = []
    cands = [(4, 3, "left"), (4, -9, "left"), (-4, 3, "right"), (-4, -9, "right"), (4, 10, "left"), (-4, 10, "right"),
             (4, -17, "left"), (-4, -17, "right"), (4, 17, "left")]
    order = sorted(pts, key=lambda k: -pts[k][1])
    for m in order:
        for dx, dy, ha in cands:
            t = ax.annotate(short.get(m, NAMES[m]), pts[m], xytext=(dx, dy), textcoords="offset points",
                            fontsize=7, ha=ha)
            bb = t.get_window_extent(rend).expanded(1.02, 1.1)
            hit = any(bb.overlaps(o) for o in placed)
            pbb = [ax.transData.transform(p) for p in pts.values()]
            hit = hit or any(bb.x0 - 2 < x < bb.x1 + 2 and bb.y0 - 2 < y < bb.y1 + 2 and (x, y) != tuple(ax.transData.transform(pts[m])) for x, y in pbb)
            if not hit:
                placed.append(bb)
                break
            t.remove()
        else:
            t = ax.annotate(short.get(m, NAMES[m]), pts[m], xytext=cands[0][:2], textcoords="offset points", fontsize=7)
            placed.append(t.get_window_extent(rend))
    ax.set_xlabel("detection-stage time at 10$^4$ rows (s, synthetic)")
    ax.set_ylabel("median AP, labelled problems")
    ax.text(0.02, 0.97, "circle: rule; square: classical; triangle: neural\noxblood: the two highest medians",
            transform=ax.transAxes, fontsize=7, color=MUTED, va="top")
    save(fig, "costq")


def fig_batch():
    sm = json.loads((BUILD / "batch_summary.json").read_text())
    tbl = sm["median_recall_at_budget"]
    mechs = ["partial_load", "duplicate_load", "stale_batch", "null_spike", "schema_drop", "unit_change",
             "distribution_shift", "silent_corruption"]
    def mean(d, m): return float(np.mean(list(tbl[d][m].values())))
    learned = ["isolation_forest", "ecod", "copod", "hbos", "pca", "knn", "lof"]
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(3.5, 4.1), gridspec_kw={"height_ratios": [2.5, 1], "hspace": 0.55})
    y = np.arange(len(mechs))[::-1]
    for yi, m in zip(y, mechs):
        rule, best, rnd = mean("constraint_rules", m), max(mean(d, m) for d in learned), mean("random", m)
        ax.plot([min(rule, best), max(rule, best)], [yi, yi], color=HAIR, lw=2.2, zorder=1)
        ax.plot(rnd, yi, marker="|", color=MUTED, ms=6, mew=0.8, ls="", zorder=2)
        ax.plot(rule, yi, marker="o", color=INK, ms=4.2, ls="", zorder=3)
        ax.plot(best, yi, marker="D", color=ACCENT, ms=3.6, ls="", zorder=3)
    ax.set_yticks(y, [m.replace("_", " ") for m in mechs]); ax.tick_params(axis="y", length=0)
    ax.set_xlim(-0.03, 1.05); ax.set_xlabel("median recall, mean of three severities")
    ax.plot([], [], "o", color=INK, ms=4, label="constraint rules")
    ax.plot([], [], "D", color=ACCENT, ms=3.6, label="highest of 7 learned medians")
    ax.plot([], [], "|", color=MUTED, ms=6, label="random")
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.02), ncol=3, fontsize=6.5, frameon=False,
              handletextpad=0.2, columnspacing=0.6)
    ax.set_title("(a)", loc="left", fontsize=7.5, fontweight="bold", x=-0.3)
    rows = [("silent_corruption", "silent, all severities"), ("distribution_shift", "shift, low severity")]
    for i, (m, label) in enumerate(rows):
        for offset, key, mark, col, name in ((0.16, "full", "s", MUTED, "full profile"),
                                             (-0.16, "either", "D", ACCENT, "either profile")):
            v = [g[key] for g in FACT["batch_gaps"][m]]
            ax2.plot(v, [1 - i + offset] * len(v), mark, color=col, ms=3, mfc="none", ls="",
                     label=name if i == 0 else None)
            ax2.plot([np.median(v)] * 2, [1 - i + offset - 0.13, 1 - i + offset + 0.13], color=col, lw=1.6)
    ax2.axvline(0, color=HAIR, lw=0.6, zorder=0); ax2.axvline(0.2, color=INK, lw=0.6, ls=(0, (3, 2)), zorder=0)
    ax2.set_yticks([1, 0], [r[1] for r in rows]); ax2.tick_params(axis="y", length=0); ax2.set_ylim(-0.5, 1.5)
    ax2.set_xlabel("learned minus rules, per dataset (bar: median)")
    ax2.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2, fontsize=6.5, frameon=False, handletextpad=0.2)
    ax2.set_title("(b)", loc="left", fontsize=7.5, fontweight="bold", x=-0.3)
    save(fig, "batch")


def fig_fusion():
    dom = FACT["fusion_dom"] if "fusion_dom" in FACT else None
    pf = json.loads((BUILD / "publication_facts.json").read_text())["aiops_v2"]
    fd, ft = pf["fusion_domain_recall"], pf["fusion_test"]
    cfgs = ["data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid"]
    doms = ["silent_data_quality", "transform_relational", "infra_ops", "complex_multi_stage"]
    dn = ["silent data\nquality", "transform,\nrelational", "infra,\nops", "complex,\nmulti-stage"]
    data = np.array([[fd[c][d] for d in doms] for c in cfgs])
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(7.16, 1.9), gridspec_kw={"width_ratios": [1.65, 1], "wspace": 0.55})
    ax.imshow(data, cmap=RAMP, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(4), dn); ax.set_yticks(range(5), [c.replace("_", " _ ") if False else c for c in cfgs])
    ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    for i in range(5):
        for j in range(4):
            ax.text(j, i, f"{data[i, j]:.2f}", ha="center", va="center", fontsize=7, color="white" if data[i, j] > .55 else INK)
    ax.set_title("(a) recall by fault domain, test split", loc="left", fontsize=7.5, fontweight="bold")
    fab = [ft[c]["false_alert_burden_per_100"] for c in cfgs]
    y = np.arange(5)[::-1]
    ax2.barh(y, fab, height=0.5, color=[ACCENT if c == "hybrid" else INK for c in cfgs])
    for yi, v in zip(y, fab):
        ax2.text(v + 1, yi, f"{v:.1f}", va="center", fontsize=7)
    ax2.set_yticks([]); ax2.set_xlim(0, 75)
    ax2.set_xlabel("false alerts per 100 non-incident runs")
    ax2.set_title("(b) alert burden, test split", loc="left", fontsize=7.5, fontweight="bold")
    save(fig, "fusion")


if __name__ == "__main__":
    for fn in (fig_heat, fig_severity, fig_corpus, fig_cohorts, fig_costq, fig_batch, fig_fusion):
        fn()
        print("ok", fn.__name__)
