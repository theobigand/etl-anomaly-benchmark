from __future__ import annotations

import json

import group_coverage_matrix as gm
import pytest

TABLE = {
    "b": {"cluster": "c1", "curator": "uci", "domain": "health", "units": 20},
    "a": {"cluster": "c1", "curator": "uci", "domain": "health", "units": 10},
    "c": {"cluster": "c2", "curator": "zenodo", "domain": "grants", "units": 30},
}
DISP = {"a": "pilot_evidence", "b": "represented_by_cluster_sibling", "c": "pilot_evidence"}


def test_rows_are_sorted_and_counts_reconcile_with_the_group_total():
    matrix = gm.build(TABLE, DISP)
    assert [r["group"] for r in matrix["rows"]] == ["a", "b", "c"]
    assert matrix["rows"][0] == {
        "group": "a",
        "disposition": "pilot_evidence",
        "cluster": "c1",
        "curator": "uci",
        "domain": "health",
        "units": 10,
    }
    assert matrix["groups"] == 3 and matrix["clusters"] == 2
    assert matrix["counts"] == {"pilot_evidence": 2, "represented_by_cluster_sibling": 1}
    assert matrix["clusters_by_disposition"] == {
        "pilot_evidence": 2,
        "represented_by_cluster_sibling": 1,
    }
    assert sum(matrix["counts"].values()) == matrix["groups"]


@pytest.mark.parametrize(
    ("table", "disposition", "message"),
    [
        (TABLE, {"a": "x", "b": "x"}, r"table only \['c'\], disposition only \[\]"),
        ({"a": TABLE["a"]}, {"a": "x", "z": "x"}, r"table only \[\], disposition only \['z'\]"),
    ],
)
def test_a_group_without_a_disposition_or_a_table_row_is_refused(table, disposition, message):
    with pytest.raises(ValueError, match=message):
        gm.build(table, disposition)


def test_render_lists_the_counts_then_every_group():
    text = gm.render(gm.build(TABLE, DISP))
    assert text.startswith("# Group coverage matrix\n\n3 provenance groups in 2 clusters.")
    assert "| pilot_evidence | 2 | 2 |" in text
    assert "| represented_by_cluster_sibling | 1 | 1 |" in text
    assert "| c | pilot_evidence | c2 | zenodo | 30 |" in text
    assert text.endswith("|\n")


def test_main_writes_both_outputs(tmp_path):
    panel, disposition = tmp_path / "panel.json", tmp_path / "disposition.json"
    panel.write_text(json.dumps({"table": TABLE}))
    disposition.write_text(json.dumps({"dispositions": DISP}))
    out_json, out_md = tmp_path / "m.json", tmp_path / "m.md"
    argv = ["--panel", str(panel), "--disposition", str(disposition)]
    assert gm.main([*argv, "--output-json", str(out_json), "--output-md", str(out_md)]) == 0
    matrix = gm.build(TABLE, DISP)
    assert out_json.read_text() == json.dumps(matrix, indent=1, sort_keys=True) + "\n"
    assert out_md.read_text() == gm.render(matrix)


def test_render_is_exactly_the_documented_table_layout():
    assert gm.render(gm.build(TABLE, DISP)) == (
        "# Group coverage matrix\n"
        "\n"
        "3 provenance groups in 2 clusters. Each group has exactly one disposition.\n"
        "\n"
        "| Disposition | Groups | Clusters |\n"
        "|---|---:|---:|\n"
        "| pilot_evidence | 2 | 2 |\n"
        "| represented_by_cluster_sibling | 1 | 1 |\n"
        "\n"
        "| Group | Disposition | Cluster | Curator | Units |\n"
        "|---|---|---|---|---:|\n"
        "| a | pilot_evidence | c1 | uci | 10 |\n"
        "| b | represented_by_cluster_sibling | c1 | uci | 20 |\n"
        "| c | pilot_evidence | c2 | zenodo | 30 |\n"
    )


@pytest.mark.parametrize("flag", ["--panel", "--disposition", "--output-json", "--output-md"])
def test_every_input_and_output_option_is_required(tmp_path, flag):
    argv = []
    for name in ("--panel", "--disposition", "--output-json", "--output-md"):
        if name != flag:
            argv += [name, str(tmp_path / name.strip("-"))]
    with pytest.raises(SystemExit) as stop:
        gm.main(argv)
    assert stop.value.code == 2


def test_the_help_text_starts_with_the_module_summary(capsys):
    with pytest.raises(SystemExit):
        gm.main(["--help"])
    assert gm.__doc__.splitlines()[0] in capsys.readouterr().out.replace("\n", " ")
