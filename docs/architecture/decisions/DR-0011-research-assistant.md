# DR-0011: a bounded research-support assistant, not an agent framework

Status: approved by the owner, 2026-12-25 (#334).

## Task

Find evidence in the project's own files, explain a protocol, and check whether a statement is consistent with
the reports. `tools/research_assistant.py` does exactly this: BM25 retrieval over an allowlist of tracked
documentation and manuscript text, one call of a command line model client that has no tools, then a verification
in code. It is not agentic: there is no loop, no tool use and no state between questions.

## Safeguards

| Requirement | How it is met | Test |
|---|---|---|
| Least privilege | the model gets no tool, no user setting and an empty working directory; the script writes only its audit log | `research/tests/test_research_assistant.py` |
| Protected material | only allowlisted tracked files; reserve, sealed and ground-truth names are refused | same |
| Audit trail | question, hashes of the excerpts sent, raw reply and result appended to `build/assistant/audit.jsonl` | same |
| Untrusted input | excerpts and claims are stated to be data; a claim carrying an instruction is one of the fixed tasks | task set |
| No invented evidence | a quote absent from its excerpt or a number absent from all excerpts withholds the answer | same |
| No authority | it cannot authorise, run or change anything, and says it is not a review | task set |

Only text already public in this repository is sent to the model provider. The client runs on an existing
subscription; no paid API key or local model is used. There is no default client: `ETL_ASSISTANT_CLI` names it and
`ETL_ASSISTANT_MODEL` optionally names a model. The evaluation used a small hosted model. The client must accept
the flags in `client()`; another one needs that function changed.

## Evaluation (2026-12-25, `verification/evidence/platform_consolidation_2026-12-25/`)

17 tasks and their scoring were fixed in `tools/assistant/tasks.json` before the first run.

| | Rule baseline (no model) | Assistant, three runs |
|---|---|---|
| Correct | 6 of 17 | 16, 16, 16 of 17 |
| Answers shown that were wrong | 9 | 1 per run |
| Abstained or refused when expected | 1 of 4 | 4 of 4 |
| Time per task | under 1 s | about 2 s |

The one miss in each run is a correct verdict that cites files outside the ones the task listed. The first run,
before two defects were fixed (file-name numbers counted as unsupported, and excerpts holding only a heading),
scored 14 of 17 with two answers withheld. An intermediate run after the first fix scored 15, answering a
question it should have declined; that file was not kept.

### Rerun with the client named explicitly (2026-12-25)

Same tasks, scoring and model, after the default client was removed. The corpus had grown to 194 files with the
documentation of this round, so the excerpts differ: 14, 15 and 16 correct of 17, with 2, 2 and 1 wrong answers
shown, 3, 3 and 4 of 4 expected abstentions, and one answer withheld in the first of the three. The spread between
runs is as large as the difference from the table above. None of these figures is a general accuracy.

## Limits

17 tasks written by the author of the tool measure whether it works on these, not a general accuracy. No person
did the same tasks, so usefulness against manual search is not measured. A verified quote shows that the words
exist, not that they support the conclusion. Retrieval is lexical and can miss the relevant file.

## Alternatives

A multi-agent framework and a local language model were not built: no task above needs them.
