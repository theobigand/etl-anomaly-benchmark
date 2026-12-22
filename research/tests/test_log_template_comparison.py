"""The template miner comparison (#305): independent truth, held-out families and the measures."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import log_template_comparison as cmp  # noqa: E402


def test_the_held_out_family_never_reaches_training_and_the_data_is_reproducible():
    train, seen, unseen = cmp.lines(0, 10)
    assert (train, seen, unseen) == cmp.lines(0, 10)
    assert train != cmp.lines(1, 10)[0]
    assert {t.split("/")[1] for _, t, _ in train + seen} == {"0", "1"}
    assert {t.split("/")[1] for _, t, _ in unseen} == {"2"}
    assert len(train) == 7 * len({t for _, t, _ in train})


def test_exact_group_share_counts_only_identical_groups():
    assert cmp.exact_group_share(["a", "a", "b"], ["x", "x", "y"]) == 1.0
    assert cmp.exact_group_share(["a", "a", "b"], ["x", "x", "x"]) == 0.0
    assert cmp.exact_group_share(["a", "a", "b"], ["x", "z", "y"]) == 1 / 3
    assert cmp.exact_group_share(["a"], [None]) == 0.0


def test_the_in_repo_miner_is_measured_and_written(tmp_path, capsys):
    out = tmp_path / "r.json"
    assert cmp.main(["--out", str(out), "--seeds", "2", "--per-template", "10",
                     "--miners", "in_repo"]) == 0  # fmt: skip
    runs = json.loads(out.read_text())["runs"]
    assert [r["seed"] for r in runs] == [0, 1]
    for run in runs:
        assert 0 <= run["unknown_rate_seen"] <= 1 and 0 <= run["absorbed_unseen"] <= 1
        assert run["grouping_accuracy"] > 0.5 and run["found_templates"] > 1
    assert json.loads(capsys.readouterr().out)[0]["miner"] == "in_repo"
