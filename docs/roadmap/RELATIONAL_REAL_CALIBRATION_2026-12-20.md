# Exploratory calibration of the relational load rule on real sources (2026-12-20)

Registration: `verification/studies/relational_real_calibration_2026-12-20.md` (committed before the run, with one amendment made after a crash and before any result). Amendment of the rule registered for
exploratory use: `verification/relational_calibration_amendment_2026-12-20.md`. Tool: `tools/relational_real_study.py`. Records: `verification/evidence/relational-real-calibration-2026-12-20/analysis/
{results,summary}.json` (copied with a manifest entry to the durable store, `relational_real_calibration_2026-12-20/`). The run is gated by the scope registry (purpose `calibration`, frozen panel of 15 keys, exposure
ledger, authorization record). Evidence class: exploratory real-source calibration; not a detection result, not confirmatory.

## What was run

15 real keys in three source families (ten StackExchange sites, four federal campaign finance keys, one grants key), natural orphan shares from 0.3 to 29 percent. For each key, 40 and 100 loads of consecutive
child rows in file order (40 percent reference, 20 percent validation, 40 percent test), orphans injected in 30 percent of the test loads at two severities, four threshold procedures at the 5 percent budget,
20 seeds per cell. No key failed. The loads of 100 means 60 reference and validation loads, so this study does not test the amendment's floor of 100 clean calibration loads (it would need about 170 loads
in total); that remains untested on real sources.

## Results (means over keys; seeds vary the fault placement only)

Clean false-alert rate (the nominal rate is 0.05):

| Loads | Registered (validation quantile) | Pooled quantile | Conformal | Binomial bound |
|---|---|---|---|---|
| 40 | median 0.20 (0.00 to 0.88); 4 of 15 keys at most 0.10 | 0.27 (0.00 to 0.88); 2 | 0.20 (0.00 to 0.82); 6 | 0.57 (0.00 to 1.00); 1 |
| 100 | median 0.12 (0.00 to 0.76); 5 of 15 | 0.22 (0.00 to 0.78); 4 | 0.14 (0.00 to 0.76); 4 | 0.52 (0.00 to 0.92); 2 |

Recall at the first severity level is 1.00 at the median key for every procedure; in the keys where the clean false-alert rate is lowest (the threshold is highest), recall at level 1 falls (astronomy 0.00, beer 0.13
to 0.47, ham 0.32 to 0.38 under the registered rule) and recovers at level 2.

## Findings

- No procedure holds the clean false-alert rate near 0.05 on these sources. The rates are far above nominal for most keys, and the synthetic study's rule of thumb (pooled or conformal calibration controls it)
  does not transfer: the pooled quantile is worse than the registered rule here (median 0.22 against 0.12 at 100 loads), conformal is about equal to it, and the binomial bound alarms on about half of the clean loads.
- The cause is drift of the natural orphan share in file order, which no calibration sample from earlier loads can anticipate. Examples (mean orphan share, validation loads against test loads): coffee 0.049
  against 0.204; gardening 0.047 against 0.086; the federal committee-to-candidate links 0.004 against 0.041 to 0.043. The rank correlation between the relative drift and the registered rule's false-alert
  rate across keys is 0.53 (40 loads) and 0.54 (100 loads), a descriptive figure over 15 keys that are not independent (ten are one family).
- Sources whose natural rate is nearly constant between validation and test loads are where the registered rule comes closest to nominal (economics 0.07, ham 0.11, 3dprinting 0.11 at 100 loads), but stability
  is not sufficient: earthscience (0.172 against 0.179) still has 0.30, because the share varies between individual loads. Nothing in label-free data says in advance which sources behave well.
- More loads help modestly (the registered median falls from 0.20 to 0.12).
- The load order is file order because these tables have no load time; whether time-ordered real loads drift less is not tested.

## What this changes

The calibration amendment for exploratory use stands as registered, but its premise (pooled calibration reduces false alerts) is not supported on real sources, and the synthetic validation of the rule
overstates what it delivers when the natural orphan rate drifts. The unit should not be promoted to a confirmatory unit on this evidence. A rule that conditions on a drift-aware reference (the most recent loads
only, or a rolling window) is a defensible next study, to be registered separately.

## Limits

Three source families, one of them ten keys of one curator and schema; file order, not load time; a fixed fault share and two injection severities; four threshold procedures only; no learned detector; calibration
on 24 to 60 loads; seeds vary only the fault draws, so the false-alert rates have no sampling uncertainty over data. Natural orphans are not labelled, which is what makes them false alerts here; if some are errors
worth catching, the false alerts are partly true positives of another kind.

## Paper, slides, Explorer

Not changed in this cycle: the paper's relational section cites the synthetic calibration study; the real-source finding contradicts its practical reading and will be added with the next deliverables update.
