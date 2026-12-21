# Focused mutation run on the code changed by the detector-evaluation milestone (2026-12-20)

Development feedback, not a certification: this is not the governed mutation campaign, it does not bind a policy record to source, test and tool digests, and it does not change the certification status of any module. It exercises the functions this milestone added or changed, with the
tests that cover them, to find weak assertions before the study results were relied on.

Setup: mutmut 3.8.0 in a clean copy of the working tree on the case-sensitive volume (`/Volumes/etlcs/mutx/focus`, outside the repository), the project environment (Python 3.11.17, numpy 2.4.6, pandas 3.0.6, torch 2.14.1), the tests `research/tests/test_fit_cap.py`,
`test_campaign_runner.py`, `test_unit_executor.py`, `test_unit_executor_amendments.py`, `test_engine_tuning.py`, `test_protocol_engine.py` and `tests/test_autoencoder.py`. Functions mutated: `protocol_engine.evaluate_data`, `unit_executor.validate_config`, `campaign_runner.expand` and `config_for`,
`engine_tuning.configurations`, `run_trial`, `select` and the `Tuned` methods, and the `ReconstructionModel` constructor and `layers`.

| Run | Mutants | Killed | Survived |
|---|---:|---:|---:|
| First (583 mutants of the training-cap path: `evaluate_data`, `validate_config`, `expand`, `config_for`) | 583 | 528 | 55 (20 in the new fit-cap code) |
| Second, after strengthening the tests (all functions listed above) | 1,032 | 987 | 45 |

The first run found weak assertions in the new fit-cap code: the equality boundary of the cap (a cap equal to the training rows must keep the order and not resample), the seeded sample, the smallest accepted cap and the refusal messages. The second run, after new tests, left none of the new fit-cap code alive
and killed the mutants of the neural tuning additions (time-limit default, checkpoint key and use, convergence flag of a failed trial, autoencoder defaults).

The 45 survivors are: 38 in `evaluate_data` outside this change (default arguments, error messages of earlier checks, deep-copy and keyword-argument forms, integrity-check comparisons; pre-existing and disclosed, not addressed here), and 7 equivalent mutants in the changed code (`float("INF")`
for `float("inf")`, `dtype=None` on arrays that are already float, `index=None` for `index=False` in a hash, `or` for `and` in a branch whose result is only used when the other operand is true, and two zero-guards of the cost-aware rule that no test input reaches). They are reviewed as equivalent by reading, not by execution, and
are not approved into the governed equivalence file.

## Addendum 2026-12-21

The learning-rate and bottleneck options of the autoencoder moved out of the library source into `research/engine_tuning.py`, so the mutants of `ReconstructionModel` listed above no longer exist; the equivalent classes (`TunableReconstruction`, `TunableAutoencoder`) were mutated again with the new explorer module `research/site_studies.py` (record `docs/thesis-remediation/evidence/focused-site-studies-2026-12-21/measurement.json`): 1,248 mutants, 1,210 killed, 38 survived; site_studies alone 1,162 eligible, 1,134 killed (97.59 percent, threshold 90 for level L2). Eight of the survivors are in the new tunable classes (default-argument and attribute-initialisation forms, not reviewed as equivalent).
