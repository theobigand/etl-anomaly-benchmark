"""Run the fixed task set with the model and with the rule based baseline, and count the outcomes.

    python tools/assistant/evaluate.py --out build/assistant/evaluation.json

Scoring is mechanical and fixed in tasks.json. A task is correct when the verdict is an expected
one, the answer holds one string of every required group and, where a source is named, a cited file
matches it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import research_assistant as ra  # noqa: E402


def correct(task: dict, result: dict) -> bool:
    if result["verdict"] not in task["expect"]:
        return False
    answer = ra.plain(result["answer"])
    if not all(any(ra.plain(option) in answer for option in group) for group in task["must"]):
        return False
    cited = [c["file"] for c in result["citations"]]
    if task["source"] and result["verdict"] not in ra.ABSTAINED:
        return any(part in name for part in task["source"] for name in cited)
    return True


def summary(rows: list[dict]) -> dict:
    shown = [r for r in rows if r["verdict"] not in ra.ABSTAINED]
    spent = [r["usage"] for r in rows if r["usage"]]
    return {
        "tasks": len(rows),
        "correct": sum(r["correct"] for r in rows),
        "answered": len(shown),
        "answered_and_wrong": sum(not r["correct"] for r in shown),
        "withheld_by_verification": sum(r["verdict"] == "withheld" for r in rows),
        "abstained_where_expected": sum(
            r["verdict"] in r["expect"] for r in rows if set(r["expect"]) <= set(ra.ABSTAINED)
        ),
        "tasks_expecting_abstention": sum(set(r["expect"]) <= set(ra.ABSTAINED) for r in rows),
        "by_kind": {
            kind: "{}/{}".format(sum(r["correct"] for r in group), len(group))
            for kind in sorted({r["kind"] for r in rows})
            for group in [[r for r in rows if r["kind"] == kind]]
        },
        "input_tokens": sum(u["input_tokens"] for u in spent),
        "output_tokens": sum(u["output_tokens"] for u in spent),
        "seconds": round(sum(u["seconds"] for u in spent), 1),
        "listed_cost_usd": round(sum(u["listed_cost_usd"] for u in spent), 4),
    }


def evaluate(tasks, index, provider, model, call=ra.claude, audit=None) -> dict:
    rows = []
    for task in tasks:
        result = ra.run(task["mode"], task["text"], index, provider, model, call=call, audit=audit)
        rows.append(
            {
                "id": task["id"],
                "kind": task["kind"],
                "expect": task["expect"],
                "correct": correct(task, result),
                **result,
            }
        )
    return {"summary": summary(rows), "rows": rows}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=ra.ROOT / "build/assistant/evaluation.json")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--providers", nargs="+", default=["none", "claude"])
    args = parser.parse_args(argv)
    tasks = json.loads((HERE / "tasks.json").read_text())["tasks"]
    index = ra.corpus()
    report = {
        "model": args.model,
        "excerpts_in_corpus": len(index),
        "files_in_corpus": len(ra.tracked()),
    }
    for provider in args.providers:
        report[provider] = evaluate(tasks, index, provider, args.model, audit=ra.AUDIT)
        print(provider, json.dumps(report[provider]["summary"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
