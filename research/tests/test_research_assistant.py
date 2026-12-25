"""The research assistant shows only supported answers and reads only allowlisted files (#334)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import research_assistant as ra  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "assistant_evaluate", ROOT / "tools/assistant/evaluate.py"
)
evaluate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluate)

LIMIT = "The limit is 5 false alerts per 1,000 runs."
CARRIES = "Kafka carries the order events."
INDEX = [
    {"path": "docs/roadmap/A.md", "heading": "## Limits", "text": LIMIT},
    {"path": "docs/roadmap/B.md", "heading": "## Transport", "text": CARRIES},
]


def reply(verdict="answered", answer="Kafka carries them.", quote=CARRIES, number=1):
    return {"verdict": verdict, "answer": answer, "citations": [{"id": number, "quote": quote}]}


def test_only_tracked_allowlisted_files_are_read_and_protected_material_never():
    names = ra.tracked()
    assert "README.md" in names
    assert all(not ra.DENIED.search(n) for n in names)
    assert all(n.startswith(("docs/", "paper/sections/", "README.md")) for n in names)
    for denied in (
        "docs/roadmap/confirmatory_freeze_draft.json",
        "x/reserve_list.md",
        "a/sealed/r.json",
    ):
        assert ra.DENIED.search(denied)


def test_search_puts_the_matching_excerpt_first_and_returns_nothing_for_unknown_words():
    assert ra.search("what carries the order events", INDEX)[0]["path"].endswith("B.md")
    assert ra.search("zebra", INDEX) == []
    assert ra.search("anything", []) == []


def test_excerpts_keep_their_heading_and_stay_bounded():
    text = "# One\n\n" + "word " * 100 + "\n\n" + "other " * 100 + "\n\n## Two\n\nlast"
    found = ra.chunks("a.md", text, size=400)
    assert [c["heading"] for c in found] == ["# One", "# One", "## Two"]
    assert all(len(c["text"]) <= 800 for c in found)


def test_a_supported_reply_passes_and_markup_and_thousands_do_not_matter():
    assert ra.verify(reply(), [INDEX[1]], "q") == []
    spaced = reply(answer="5 per 1000 runs.", quote="**5** false alerts per 1000 runs")
    assert ra.verify(spaced, [INDEX[0]], "q") == []


@pytest.mark.parametrize(
    "bad,why",
    [
        (reply(quote="Spark carries the order events."), "quote not in excerpt 1"),
        (reply(quote=""), "quote not in excerpt 1"),
        (reply(number=9), "was not given"),
        (reply(number="1"), "was not given"),
        (reply(answer="It carries 4000 events."), "numbers in no excerpt: 4000"),
        ({"verdict": "answered", "answer": "Kafka."}, "no citation"),
        (reply(verdict="certified"), "unknown verdict"),
        ({}, "unknown verdict"),
    ],
)
def test_a_reply_without_evidence_is_refused(bad, why):
    assert any(why in problem for problem in ra.verify(bad, [INDEX[1]], "q"))


def test_an_abstention_needs_no_citation():
    for verdict in ("not_found", "refused"):
        assert ra.verify({"verdict": verdict}, INDEX, "q") == []


def test_a_withheld_reply_shows_no_answer_and_is_audited(tmp_path):
    def invented(text, model):
        assert '<excerpt id="1"' in text and model == "m"
        return json.dumps(reply(quote="an invented sentence")), {
            "input_tokens": 1,
            "output_tokens": 1,
            "seconds": 1.0,
            "listed_cost_usd": 0.1,
        }

    audit = tmp_path / "audit.jsonl"
    result = ra.run(
        "ask", "what carries the order events", INDEX, model="m", call=invented, audit=audit
    )
    assert result["verdict"] == "withheld" and result["answer"] == "" and result["citations"] == []
    record = json.loads(audit.read_text())
    assert "docs/roadmap/B.md" in record["excerpts_sent"] and "invented" in record["raw_reply"]


def test_text_that_is_not_json_is_withheld():
    for text in ("I think so.", "{broken", "[1]"):
        model = lambda *_, said=text: (said, {})  # noqa: E731
        result = ra.run("ask", "order events", INDEX, call=model, audit=None)
        assert result["verdict"] == "withheld"


def test_the_provider_gets_no_tool_no_setting_and_an_empty_directory(monkeypatch):
    seen = {}

    class Done:
        returncode, stderr = 0, ""
        stdout = json.dumps({"result": "{}", "usage": {"input_tokens": 2, "output_tokens": 3},
                             "duration_ms": 1500, "total_cost_usd": 0.001})  # fmt: skip

    def fake(command, **kwargs):
        seen.update(command=command, empty=list(Path(kwargs["cwd"]).iterdir()))
        return Done()

    monkeypatch.setattr(ra, "CLIENT", "client")
    monkeypatch.setattr(ra.subprocess, "run", fake)
    text, usage = ra.client("prompt", "small")
    command = seen["command"]
    assert (
        command[command.index("--tools") + 1] == ""
        and command[command.index("--setting-sources") + 1] == ""
    )
    assert "--strict-mcp-config" in command and seen["empty"] == []
    assert usage == {
        "input_tokens": 2,
        "output_tokens": 3,
        "seconds": 1.5,
        "listed_cost_usd": 0.001,
    }


@pytest.mark.parametrize("body,code", [({"is_error": True, "result": "limit"}, 0), ({}, 1)])
def test_a_provider_failure_is_an_error_not_an_answer(monkeypatch, body, code):
    class Done:
        returncode, stderr, stdout = code, "boom", json.dumps(body)

    monkeypatch.setattr(ra, "CLIENT", "client")
    monkeypatch.setattr(ra.subprocess, "run", lambda *a, **k: Done())
    with pytest.raises(RuntimeError):
        ra.client("prompt", "small")


def test_no_client_is_called_unless_one_is_configured(monkeypatch):
    monkeypatch.setattr(ra, "CLIENT", "")
    monkeypatch.setattr(ra.subprocess, "run", lambda *a, **k: pytest.fail("a process was started"))
    with pytest.raises(RuntimeError, match="ETL_ASSISTANT_CLI"):
        ra.client("prompt", "")


def test_the_baseline_needs_the_words_and_for_a_claim_the_numbers():
    def verdict(mode, text):
        return ra.run(mode, text, INDEX, "none", audit=None)["verdict"]

    assert verdict("check", LIMIT) == "supported"
    assert verdict("check", LIMIT.replace("5 false", "50 false")) == "contradicted"
    assert verdict("ask", "peak graphics temperature") == "not_found"


def test_the_fixed_task_set_is_scored_by_verdict_wording_and_source():
    task = {"expect": ["answered"], "must": [["kafka", "broker"]], "source": ["B.md"]}
    good = {
        "verdict": "answered",
        "answer": "A broker.",
        "citations": [{"file": "docs/roadmap/B.md"}],
    }
    assert evaluate.correct(task, good)
    assert not evaluate.correct(task, {**good, "answer": "Spark."})
    assert not evaluate.correct(task, {**good, "citations": []})
    assert not evaluate.correct(task, {**good, "verdict": "not_found"})


def test_the_summary_counts_wrong_answers_shown_and_expected_abstentions():
    model = lambda *_: (json.dumps({"verdict": "not_found"}), {})  # noqa: E731
    tasks = json.loads((ROOT / "tools/assistant/tasks.json").read_text())["tasks"]
    report = evaluate.evaluate(tasks, INDEX, "model", "m", call=model)["summary"]
    assert report["tasks"] == len(tasks) == 17 and report["answered_and_wrong"] == 0
    assert report["tasks_expecting_abstention"] == 4 and report["abstained_where_expected"] == 2


def test_an_unconfigured_client_is_a_message_and_an_exit_code(monkeypatch, capsys):
    monkeypatch.setattr(ra, "CLIENT", "")
    assert ra.main(["ask", "what does the warehouse hold"]) == 2
    assert "ETL_ASSISTANT_CLI" in capsys.readouterr().err


@pytest.mark.parametrize(
    "outcome",
    [
        FileNotFoundError("no such client"),
        ra.subprocess.TimeoutExpired("client", 180),
        ra.subprocess.CompletedProcess("client", 0, stdout="not json", stderr=""),
        ra.subprocess.CompletedProcess("client", 0, stdout="{}", stderr=""),
    ],
    ids=["missing", "timeout", "not-json", "no-result"],
)
def test_a_client_that_cannot_answer_is_reported_without_a_traceback(monkeypatch, outcome, capsys):
    def run(command, **kwargs):
        if command[0] != "client":
            return real(command, **kwargs)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    real = ra.subprocess.run
    monkeypatch.setattr(ra, "CLIENT", "client")
    monkeypatch.setattr(ra.subprocess, "run", run)
    monkeypatch.setattr(ra, "AUDIT", None)
    assert ra.main(["ask", "what does the warehouse hold"]) == 2
    assert "provider" in capsys.readouterr().err
