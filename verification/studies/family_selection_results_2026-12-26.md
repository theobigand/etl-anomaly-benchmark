# Detector families chosen outside the test table: results (issue #525, 2026-12-26)

Protocol `docs/roadmap/FAMILY_SELECTION_PROTOCOL_2026-12-26.md` (committed at `79d7bfac`, before
computation). Full table: `verification/evidence/family_selection_2026-12-26/report.json`.
Reanalysis of stored runs; exploratory; 25 OpenML tables; injected scale and shift faults; defaults;
recall at a 1% budget.

| Scheme | Rules | Classical | Neural | Rules minus classical | Classical minus neural |
|---|---|---|---|---|---|
| family average | 0.273 | 0.208 | 0.397 | +0.065 (+0.020 to +0.112) | -0.189 (-0.237 to -0.140) |
| fixed representative | 0.349 | 0.016 | 0.453 | +0.333 (+0.255 to +0.415) | -0.437 (-0.542 to -0.336) |
| nested, within panel | 0.349 | 0.521 | 0.508 | -0.172 (-0.238 to -0.107) | +0.013 (-0.058 to +0.080) |
| external UCI pool | 0.197 | 0.444 | none | -0.247 (-0.345 to -0.148) | none |
| retrospective best (diagnostic) | 0.364 | 0.542 | 0.569 | -0.179 (-0.236 to -0.120) | -0.027 (-0.073 to +0.020) |
| nested, two members per family | 0.349 | 0.332 | 0.441 | +0.017 (-0.024 to +0.058) | -0.109 (-0.154 to -0.067) |

## Readings

- **The sign of rules against classical detectors depends on how a member is chosen.** Averaging or
  naming isolation forest puts rules ahead; choosing the member on other tables puts classical
  detectors ahead. The pool picks nearest neighbours and IQR.
- **The fixed representative is a poor test of a family.** Isolation forest recalls 0.016 on these
  faults at 1%; naming it is a choice that decides the contrast.
- **Family size matters.** With two members each, nested selection finds no rules to classical
  difference; the classical advantage comes partly from having seven members to choose from.
- **Classical against neural** is near zero under nested selection with all members and favours the
  neural family under the other schemes. Neural defaults cost far more: median stored run 3.5 s for
  the autoencoder and 22 to 47 s for the other five, against under 2 s for rules and classical.
- The complete-cells sensitivity changes no sign. Two runs are missing (LUNAR on `openml_46430`,
  timeouts) and count as recall 0 in the primary analysis.
- **Registered operator** (ten-fold scale, the arm the thesis reports first): rules minus classical is
  +0.188 (0.120 to 0.260) for averages, +0.583 for the fixed representative, -0.001 (-0.044 to
  0.056) nested, -0.023 (-0.050 to 0.001) external and -0.047 (-0.079 to -0.019) for the retrospective
  best. An earlier version of this record called this arm a label proxy; that was wrong.
- **Per table and cost.** The report keeps every table's value under each scheme. Charging the two
  LUNAR timeouts at the 900 s limit raises its mean run from 107 to 119 s; no other member has a
  run without a result.

Not matched: the neural family has no external pool; defaults are not equal effort; both pools are
injected faults on tabular data. No claim that one family is better in general.
