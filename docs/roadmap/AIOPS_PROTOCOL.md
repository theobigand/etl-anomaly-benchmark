# AIOps evaluation protocol (draft, exploratory) (#176)

Date written: 2026-11-29, before any AIOps result exists. Status: **draft, not approved**. This protocol is separate from the
frozen scientific benchmark protocols and amends none of them. It governs evaluation on operational telemetry only (the
synthetic scenarios of `INCIDENT_CATALOG.md`); no benchmark view is read and no benchmark detector is fitted. Until the owner
approves it (see Authorization) every result is a development check, not a scientific claim.

## Research questions (exploratory)

* **RQ1 detection.** With a fixed alert budget, how many injected incidents does each operational baseline detect, how late,
  and how many alerts are false?
* **RQ2 grouping.** Do the correlation rules turn many alerts and events into one record per injected incident (#181)?
* **RQ3 diagnosis.** How often does the diagnostic rank the injected cause or component first or within k, and how often does
  it abstain (#182)?
* **RQ4 modality.** Do telemetry features add detection value over the pipeline's own data-quality signals (#180)? Only if
  the scenario count supports a comparison.

No confirmatory hypothesis is stated: the scenario collection is small and synthetic, so claims are descriptive.

## Operational questions and evidence classes (added 2026-12-23, #356)

The system answers: what happened, when, which components, which condition may have caused it, how it spread, whether to
alert, what a person could safely check, and whether it could have been anticipated. Each evidence class is reported
alone: generated log corpora, synthetic operational scenarios, controlled failure injections, the project's own
operational telemetry (unlabelled unless an independent rule annotates it) and independently annotated real evidence
(none exists). False alerts and latency are reported with every detection figure. Remediation safety is structural: the
system only advises, abstention never advises a change, and no interface executes anything.

## Units of inference

| Claim | Unit | Never counted as independent |
|---|---|---|
| Detection, grouping | the injected incident (`scenario_id`) | log lines, events, spans, samples, failed attempts, alerts |
| Diagnosis | the injected incident | the several events of one incident, repeated runs of one scenario |
| Variants | a scenario family (kind and component) | seeds or parameter variants of one scenario as separate evidence |

Uncertainty is reported with the number of incidents behind it; intervals resample incidents, not events.

## Estimands and metrics

* Incident recall: detected incidents over injected incidents, with the denominator stated; missed incidents are listed.
* Alert precision and false alerts per day of operation at the stated budget; an alert is false when it matches no injected
  incident window.
* Detection delay: first alert time minus incident start, for detected incidents; undetected ones are reported as censored,
  never dropped.
* Grouping quality: one record per incident (purity and completeness against the manifest).
* Diagnosis: top-1, top-k, mean reciprocal rank, component identification, abstention rate and the rate of unsupported
  explanations; accuracy is always reported with coverage (the share of incidents with a diagnosis).
* Missing telemetry is a missing value, never a normal zero.

## Alert budgets

Each method is compared at the same budget, set before looking at results: a fixed number of false alerts per 1000 runs
(initially 5 and 20), tuned on the development scenarios only. Budgets are not changed after results are seen.

## Splits and leakage

Splits are chronological and scenario-held-out: a scenario family used to tune a threshold or train a model is never in the
test set, and features are point-in-time (`OPERATIONAL_FEATURES.md`). No random split of log lines. The detector reads only
`detector_view`; `evaluation_labels` is opened only by the evaluation step. The leakage audit (#177) must pass first.

## Baselines

Strong simple baselines are mandatory (#178): fixed thresholds, robust z-score and EWMA on duration and failure counts,
rule-based failure-class counts and, where scenarios allow, a classical supervised model, always described as supervised.
Sequence or deep models (#179) are only considered after a feasibility assessment and are always compared with the baselines.

## Limitations

Synthetic scenarios from a seeded generator, injected one fault at a time, on one machine: no claim of real-world incident
rates, no generalisation beyond the scenario families, no causal claim for a diagnosis (a ranked candidate is not a confirmed
cause). Results are exploratory.

## Authorization requirements

Before any use as a scientific claim, the owner must record (outside this file) an approval of: this protocol and its
alert budgets, the scenario collection and its size, the splits, and the metrics and reporting rules. Independent review is
recommended for the units of inference and the leakage rules. The experiment freeze of the benchmark stays active and is
unaffected. Nothing in this document is an approval, and no approval record exists yet.
