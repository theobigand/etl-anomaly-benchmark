import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(sys.argv[1])
out = Path(sys.argv[2])
REPORT = (
    "verification/evidence/exploratory-e3-new-clusters-2026-12-05/analysis/"
    "extension_report_e3_2026-12-05.json"
)
rep = json.loads((root / REPORT).read_text())
arms = [k for k in rep["arms"] if k.startswith("P-TAB")]
print(list(rep["arms"]["P-TAB|scale|3.0|pooled"]["new"]["analysis"]))


def label(k):
    _, op, sev, _ = k.split("|")
    if op == "registered":
        return "registered"
    return f"scale x{float(sev):g}" if op == "scale" else f"shift {float(sev):g} SD"


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
for i, k in enumerate(arms):
    for off, key, colour, name in (
        (-0.12, "old", "#0072B2", "First study (21 to 22 clusters)"),
        (0.12, "new", "#D55E00", "Repetition (14 clusters)"),
    ):
        a = rep["arms"][k][key]["analysis"]
        lo, hi = a["bootstrap_ci95"]
        ax.errorbar(
            a["mean"],
            i + off,
            xerr=[[a["mean"] - lo], [hi - a["mean"]]],
            fmt="o",
            color=colour,
            capsize=3,
            label=name if i == 0 else None,
        )
ax.axvline(0, color="#555555", lw=0.8)
ax.set_yticks(range(len(arms)), [label(k) for k in arms])
ax.invert_yaxis()
ax.set_xlabel("Rule minus ML recall at the 1 percent budget (cluster mean, 95% bootstrap interval)")
ax.legend(frameon=False, loc="lower right")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out.with_suffix(".png"))
fig.savefig(out.with_suffix(".svg"))
print("ok")
