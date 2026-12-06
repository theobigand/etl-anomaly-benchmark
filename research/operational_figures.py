"""Figures for the operational performance report (runtime, memory, cost versus detection)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import operational_performance as op
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

PROTOCOLS = ("P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST")
COLORS = {
    "P-TAB": "#0072B2",
    "P-TS": "#E69F00",
    "P-SEQ": "#009E73",
    "P-REL": "#CC79A7",
    "P-NEST": "#D55E00",
}


def _plain_log_axis(ax: Any) -> None:
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    ax.xaxis.set_minor_formatter(
        FuncFormatter(
            lambda v, _: f"{v:g}" if round(v / 10 ** np.floor(np.log10(v))) in (2, 5) else ""
        )
    )


def _distribution_panel(ax: Any, rows: list[dict[str, Any]], field: str, label: str) -> None:
    groups = {
        d: [r[field] for r in rows if r["detector"] == d and r[field] is not None]
        for d in sorted({r["detector"] for r in rows})
    }
    ax.boxplot(list(groups.values()), orientation="horizontal", whis=(5, 95))
    ax.set_yticks(range(1, len(groups) + 1))
    ax.set_yticklabels([f"{d} (n={len(v)})" for d, v in groups.items()])
    _plain_log_axis(ax)
    ax.set_xlabel(label)


def cost_cells(
    rows: list[dict[str, Any]], protocol: str, timeout: float | None = None
) -> dict[str, dict[str, float]]:
    """Median runtime and recall per detector over the completed runs of one protocol.

    With ``timeout``, timed-out runs enter the runtime median at the limit (a lower bound), so a
    detector that hits the limit cannot look cheap; recall stays over completed runs."""
    cells = {}
    for detector in sorted({r["detector"] for r in rows if r["protocol"] == protocol}):
        done = [
            r
            for r in rows
            if r["protocol"] == protocol
            and r["detector"] == detector
            and r["status"] == "completed"
        ]
        if done:
            cells[detector] = {
                "median_seconds": float(
                    np.median(_seconds(rows, protocol, detector, done, timeout))
                ),
                "median_recall": float(np.median([r["recall_at_k"] for r in done])),
            }
    return cells


def _seconds(
    rows: list[dict[str, Any]],
    protocol: str,
    detector: str,
    done: list[dict[str, Any]],
    timeout: float | None,
) -> list[float]:
    late = (
        [
            timeout
            for r in rows
            if r["protocol"] == protocol and r["detector"] == detector and r["status"] == "timeout"
        ]
        if timeout is not None
        else []
    )
    return [r["seconds"] for r in done] + late


def figure_distributions(rows: list[dict[str, Any]], timeout: float) -> Figure:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    _distribution_panel(axes[0], rows, "seconds", "Run time per completed run (s, log scale)")
    axes[0].axvline(timeout, color="#555555", linestyle="--")
    _distribution_panel(axes[1], rows, "peak_rss_mb", "Peak resident memory (MB, log scale)")
    fig.suptitle(
        "Completed runs only; box = IQR, whiskers = 5th-95th percentile. "
        "Timeouts are excluded here and reported separately.",
        fontsize=9,
    )
    fig.tight_layout()
    return fig


def figure_cost_detection(rows: list[dict[str, Any]], timeout: float = 900.0) -> Figure:
    fig, axes = plt.subplots(1, len(PROTOCOLS), figsize=(15, 3.6), sharey=True)
    for index, protocol in enumerate(PROTOCOLS):
        ax = axes[index]
        cells = cost_cells(rows, protocol, timeout)
        front = set(op.pareto_front(cells))
        for name, cell in cells.items():
            ax.scatter(
                cell["median_seconds"],
                cell["median_recall"],
                color=COLORS[protocol],
                edgecolor="black" if name in front else "none",
                linewidth=1.4,
            )
            ax.annotate(
                name,
                (cell["median_seconds"], cell["median_recall"]),
                fontsize=7,
                xytext=(3, 3),
                textcoords="offset points",
            )
        _plain_log_axis(ax)
        ax.set_title(protocol, fontsize=10)
        ax.set_xlabel("Median run time (s)")
    axes[0].set_ylabel("Median recall@k")
    fig.suptitle(
        "Detection quality versus cost per protocol; black outline = Pareto-efficient "
        "(cheaper and not less accurate). Medians over pooled runs; timed-out runs enter the "
        "runtime at the limit (lower bound); exploratory.",
        fontsize=9,
    )
    fig.tight_layout()
    return fig


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", action="append", required=True, metavar="NAME=DIR")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=900.0)
    args = parser.parse_args(argv)
    rows = []
    for spec in args.study:
        name, _, directory = spec.partition("=")
        rows += op.load_study(Path(directory), name)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, fig in (
        ("runtime_memory_by_detector.png", figure_distributions(rows, args.timeout)),
        ("cost_versus_detection.png", figure_cost_detection(rows, args.timeout)),
    ):
        fig.savefig(args.output_dir / name, dpi=200)
        plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
