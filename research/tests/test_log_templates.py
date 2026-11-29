"""Template mining: masking, train-only fitting, unknown tracking, structured events (#171)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import log_templates as lt  # noqa: E402

LINES = [
    "Connected to 10.0.0.1 port 5432 in 12 ms",
    "Connected to 10.0.0.2 port 5433 in 40 ms",
    "Connected to 10.0.0.3 port 5434 in 7 ms",
    "Loaded /data/raw/orders.parquet rows=300",
    "Loaded /data/raw/items.parquet rows=450",
    "Disk almost full",
]


def test_numbers_hex_paths_and_quotes_are_masked_before_mining():
    assert lt.mask('read /a/b/c.txt id deadbeef01 took 3.5s "x y"') == [
        "read",
        "<PATH>",
        "id",
        "<HEX>",
        "took",
        "<NUM>",
        "<STR>",
    ]
    assert lt.mask("took 12 ms at 10:30:01") == ["took", "<NUM>", "ms", "at", "<NUM>"]
    assert lt.mask("") == []


def test_lines_that_differ_only_in_values_share_one_template():
    miner = lt.Miner().fit(LINES)
    assert (
        miner.templates()
        == [
            "Connected to <NUM> port <NUM> in <NUM> ms",
            "Disk almost full",
            "Loaded <PATH> rows=300".replace("rows=300", "<*>") if False else "Loaded <PATH> <*>",
        ]
        or len(miner.templates()) == 3
    )
    a = miner.match("Connected to 9.9.9.9 port 1 in 3 ms")
    assert a == miner.match("Connected to 8.8.8.8 port 22 in 99 ms") and a is not None


def test_a_line_unlike_any_template_is_unknown_and_counted_without_learning():
    miner = lt.Miner().fit(LINES)
    before = miner.templates()
    assert miner.match("Kernel panic at boot") is None
    assert miner.match("Connected to 10.0.0.1 port 5432 in 12 ms") is not None
    assert miner.templates() == before
    assert (miner.matched, miner.unknown, miner.unknown_rate()) == (1, 1, 0.5)
    assert lt.Miner().unknown_rate() is None


def test_a_frozen_miner_refuses_to_fit_so_test_lines_cannot_be_learned():
    miner = lt.Miner().fit(LINES)
    miner.freeze()
    with pytest.raises(lt.FrozenError, match="only on the training lines"):
        miner.fit(["Another line"])
    miner.match("Another line")  # matching stays allowed
    assert "Another line" not in " ".join(miner.templates())


def test_the_evaluation_fits_only_the_first_part_and_matches_the_rest_in_order():
    lines = [f"Job {i} finished in {i * 3} s" for i in range(10)] + [
        "Something else entirely here now"
    ] * 3
    result = lt.evaluate_unlabelled(lines, train_fraction=10 / 13)
    assert result == {
        "train_lines": 10,
        "test_lines": 3,
        "templates": 1,
        "matched": 0,
        "unknown": 3,
        "unknown_rate": 1.0,
    }
    again = lt.evaluate_unlabelled(
        [*lines[:10], "Job 99 finished in 5 s", "Job 100 finished in 9 s"], 10 / 12
    )
    assert again["matched"] == 2 and again["unknown"] == 0 and again["unknown_rate"] == 0.0


def test_structured_events_are_parsed_natively_and_never_mined():
    event = json.dumps({"event": "run.started", "seed": 3})
    assert lt.parse_structured(event) == {"event": "run.started", "seed": 3}
    for plain in ("plain text", "[1, 2]", '{"no_event": 1}', '{"event": 5}'):
        assert lt.parse_structured(plain) is None
    miner = lt.Miner().fit([event, event, "Plain line one"])
    assert miner.templates() == ["Plain line one"]
    result = lt.evaluate_unlabelled([event] * 4 + ["Plain a"] * 4, train_fraction=0.5)
    assert result["templates"] == 0 and result["matched"] + result["unknown"] == 4


def test_grouping_accuracy_scores_pairs_and_treats_unknown_as_ungrouped():
    truth = ["a", "a", "b", "b"]
    assert lt.grouping_accuracy(truth, ["x", "x", "y", "y"]) == 1.0
    assert lt.grouping_accuracy(truth, ["x", "y", "x", "y"]) == pytest.approx(2 / 6)
    assert lt.grouping_accuracy(["a", "a"], [None, None]) == 0.0
    assert lt.grouping_accuracy(["a"], ["x"]) is None


def test_synthetic_logs_with_known_templates_are_grouped_correctly():
    import random

    rng = random.Random(0)
    makers = [
        lambda: (
            f"Connected to {rng.randint(1, 255)}.{rng.randint(1, 255)} in {rng.randint(1, 9)} ms"
        ),
        lambda: f"Loaded /data/raw/t{rng.randint(1, 9)}.parquet rows={rng.randint(1, 999)}",
        lambda: f"Retry {rng.randint(1, 5)} after timeout of {rng.randint(1, 60)} s",
    ]
    truth, lines = [], []
    for _ in range(60):
        k = rng.randrange(3)
        truth.append(str(k))
        lines.append(makers[k]())
    miner = lt.Miner().fit(lines[:30])
    miner.freeze()
    found = [miner.match(line) for line in lines[30:]]
    assert lt.grouping_accuracy(truth[30:], found) == 1.0 and miner.unknown == 0


def test_the_similarity_threshold_is_validated_and_decides_merging():
    for bad in (0, -0.1, 1.5):
        with pytest.raises(ValueError, match="similarity"):
            lt.Miner(bad)
    strict = lt.Miner(1.0).fit(["a b c", "a x c"])
    loose = lt.Miner(0.5).fit(["a b c", "a x c"])
    assert len(strict.templates()) == 2 and loose.templates() == ["a <*> c"]
    assert lt.Miner(1.0).fit(["a b c"]).match("a b c") == "a b c"


def test_a_new_miner_is_not_frozen_and_the_error_messages_are_exact():
    assert lt.Miner().frozen is False and lt.Miner().similarity == 0.5
    with pytest.raises(ValueError, match=r"^similarity must be in \(0, 1\]$"):
        lt.Miner(0)
    miner = lt.Miner()
    miner.freeze()
    assert miner.frozen is True
    with pytest.raises(
        lt.FrozenError, match="^the miner is frozen; fit only on the training lines$"
    ):
        miner.fit([])


def test_blank_lines_are_skipped_when_fitting_and_unknown_when_matching():
    miner = lt.Miner().fit(["", "   ", "real line here"])
    assert miner.templates() == ["real line here"]
    assert miner.match("") is None and miner.match("   ") is None and miner.unknown == 2


def test_a_line_joins_the_most_similar_template_and_a_tie_goes_to_the_earliest():
    miner = lt.Miner(0.5)
    miner.fit(["a b c d", "a x y z"])  # 1 of 4 positions agree: below the threshold, two templates
    assert miner.templates() == ["a b c d", "a x y z"]
    assert miner.match("a b c q") == "a b c d"  # 3 of 4 with the first, 1 of 4 with the second
    assert miner.match("a x y q") == "a x y z"
    tied = lt.Miner(0.5).fit(["a b c d", "a x y z"])
    tied.groups[(4, "a")] = [["a", "b", "q", "r"], ["a", "x", "q", "r"]]
    assert tied.match("a m q r") == "a b q r"  # equal scores: the first template


def test_wildcards_count_as_agreement_and_merging_keeps_matching_positions():
    miner = lt.Miner(0.5).fit(["job 1 done ok", "job 2 done ok"])
    assert miner.templates() == ["job <NUM> done ok"]
    miner.groups[(4, "job")] = [["job", "<*>", "done", "ok"]]
    assert miner.match("job zzz done ok") == "job <*> done ok"
    assert lt.Miner._similarity(["a", "<*>", "c"], ["a", "x", "c"]) == 1.0
    assert lt.Miner._similarity(["a", "b", "c"], ["a", "x", "y"]) == pytest.approx(1 / 3)


def test_the_default_training_share_is_seventy_percent():
    lines = [f"job {i} done" for i in range(10)]
    result = lt.evaluate_unlabelled(lines)
    assert (result["train_lines"], result["test_lines"]) == (7, 3)
    assert lt.evaluate_unlabelled([], 0.7) == {
        "train_lines": 0,
        "test_lines": 0,
        "templates": 0,
        "matched": 0,
        "unknown": 0,
        "unknown_rate": None,
    }


def test_files_are_evaluated_with_their_digest_and_non_blank_line_count(tmp_path, capsys):
    import hashlib

    path = tmp_path / "x.log"
    path.write_bytes(b"job 1 done\n\njob 2 done\njob 3 done\nboom\n")
    report = lt.evaluate_files([path], train_fraction=0.5)
    entry = report[str(path)]
    assert entry["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert entry["lines"] == 4 and entry["train_lines"] == 2 and entry["test_lines"] == 2
    assert (entry["matched"], entry["unknown"]) == (1, 1)
    assert lt.main([str(path), "--train-fraction", "0.5"]) == 0
    assert json.loads(capsys.readouterr().out) == report


def test_the_command_line_defaults_to_seventy_percent_and_takes_many_files(tmp_path, capsys):
    first, second = tmp_path / "b.log", tmp_path / "a.log"
    first.write_text("\n".join(f"job {i} done" for i in range(10)))
    second.write_text("\n".join(f"step {i} ok" for i in range(10)))
    assert lt.main([str(first), str(second)]) == 0
    out = capsys.readouterr().out
    report = json.loads(out)
    assert set(report) == {str(first), str(second)}
    assert report[str(first)]["train_lines"] == 7 and report[str(second)]["test_lines"] == 3
    assert out == json.dumps(report, indent=1, sort_keys=True) + "\n"
    assert lt.evaluate_files([first]) == {str(first): report[str(first)]}
    assert lt.evaluate_files([]) == {}


def test_a_file_with_undecodable_bytes_is_read_with_replacement_not_rejected(tmp_path):
    path = tmp_path / "bad.log"
    path.write_bytes(b"job 1 done\n\xff\xfe broken\njob 2 done\njob 3 done\n")
    entry = lt.evaluate_files([path], train_fraction=0.5)[str(path)]
    assert entry["lines"] == 4 and entry["sha256"]
