# Operational reliability plan: detector under workload change and diagnostic abstention (#491, #492)

Status: recorded on 2026-12-24, **before** any of the evaluations it describes. Engineering development checks on the
simulator; not a scientific campaign, not authorization for one, and no amendment of
[AIOPS_PROTOCOL](AIOPS_PROTOCOL.md): the alert limits (5 false alerts per 1,000 healthy runs, 5 % of healthy runs
flagged), the recall floor of 0.80 and the other qualification requirements are unchanged. The owner approved this
milestone and these limits on 2026-12-24. The reserved families are not implemented or generated.

All earlier results, including every test and transfer pool already inspected, are known development evidence.

## 1. One round, then stop

Each study below runs **once** with the candidates listed here. No candidate, parameter or criterion is added after its
evaluation pools have been scored. If nothing meets the requirement, the negative result is recorded and the system stays
advisory. A defect in the code that runs a study is fixed and the fix is reported; it is not a reason to add candidates.
Budget: local CPU, at most 2 hours of wall time for both studies.

## 2. Detector study

**Data** (development families, new seeds; one period is 240 runs): fitting 200 periods (normal workload); calibration
200 periods; selection 100 periods for each of the five conditions (normal, sudden, gradual, temporary, recurring);
evaluation 300 periods for each condition. Seeds 7001001 (fitting), 7001002 (calibration), 7001011–15 (selection),
7001021–25 (evaluation), 7001031–35 (transfer families, descriptive only).

**Late-start view.** Methods that estimate a baseline from the period itself can profit from the fact that the simulator
never starts an incident in the first 20 runs. Every selection and evaluation pool is therefore also scored with the
leading runs of each faulty period removed, so that the first incident starts two runs after the data begins.

**Candidates** (30, each calibrated on normal workload only and on all five conditions, 60 configurations):

| Family | Search space |
|---|---|
| Baselines retained | written rules; logistic regression; boosted trees |
| Exponentially weighted z-score | smoothing 0.1, 0.3, 0.6 |
| Rolling robust baseline (median of the past window) | window 30, 60, 120; smoothing 1.0, 0.5 |
| Adaptive normalisation: silent warm-up, then a forgetting baseline updated only on quiet runs | warm-up 20, 40; half-life 30, 90 |
| Workload-conditioned threshold (rules or exponentially weighted score divided by the load ratio) | exponent 1, 2 |
| Residual detection (processor against warehouse latency, processed against delivered rate) | smoothing 1.0, 0.5 |
| Drift-aware calibration (score divided by the recent quiet level) | window 60, 120; on exponentially weighted or residual score |
| Logistic regression on rolling-normalised signals | window 60, 120 |
| Logistic regression and boosted trees on residual signals | fixed |

The residual and load-conditioned candidates are designed knowing how the simulator produces a workload change (load and
platform speed). A success of theirs would carry that knowledge and is reported with it.

**Calibration** is unchanged: the lowest threshold within half of each alert limit on the calibration periods.

**Selection**, on selection periods only: a configuration is eligible when it meets every qualification requirement on
all five conditions, in the full and the late-start view. Among eligible ones the highest minimum recall wins, then the
fewest false alerts. Only that configuration can be reported as qualifying. With none eligible, the configuration with
the highest minimum recall among those within both alert limits everywhere (or else with the fewest failed requirements)
is evaluated as a description, and cannot qualify.

**Evaluation:** the selected configuration, the three retained baselines and the best selection configuration of each
family. Reported per condition and view: recall, precision, false alerts per 1,000 healthy runs, share of healthy runs
flagged, alert volume, median delay, milliseconds per run, intervals resampling periods. The selected configuration
qualifies only if it meets every requirement on all five evaluation conditions in both views.

**Adaptation rules.** Every score at run `t` uses runs up to `t` only. No candidate reads a label, an incident time or a
family. Online baselines start from the fitting reference or from the period's own past.

## 3. Diagnostic abstention study

Serving detector: the written rules (unchanged). Component answers come from the dependency-graph method; an abstention
rule decides whether to name the component.

**Data:** training 200 periods (seed 7002001), validation 200 (7002002), evaluation 300 development periods (7002011) and
200 transfer periods (7002012, descriptive), normal workload.

**Candidates** (144): own signals of the named component required (1 or 2; a component is never named from downstream
consequences or missing telemetry alone); a signal counts as moved when anomalous on 2 of 3 consecutive runs or on any 2
runs of the window; margin between the two best 0.1, 0.2, 0.3; minimum score 0, 0.25, 0.4; calibrated probability that
the answer is correct (logistic regression on score, margin, number of moved signals, own signals and peak, fitted on
training alerts including false ones) not used, or at least 0.5, 0.7, 0.9.

**Selection**, on validation only: among rules naming at least half of the identifiable incidents, the fewest wrong or
baseless names (wrong component on an incident, or any name on a false alert) per case; then the most correct names.

**Adoption:** the rule replaces the current one only if, on the evaluation periods, the share of given names that are
right (false alerts count as wrong) is higher than without the rule with a paired 95 % interval excluding zero, and it
still names at least half of the identifiable incidents. Random abstention leaves that share unchanged, so this shows
whether abstaining removes wrong answers and not only answers.

Reported: accuracy counting abstention as a miss, coverage, confidently wrong, names given on false alerts, abstention on
unidentifiable incidents; initiating component, fault type, affected components, propagation edges and several causes
stay separate tasks.

## 4. Live drills

After the rule is frozen: five independent repetitions of the seven faults, each with fresh broker and database
containers and its own healthy baseline. Counts per fault are reported as counts. They describe these injections on this
machine, not operational rates.

## 5. Prediction

No further optimisation. Results are reported in three separate classes: forecast before the cause starts, early
detection after the cause starts and before the service is affected, and ordinary detection.
