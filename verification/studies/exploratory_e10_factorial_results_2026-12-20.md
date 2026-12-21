# Results: factorial pilot of the detector families under equal and best-achievable resources (2026-12-20)

Registration: `verification/studies/exploratory_e10_factorial_2026-12-20.md` (design and analysis fixed before any run). Analysis: `verification/evidence/exploratory-e10-factorial-2026-12-20/analysis/factorial_report.json`
(`tools/factorial_analysis.py`, written after registration and before any pilot result was read). Raw runs and attempt logs: durable store `scientific-artifacts/exploratory_e10_2026-12-20_{main,seed2}/`. Exploratory; twelve exposed small tables; the
protected reserve was not opened.

## Completeness

1,080 of 1,080 planned main runs and 180 of 180 replicate runs completed; no failure, no timeout, no retry. Every contrast therefore uses all twelve tables (five in the replicate). The machine was shared with other campaigns, so seconds and memory are loaded-machine values.

## Reading the design before the numbers

On these tables (5,500 to 9,800 training rows) a cap of 5,000 rows removes only a part of the rows, so the equal-resource and the uncapped levels are close to each other by construction, and the study can only say that a mild cap does not change the comparison;
it cannot say what a hard cap would do (the fit-cap study covers that). The best-achievable level differs from the other two only for the learned detectors (eight configurations chosen without labels).

## Family contrasts (recall at the 1 percent budget; mean over the four injected arms; mean of each family's detectors; 90 percent cluster bootstrap over 12 tables)

| First minus second | equal resource | best achievable |
|---|---|---|
| classical (isolation forest, kNN) minus neural (autoencoder, VAE) | -0.167 (-0.208, -0.125), first is lower | -0.171 (-0.214, -0.126), first is lower |
| classical minus statistical rules (z-score, IQR) | -0.044 (-0.097, 0.004), no detectable difference | -0.023 (-0.080, 0.030), no detectable difference |
| classical minus constraint rule | -0.007 (-0.060, 0.043), no detectable difference | +0.010 (-0.047, 0.063), no detectable difference |
| neural minus statistical rules | +0.122 (0.062, 0.188), first is higher | +0.147 (0.074, 0.228), first is higher |
| neural minus constraint rule | +0.159 (0.093, 0.218), first is higher | +0.181 (0.100, 0.261), first is higher |

The family mean of the classical family is dragged down by isolation forest (mean recall 0.02 to 0.03 on these tables); with the best detector of each family instead of the mean, the classical family (kNN) is above both rule families (+0.059 over statistical rules, +0.165
over the constraint rule at equal resource; +0.092 and +0.195 best achievable) and still below the best neural detector (-0.058 equal, -0.047 best achievable). The conclusion therefore depends on whether a family is represented by its average detector or its best.

## Does the ranking change with the resource condition?

No. The difference between the best-achievable and the equal-resource contrast is small for every pair (classical minus neural -0.004, classical minus statistical rules +0.021 (0.009, 0.034), the others +0.017 to +0.025 with intervals that include zero), no pair of families changes reading
between the two comparisons, and the ranking of the individual detectors is identical (Kendall's tau 1.0 between capped and tuned): autoencoder 0.43/0.44, kNN 0.41/0.44, VAE 0.38/0.41 against the rules (z-score 0.36, constraint rule 0.21, IQR 0.18) and isolation forest 0.02/0.03.
The only effect of tuning is a small gain for the learned detectors at 1.6 to 2.5 times the cost (median seconds: classical 1.3 capped, 3.2 tuned; neural 12.9 capped, 20.3 tuned; statistical rules 0.44; constraint rule 0.15).

## Anomaly type and intensity

- The arm is the largest source of variation: sequential variance shares over the learned detectors (table effect removed) are arm 50 percent (44 to 58), family 19 percent (14 to 25), family-by-arm 5 percent (4 to 6), resource level 0.2 percent (0 to 0.7), family-by-level 0 percent, residual 25 percent.
- Scale faults are easier than shift faults for every family (scale minus shift: constraint rule +0.050, classical +0.090, statistical rules +0.197, neural +0.198), and higher intensity raises recall (scale 30 against 3: statistical rules +0.404, neural +0.375, classical +0.183, constraint rule +0.067;
  shift 8 against 2: neural +0.358, statistical rules +0.235, classical +0.217, constraint rule +0.133). The constraint rule benefits least from intensity: it is the family least sensitive to numeric magnitude.
- Per arm: on the registered fault the classical family is below the statistical rules (-0.102) and the neural family is clearly above both (+0.167, +0.327); on the shift-by-2 arm the constraint rule is ahead of the learned families (classical -0.069, neural -0.027 versus the rule); the ordering of families is not the same in every arm, which the pooled contrasts hide.
- Calibration stand-ins: area under the ROC curve gives the same ordering of classical against neural (-0.107); the false-alert share at the budget is higher for classical than neural (+0.233 at the same budget).

## Replicate

On the five smallest tables and the registered and shift-by-2 arms, a second owner seed gives the same sign for all ten contrasts (equal resource and best achievable): for example classical minus neural -0.148 against -0.142, neural minus statistical rules +0.118 against +0.113.

## What this supports, and what it does not

- Neural detectors (autoencoder, VAE) beat the rules at both comparisons on these tables, and the best classical detector (kNN) beats the rules but trails the best neural detector; isolation forest is the weak spot of the classical family here.
- Label-free tuning with eight configurations does not change any family ordering on these tables, the resource conditions are close by design, and the human cost of a domain-informed rule suite is not measured: the rules here are train-derived, so the study does not compare against a rule suite written by a domain owner.
- Twelve exposed small tables, two numeric fault operators, eight detectors, one network seed, CPU, shared machine. Exploratory: no test, no multiplicity correction, no statement about the protected reserve, natural anomalies or other fault families.
