# Rules versus models: four-condition comparison, registered protocol (2026-12-21)

Registered before any run of this comparison. Exploratory, injected faults on exposed tables; no
confirmatory claim, no hypothesis test, no multiplicity correction. The owner approved the design on
2026-12-21. Results are read as descriptive contrasts with 90 percent cluster-bootstrap intervals over
tables, the convention of the earlier exploratory studies.

## What is compared

| Condition | What it knows | Implementation |
| --- | --- | --- |
| Generic rules (GE-Generic) | Training rows only: non-null per column, quantile range (0.1 and 99.9 percent) per numeric column | Great Expectations suite fitted on the training rows (`ge_generic`) |
| Domain-oracle rules (GE-Domain-Oracle) | The complete clean table, including rows that later become test rows | `research/domain_rules.py` (`domain_oracle`): schema, allowed values, character-class formats, numeric ranges, nullability, uniqueness and keys, ordered numeric pairs |
| Learned, numeric only (ML-Numeric-Only) | Training rows, numeric columns, training medians for missing values | `numeric_only` representation |
| Learned, encoded (ML-Encoded) | Training rows, all columns: missing indicators, text frequency, unseen-value indicator, character-class format validity and frequency, non-alphanumeric share, length deviation, one-hot for at most eight levels, missing count, duplicate multiplicity | `encoded` representation |

A reference arm, the engine's own training-row constraint baseline (`train_constraints`), runs alongside.
Information is not equal across conditions: the oracle reads constraints from rows no other condition can
see, so every contrast that includes it is labelled an information-advantaged upper bound and is never
reported as a fair rule-versus-model result. The cost of obtaining the oracle's knowledge is not
measured here (see the human rule-cost protocol). The generic suite and the learned detectors share the
same training rows and cap. The two learned conditions differ only in representation, which isolates
preprocessing from detector design; the three detectors (isolation forest, k-nearest neighbours,
autoencoder) isolate detector design within a representation.

## Objectives, analysed separately

- **Equal resource.** Every fitted component sees at most 5,000 training rows (the rules are fitted on the
  same capped sample), runs at defaults without any search, single process, 900 s limit per run. The
  oracle fits nothing from training rows and is reported with its unequal information flagged. Identical
  configuration count is not claimed to mean fairness: the counts of fitted rows, search steps and seconds
  are reported per condition.
- **Best achievable within a stated search space.** Learned detectors are tuned label-free inside their
  bounded spaces (isolation forest and k-nearest neighbours extended spaces of eight configurations; the lean
  autoencoder space of four), uncapped; rules are uncapped. The result is the best found inside these
  spaces, never a global optimum. Five tables only (the largest is excluded for cost).

## Faults and data

Six fault types on the held-out partition, identical across conditions for a table and seed: scale (x30),
shift (4 standard deviations), disguised missing values, misaligned fields, invalid category (a code the column
never held), malformed format (one character replaced by `#`). Tables (exposed, clear of the protected
reserve, checked by the existing reserve test): `openml_40536`, `openml_981`, `openml_43642`,
`openml_43963`, `openml_46147`, `openml_46939` (the last only in the equal-resource study). Partitions are the
engine's registered partition by hash; faults 1 percent alert budget (registered profile). A fault type that
cannot be injected on a table (no text column with two levels) is recorded as not applicable, not as zero.
The faults are synthetic injections into real tables, not real ETL faults.

Specifications: `verification/evidence/rules-versus-models-2026-12-21/` (equal resource, a second owner seed
as replicate, best achievable). Run: `research/campaign_runner.py` at the registering commit in a clean
clone, raw outputs in the durable store.

## Quantities

Recall at the alert budget per run; failures and timeouts stay in the denominator with recall 0, with a
complete-pairs sensitivity. Share of false alerts, seconds per run, feature count after encoding. Contrasts
(first minus second, mean over tables of the mean over faults and detectors): representation effect
(encoded minus numeric only); domain knowledge (oracle minus generic rules, flagged unequal); detectors against
generic rules (each representation); oracle against encoded detectors (flagged unequal); generic against
training-row rules. Per fault type and per detector breakdowns are descriptive. Not measured: human effort,
real-world faults, streaming, other protocols.

## Limits stated in advance

Six tables are too few for a precise interval; contrasts below three tables are marked undetermined. The
oracle's constraints read the clean table, so range and allowed-value rules cannot misfire on clean test rows
by construction; in practice, rules written by hand by a person do. A duplicate-multiplicity feature is
computed inside each scored frame (label-free, transductive). Seed and replicate agree or they do not; both are
reported.

## Execution note (2026-12-21)

The first launch, at the commit that registered this protocol, was stopped after about five minutes: the
child process rebuilds its configuration from its command line, which did not yet carry the representation
and rule-set fields, so every run with a non-default condition was refused by the authorization check (290
refusals, 34 default-condition runs completed). No result was read or analysed. The command line was
completed and a test now checks that the rebuilt configuration has the authorized digest; the study was
rerun from the start at the fixing commit, which replaces the registering commit for execution. The
specifications and every analysis choice are unchanged. The first attempt is kept apart in the durable store.

## Source change after execution (2026-12-21)

After the runs, the sources of the encoded representation and the domain-oracle rules were refactored to
remove redundant arguments and to vectorise the per-row comprehensions, so that focused mutation testing
could be measured (`docs/thesis-remediation/evidence/focused-comparison-conditions-2026-12-21/measurement.json`).
The previous and the new implementation were compared with exact equality on the encoded features and on the
oracle violations and scores of the six tables of this study (the first 9,000 rows of each flat view) and on
synthetic tables, and they agree. One behaviour differs by construction: the duplicate-multiplicity feature
keyed rows by a hash of the values joined with a separator, so two rows whose values differ only in where a
separator character falls could collide; rows are now keyed by the tuple of values. No analysed table
contained such a pair, so no recorded result is affected, and no result was re-stamped or re-run.
