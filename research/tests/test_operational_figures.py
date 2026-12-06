"""Operational figures: panel structure, labels, scales, Pareto outline and saved files."""

from __future__ import annotations

import struct

import matplotlib.pyplot as plt
import operational_figures as of
import pytest
from matplotlib.colors import to_rgba


def _row(protocol, detector, seconds, rss, recall, status="completed"):
    done = status == "completed"
    return {
        "study": "s",
        "digest": f"{protocol}-{detector}-{seconds}",
        "status": status,
        "protocol": protocol,
        "detector": detector,
        "seconds": seconds if done else None,
        "peak_rss_mb": rss if done else None,
        "recall_at_k": recall if done else None,
    }


ROWS = [
    _row("P-TAB", "zscore", 1.0, 100.0, 0.2),
    _row("P-TAB", "zscore", 3.0, 120.0, 0.4),
    _row("P-TAB", "knn", 50.0, 900.0, 0.5),
    _row("P-TAB", "lof", 60.0, 950.0, 0.1),
    _row("P-TAB", "lof", None, None, None, status="timeout"),
    _row("P-NEST", "knn", 700.0, 5000.0, 0.8),
]


@pytest.fixture(autouse=True)
def _close_figures():
    yield
    plt.close("all")


def test_cost_cells_are_medians_over_completed_runs_of_one_protocol():
    cells = of.cost_cells(ROWS, "P-TAB")
    assert sorted(cells) == ["knn", "lof", "zscore"]
    assert cells["zscore"] == {"median_seconds": 2.0, "median_recall": pytest.approx(0.3)}
    assert cells["lof"] == {"median_seconds": 60.0, "median_recall": 0.1}
    assert of.cost_cells(ROWS, "P-TAB", timeout=900.0)["lof"]["median_seconds"] == 480.0
    assert of.cost_cells(ROWS, "P-REL") == {}


def test_a_detector_with_only_unfinished_runs_has_no_cost_cell():
    rows = [_row("P-TAB", "knn", None, None, None, status="timeout")]
    assert of.cost_cells(rows, "P-TAB") == {}


def test_distribution_figure_has_runtime_and_memory_panels_on_log_axes():
    fig = of.figure_distributions(ROWS, timeout=900.0)
    runtime, memory = fig.axes
    assert runtime.get_xlabel() == "Run time per completed run (s, log scale)"
    assert memory.get_xlabel() == "Peak resident memory (MB, log scale)"
    assert runtime.get_xscale() == memory.get_xscale() == "log"
    labels = [t.get_text() for t in runtime.get_yticklabels()]
    assert labels == ["knn (n=2)", "lof (n=1)", "zscore (n=2)"]
    assert "Timeouts are excluded" in fig.get_suptitle()


def test_distribution_figure_marks_the_timeout_on_the_runtime_panel_only():
    fig = of.figure_distributions(ROWS, timeout=900.0)
    runtime, memory = fig.axes
    marks = [line for line in runtime.lines if list(line.get_xdata()) == [900.0, 900.0]]
    assert len(marks) == 1 and marks[0].get_linestyle() == "--"
    assert not [line for line in memory.lines if list(line.get_xdata()) == [900.0, 900.0]]


def test_distribution_boxes_use_the_five_to_ninety_five_percentile_whiskers():
    rows = [_row("P-TAB", "zscore", float(i), 100.0, 0.1) for i in range(1, 101)]
    runtime = of.figure_distributions(rows, timeout=900.0).axes[0]
    ends = sorted(
        x
        for line in runtime.lines
        if len(set(line.get_ydata())) == 1
        and line.get_ydata()[0] == 1
        and len(line.get_xdata()) == 2
        for x in line.get_xdata()
    )
    # Default whiskers (1.5 x IQR) would reach 1 and 100; the 5th-95th rule stops at 6 and 95.
    whiskers = [x for x in ends if x in (6.0, 95.0, 1.0, 100.0)]
    assert 6.0 in whiskers and 95.0 in whiskers
    assert 1.0 not in whiskers and 100.0 not in whiskers


def test_cost_figure_has_one_titled_panel_per_protocol_with_a_shared_recall_axis():
    fig = of.figure_cost_detection(ROWS)
    assert [ax.get_title() for ax in fig.axes] == ["P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST"]
    assert fig.axes[0].get_ylabel() == "Median recall@k"
    assert all(ax.get_xlabel() == "Median run time (s)" for ax in fig.axes)
    assert all(ax.get_xscale() == "log" for ax in fig.axes)
    assert "Pareto-efficient" in fig.get_suptitle()


def test_cost_figure_places_every_detector_at_its_medians_and_labels_it():
    fig = of.figure_cost_detection(ROWS)
    tab = fig.axes[0]
    points = dict(
        zip(
            [t.get_text() for t in tab.texts],
            [tuple(c.get_offsets()[0]) for c in tab.collections],
            strict=True,
        )
    )
    assert points["zscore"] == pytest.approx((2.0, 0.3))
    assert points["knn"] == (50.0, 0.5)
    assert points["lof"] == (480.0, 0.1)
    assert [len(ax.collections) for ax in fig.axes] == [3, 0, 0, 0, 1]


def test_only_pareto_efficient_detectors_are_outlined_in_black():
    tab = of.figure_cost_detection(ROWS).axes[0]
    edges = {
        t.get_text(): c.get_edgecolor() for t, c in zip(tab.texts, tab.collections, strict=True)
    }
    # zscore (cheap) and knn (best recall) are efficient; lof is slower and less accurate.
    assert tuple(edges["zscore"][0]) == to_rgba("black")
    assert tuple(edges["knn"][0]) == to_rgba("black")
    assert len(edges["lof"]) == 0


def test_each_protocol_keeps_its_own_colour():
    fig = of.figure_cost_detection(ROWS)
    tab, nest = fig.axes[0], fig.axes[4]
    assert tuple(tab.collections[0].get_facecolor()[0]) == pytest.approx(
        to_rgba(of.COLORS["P-TAB"])
    )
    assert tuple(nest.collections[0].get_facecolor()[0]) == pytest.approx(
        to_rgba(of.COLORS["P-NEST"])
    )


def test_log_axis_labels_are_plain_numbers_and_minor_ticks_show_two_and_five_only():
    fig = of.figure_cost_detection(ROWS)
    axis = fig.axes[0].xaxis
    assert axis.get_major_formatter()(100.0, 0) == "100"
    assert axis.get_major_formatter()(0.1, 0) == "0.1"
    minor = axis.get_minor_formatter()
    assert [minor(v, 0) for v in (2.0, 5.0, 20.0, 50.0)] == ["2", "5", "20", "50"]
    assert [minor(v, 0) for v in (3.0, 4.0, 6.0, 7.0, 8.0, 9.0, 1.0)] == [""] * 7


def _png_size(path):
    header = path.read_bytes()[:24]
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", header[16:24])


def _write_study(root):
    import json

    root.mkdir()
    config = {
        "groups": ["g"], "protocol": "P-TAB", "detector": "zscore", "operator": "shift",
        "severity": 2.0,
    }  # fmt: skip
    attempt = {"digest": "d", "status": "completed", "returncode": 0, "config": config}
    (root / "attempts.jsonl").write_text(json.dumps(attempt) + "\n")
    run = root / "d"
    run.mkdir()
    result = {
        "status": "completed", "recall_at_k": 0.5, "units_scored": 10,
        "runtime": {"seconds": 1.5, "peak_rss_mb": 120.0}, "config": config,
    }  # fmt: skip
    (run / "result.json").write_text(json.dumps(result))


def test_command_line_writes_both_figures_at_publication_resolution(tmp_path):
    study = tmp_path / "study"
    _write_study(study)
    out = tmp_path / "figs"
    assert of.main(["--study", f"s={study}", "--output-dir", str(out)]) == 0
    assert _png_size(out / "runtime_memory_by_detector.png") == (2200, 840)
    assert _png_size(out / "cost_versus_detection.png") == (3000, 720)


def test_command_line_passes_the_timeout_and_defaults_to_fifteen_minutes(tmp_path, monkeypatch):
    study = tmp_path / "study"
    _write_study(study)
    seen = []
    original = of.figure_distributions
    monkeypatch.setattr(
        of, "figure_distributions", lambda rows, t: seen.append(t) or original(rows, t)
    )
    of.main(["--study", f"s={study}", "--output-dir", str(tmp_path / "a")])
    of.main(["--study", f"s={study}", "--output-dir", str(tmp_path / "b"), "--timeout", "60"])
    assert seen == [900.0, 60.0]


@pytest.mark.parametrize("missing", ["--study", "--output-dir"])
def test_command_line_requires_a_study_and_an_output_directory(tmp_path, missing):
    arguments = {"--study": f"s={tmp_path}", "--output-dir": str(tmp_path / "o")}
    del arguments[missing]
    with pytest.raises(SystemExit) as raised:
        of.main([item for pair in arguments.items() for item in pair])
    assert raised.value.code == 2


def test_command_line_help_names_the_study_argument(capsys):
    with pytest.raises(SystemExit):
        of.main(["--help"])
    text = capsys.readouterr().out
    assert "--study NAME=DIR" in text and "Figures for the operational performance report" in text


def test_captions_state_what_is_plotted_and_what_is_excluded():
    distributions = of.figure_distributions(ROWS, timeout=900.0).get_suptitle()
    assert distributions == (
        "Completed runs only; box = IQR, whiskers = 5th-95th percentile. "
        "Timeouts are excluded here and reported separately."
    )
    cost = of.figure_cost_detection(ROWS).get_suptitle()
    assert cost == (
        "Detection quality versus cost per protocol; black outline = Pareto-efficient "
        "(cheaper and not less accurate). Medians over pooled runs; timed-out runs enter the "
        "runtime at the limit (lower bound); exploratory."
    )


def test_panels_sit_side_by_side_and_share_the_vertical_axis():
    for fig in (of.figure_distributions(ROWS, 900.0), of.figure_cost_detection(ROWS)):
        positions = [ax.get_position() for ax in fig.axes]
        assert len({round(p.y0, 6) for p in positions}) == 1
        assert [p.x0 for p in positions] == sorted(p.x0 for p in positions)
        first = fig.axes[0]
        assert all(ax.get_shared_y_axes().joined(first, ax) for ax in fig.axes[1:])


def test_minor_tick_labels_follow_the_decade_of_the_value():
    minor = of.figure_cost_detection(ROWS).axes[0].xaxis.get_minor_formatter()
    assert [minor(v, 0) for v in (0.5, 0.2, 500.0, 200.0)] == ["0.5", "0.2", "500", "200"]
    assert [minor(v, 0) for v in (0.4, 400.0)] == ["", ""]


def test_command_line_combines_studies_and_splits_names_at_the_first_equals_sign(
    tmp_path, monkeypatch
):
    first, second = tmp_path / "a=b", tmp_path / "second"
    _write_study(first)
    _write_study(second)
    figure_rows = []
    original = of.figure_cost_detection

    def spy(rows, timeout):
        figure_rows.extend(rows)
        return original(rows, timeout)

    monkeypatch.setattr(of, "figure_cost_detection", spy)
    argv = ["--study", f"one={first}", "--study", f"two={second}"]
    of.main([*argv, "--output-dir", str(tmp_path / "o")])
    assert sorted(r["study"] for r in figure_rows) == ["one", "two"]


def test_command_line_creates_nested_output_directories_and_reuses_existing_ones(tmp_path):
    study = tmp_path / "study"
    _write_study(study)
    target = tmp_path / "deep" / "er" / "figures"
    of.main(["--study", f"s={study}", "--output-dir", str(target)])
    of.main(["--study", f"s={study}", "--output-dir", str(target)])
    assert sorted(p.name for p in target.iterdir()) == [
        "cost_versus_detection.png",
        "runtime_memory_by_detector.png",
    ]


def test_command_line_closes_every_figure_it_creates(tmp_path):
    study = tmp_path / "study"
    _write_study(study)
    of.main(["--study", f"s={study}", "--output-dir", str(tmp_path / "o")])
    assert plt.get_fignums() == []


def test_cost_cells_bound_a_detector_that_times_out_at_the_registered_limit():
    rows = [
        _row("P-TAB", "knn", 1.0, 10.0, 0.5),
        _row("P-TAB", "knn", None, None, None, status="timeout"),
        _row("P-TAB", "knn", None, None, None, status="timeout"),
    ]
    assert of.cost_cells(rows, "P-TAB")["knn"]["median_seconds"] == 1.0
    bounded = of.cost_cells(rows, "P-TAB", timeout=900.0)
    assert bounded["knn"] == {"median_seconds": 900.0, "median_recall": 0.5}
