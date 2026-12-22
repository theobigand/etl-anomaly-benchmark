"""Registered campaign: participations x arms x detectors, paired by one seed."""

from __future__ import annotations

import json
from pathlib import Path

import campaign_runner as cr
import pilot_runner as pr
import pytest

SPEC = {
    "study": "s1",
    "purpose": "sensitivity",
    "owner_seed": 7,
    "participations": [
        {"group": "g1", "category": "C2a", "protocol": "P-TAB"},
        {"group": "g2", "category": "C3", "protocol": "P-TS"},
    ],
    "arms": [
        {"protocol": "P-TAB", "operator": "scale", "severity": 3.0, "preprocessing": "pooled"},
        {"protocol": "P-TAB", "operator": "shift", "severity": 2.0, "preprocessing": "pooled"},
        {
            "protocol": "P-TS",
            "operator": "spike",
            "severity": 4.0,
            "preprocessing": "series_scaled",
        },
    ],
}


def test_expand_pairs_arms_and_detectors_within_a_participation():
    rows = cr.expand(SPEC)
    assert len(rows) == 9 * 2 + 9  # nine detectors per arm; two TAB arms and one TS arm
    tab = [r for r in rows if r["group"] == "g1"]
    assert {r["seed"] for r in tab} == {pr.derive_seed(7, "g1", "P-TAB")}  # one seed, all arms
    assert {r["operator"] for r in tab} == {"scale", "shift"}
    assert {r["detector"] for r in rows if r["protocol"] == "P-TS"} == {
        "zscore", "iqr", "iforest", "hbos", "ecod", "copod", "pca", "knn", "lof",
    }  # fmt: skip


def test_config_carries_arm_and_purpose_and_is_distinct_per_arm():
    rows = cr.expand(SPEC)
    configs = [cr.config_for(r, SPEC) for r in rows]
    assert len({c.digest() for c in configs}) == len(configs)
    assert {c.purpose for c in configs} == {"sensitivity"}
    spike = next(c for c in configs if c.operator == "spike")
    assert (spike.severity, spike.preprocessing, spike.faults) == (4.0, "series_scaled", 0)


def test_expand_refuses_an_arm_or_participation_outside_the_spec():
    bad = {**SPEC, "arms": [{"protocol": "P-REL", "operator": "registered", "severity": 0.0}]}
    with pytest.raises(ValueError, match="no arm"):
        cr.expand(bad)
    dup = {**SPEC, "participations": SPEC["participations"] * 2}
    with pytest.raises(ValueError, match="duplicate"):
        cr.expand(dup)


def test_config_for_builds_the_exact_real_configuration():
    row = {
        "group": "g1",
        "category": "C2a",
        "protocol": "P-TAB",
        "detector": "iqr",
        "seed": 11,
        "operator": "shift",
        "severity": 2.0,
        "preprocessing": "pooled",
    }
    config = cr.config_for(row, {"study": "st", "purpose": "exploratory"})
    expected = cr.ex.ExecutionConfig(
        protocol="P-TAB",
        detector="iqr",
        mode="real",
        purpose="exploratory",
        study="st",
        seed=11,
        faults=0,
        budget=cr.ex.REAL_BUDGET,
        groups=("g1",),
        category="C2a",
        operator="shift",
        severity=2.0,
        preprocessing="pooled",
    )
    assert config == expected


def test_expand_rows_are_exact_and_default_to_pooled_preprocessing():
    spec = {
        "owner_seed": 5,
        "participations": [{"group": "g", "category": "C2a", "protocol": "P-TAB"}],
        "arms": [{"protocol": "P-TAB", "operator": "scale", "severity": 3}],
    }
    rows = cr.expand(spec)
    seed = pr.derive_seed(5, "g", "P-TAB")
    assert rows[0] == {
        "group": "g",
        "category": "C2a",
        "protocol": "P-TAB",
        "detector": "zscore",
        "seed": seed,
        "operator": "scale",
        "severity": 3.0,
        "preprocessing": "pooled",
    }
    assert [r["detector"] for r in rows] == [*cr.pa.RULE_FAMILY["P-TAB"], *cr.pa.ML_FAMILY]
    assert isinstance(rows[0]["severity"], float)


def test_expand_error_messages_are_exact():
    spec = {
        "owner_seed": 1,
        "participations": [{"group": "g", "category": "c", "protocol": "P-REL"}],
        "arms": [{"protocol": "P-TAB", "operator": "scale", "severity": 3}],
    }
    with pytest.raises(ValueError, match="^no arm for P-REL$"):
        cr.expand(spec)
    twice = {**SPEC, "participations": [SPEC["participations"][0]] * 2}
    with pytest.raises(ValueError, match=r"^duplicate participation \('g1', 'P-TAB'\)$"):
        cr.expand(twice)


def _spec_file(tmp_path):
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(SPEC))
    return path


def test_main_runs_every_scheduled_row_and_logs_to_the_output_directory(
    tmp_path, monkeypatch, capsys
):
    calls = []

    def fake_run_one(config, output, evidence, views, log, timeout):
        calls.append((config, output, evidence, views, log, timeout))
        return {"status": "completed" if len(calls) % 2 else "failed"}

    monkeypatch.setattr(pr, "run_one", fake_run_one)
    out = tmp_path / "out"
    argv = ["--spec", str(_spec_file(tmp_path)), "--evidence", "ev", "--views", "vw"]
    assert cr.main([*argv, "--output", str(out)]) == 0
    rows = cr.expand(SPEC)
    assert len(calls) == len(rows) == 27
    first = calls[0]
    assert first[0] == cr.config_for(rows[0], SPEC)
    assert first[1:] == (out, Path("ev"), Path("vw"), out / "attempts.jsonl", pr.REGISTERED_TIMEOUT)
    assert json.loads(capsys.readouterr().out) == {"completed": 14, "failed": 13, "scheduled": 27}
    assert json.loads((out / "study_spec.json").read_text()) == SPEC
    assert (out / "study_spec.json").read_text() == json.dumps(
        SPEC, indent=1, sort_keys=True
    ) + "\n"


def test_main_honours_limit_and_timeout_and_never_replaces_the_stored_spec(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(pr, "run_one", lambda *a: seen.append(a) or {"status": "resumed"})
    out = tmp_path / "out"
    out.mkdir()
    (out / "study_spec.json").write_text("kept")
    argv = ["--spec", str(_spec_file(tmp_path)), "--evidence", "e", "--views", "v"]
    cr.main([*argv, "--output", str(out), "--limit", "3", "--timeout", "77"])
    assert len(seen) == 3 and {a[5] for a in seen} == {77}
    assert (out / "study_spec.json").read_text() == "kept"


def test_main_requires_every_path_and_documents_itself(capsys):
    for missing in (["--evidence", "e", "--views", "v", "--output", "o"],
                    ["--spec", "s", "--views", "v", "--output", "o"],
                    ["--spec", "s", "--evidence", "e", "--output", "o"],
                    ["--spec", "s", "--evidence", "e", "--views", "v"]):  # fmt: skip
        with pytest.raises(SystemExit) as stopped:
            cr.main(missing)
        assert stopped.value.code == 2
    with pytest.raises(SystemExit):
        cr.main(["--help"])
    assert cr.__doc__.splitlines()[0] in capsys.readouterr().out


def test_main_prints_sorted_counts_after_a_limit_and_creates_nested_output(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(pr, "run_one", lambda *a: {"status": "completed"})
    out = tmp_path / "a" / "b"
    argv = ["--spec", str(_spec_file(tmp_path)), "--evidence", "e", "--views", "v"]
    assert cr.main([*argv, "--output", str(out), "--limit", "2"]) == 0
    assert capsys.readouterr().out == '{"completed": 2, "scheduled": 27}\n'
    assert [p.name for p in out.iterdir()] == ["study_spec.json"]


def test_main_defaults_to_no_limit_and_the_registered_timeout_and_documents_options(
    tmp_path, monkeypatch, capsys
):
    seen = []
    monkeypatch.setattr(pr, "run_one", lambda *a: seen.append(a) or {"status": "completed"})
    argv = ["--spec", str(_spec_file(tmp_path)), "--evidence", "e", "--views", "v"]
    cr.main([*argv, "--output", str(tmp_path / "o")])
    assert len(seen) == 27 and {a[5] for a in seen} == {pr.REGISTERED_TIMEOUT}
    with pytest.raises(SystemExit):
        cr.main(["--help"])
    assert "stop after N runs (0 = all)" in " ".join(capsys.readouterr().out.split())


def test_main_can_restrict_to_protocols_and_write_a_separate_log(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(pr, "run_one", lambda *a: seen.append(a) or {"status": "completed"})
    protocol = cr.expand(SPEC)[0]["protocol"]
    wanted = [r for r in cr.expand(SPEC) if r["protocol"] == protocol]
    assert 0 < len(wanted) < len(cr.expand(SPEC))
    argv = ["--spec", str(_spec_file(tmp_path)), "--evidence", "e", "--views", "v"]
    out = tmp_path / "o"
    cr.main(
        [*argv, "--output", str(out), "--protocols", protocol, "--log-name", "attempts.x.jsonl"]
    )
    assert len(seen) == len(wanted)
    assert {a[0].protocol for a in seen} == {protocol}
    assert {a[4] for a in seen} == {out / "attempts.x.jsonl"}


def test_main_shards_are_disjoint_and_cover_the_schedule(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(pr, "run_one", lambda *a: seen.append(a[0]) or {"status": "completed"})
    argv = ["--spec", str(_spec_file(tmp_path)), "--evidence", "e", "--views", "v"]
    for i in range(3):
        cr.main([*argv, "--output", str(tmp_path / f"o{i}"), "--shard", f"{i}/3"])
    expected = [cr.config_for(r, SPEC) for r in cr.expand(SPEC)]
    assert len(seen) == len(expected) == 27
    assert sorted(map(repr, seen)) == sorted(map(repr, expected))


def test_main_accepts_several_protocols_and_a_named_log(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(pr, "run_one", lambda *a: seen.append(a) or {"status": "completed"})
    argv = ["--spec", str(_spec_file(tmp_path)), "--evidence", "e", "--views", "v"]
    cr.main([*argv, "--output", str(tmp_path / "o"), "--protocols", "P-TAB", "P-TS"])
    assert len(seen) == 27
    assert {a[4].name for a in seen} == {"attempts.jsonl"}
    seen.clear()
    cr.main(
        [*argv, "--output", str(tmp_path / "o2"), "--protocols", "P-TS", "--log-name", "x.jsonl"]
    )
    assert len(seen) == 9 and {a[4].name for a in seen} == {"x.jsonl"}


def test_the_profile_of_the_spec_sets_the_config_and_defaults_to_registered():
    registered = cr.config_for(cr.expand(SPEC)[0], SPEC)
    small = cr.config_for(cr.expand(SPEC)[0], {**SPEC, "profile": "small_source"})
    assert registered.profile == "registered"
    assert small.profile == "small_source"
    assert small.budget != registered.budget
    assert small.budget == pytest.approx(0.10)
    assert registered.budget == pytest.approx(0.01)


def test_a_spec_may_name_its_detectors_and_an_unknown_one_is_refused():
    spec = {**SPEC, "detectors": ["zscore", "vae", "deep_svdd"]}
    rows = cr.expand(spec)
    assert {r["detector"] for r in rows} == {"zscore", "vae", "deep_svdd"}
    assert len(rows) == 3 * 3  # three detectors for each of the three arms
    with pytest.raises(ValueError, match=r"^unknown detectors in the spec: \['nope'\]$"):
        cr.expand({**SPEC, "detectors": ["zscore", "nope"]})
    assert cr.detectors(SPEC, "P-TAB") == ("zscore", "iqr", *cr.pa.ML_FAMILY)


def test_every_attempt_gets_one_predefined_outcome():
    cases = {
        ("completed", ""): "completed",
        ("timeout", ""): "timeout",
        ("failed", "refused: InapplicableFailure: below_floor"): "not_applicable",
        ("failed", "P-TAB evaluation failed: injection_effective"): "ineffective_injection",
        ("failed", "P-TAB evaluation failed: contamination_effective"): "ineffective_injection",
        ("failed", "P-TAB evaluation failed: injection_validated"): "validator_rejected",
        ("failed", "DetectorFailure: boom"): "detector_failure",
        ("failed", "ZeroDivisionError"): "error",
    }
    for (status, stderr), expected in cases.items():
        assert cr.outcome_of(status, stderr) == expected
    assert set(cases.values()) == set(cr.OUTCOMES)


def test_every_configuration_field_reaches_the_executor_process(tmp_path, monkeypatch):
    """A field the runner does not forward changes the digest, so the run is refused."""
    import unit_executor as ex

    seen = {}

    def fake(cmd, *args, **kwargs):
        seen["argv"] = cmd[2:]
        raise RuntimeError("stop before running")

    monkeypatch.setattr(pr.scratch, "run_bounded", fake)
    config = ex.ExecutionConfig(
        protocol="P-TAB",
        detector="rule_baseline",
        mode="real",
        purpose="exploratory",
        study="s",
        seed=7,
        faults=0,
        budget=ex.REAL_BUDGET,
        groups=("g",),
        category="C2a",
        operator="shift",
        severity=4.0,
        preprocessing="pooled",
        profile="small_source",
        fit_cap=5000,
        rule_set="ge_generic",
        prevalence=0.05,
        contamination=0.1,
        label_definition="effective",
    )
    with pytest.raises(RuntimeError, match="stop before"):
        pr.run_one(config, tmp_path, tmp_path, tmp_path, tmp_path / "log.jsonl")
    args = ex.build_parser().parse_args(seen["argv"])
    rebuilt = {k: getattr(args, k) for k in ex.asdict(config) if k != "groups"}
    assert ex.ExecutionConfig(**rebuilt, groups=tuple(args.groups)).digest() == config.digest()
