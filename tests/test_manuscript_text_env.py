from tests import manuscript_text


def test_the_generators_never_run_as_a_mutant_under_test(monkeypatch):
    monkeypatch.setenv("MUTANT_UNDER_TEST", "stats")
    env = manuscript_text._generator_env("/build")
    assert "MUTANT_UNDER_TEST" not in env
    assert env["PAPER_BUILD"] == "/build"
    assert env["PYTHONHASHSEED"] == "0"
