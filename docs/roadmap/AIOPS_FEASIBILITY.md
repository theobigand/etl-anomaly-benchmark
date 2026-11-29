# Feasibility of the conditional AIOps work (#179, #180, #183)

`research/aiops_feasibility.py` answers three questions from the data, on the seeded synthetic collection of
`INCIDENT_CATALOG.md` (every fault kind twice). A verdict is `feasible` only when its test passes; a documented negative or
inconclusive result is a valid outcome and is the result here.

| Issue | Question | Measured | Verdict |
|---|---|---|---|
| #183 failure prediction | does any incident have a precursor (an earlier failed or retried event of its component) in the 10 minutes before its first failure? | 12 incidents examined, 0 with a precursor | **unsupported** |
| #179 sequence and deep models | are there at least 10 incidents per fault kind to fit and validate a high-capacity model against its baselines? | 2 per kind | **not justified**; the baselines (`OPERATIONAL_BASELINES.md`) stay |
| #180 data-only against telemetry against hybrid | does the collection carry a data modality (data-quality events) at all? | 0 data-quality events | **not feasible** |

## Reading the results

* The synthetic faults start abruptly, so there is nothing to predict from; adding a precursor to the scenarios would be an
  artificially obvious scenario, which the issue forbids. A prediction study needs telemetry with real or realistically
  generated degradation, which needs its own authorized scenario design.
* Two incidents per kind cannot support training and validating a model more flexible than a threshold, and any comparison
  with it would be dominated by chance. More scenarios per kind would be needed first, and the collection is cheap to extend
  only after the AIOps protocol (`AIOPS_PROTOCOL.md`) is approved.
* The three-way comparison needs the pipeline's data-quality signals in the scenarios. The catalog has none, so only the
  telemetry configuration exists; no superiority claim is made.

These are statements about the current synthetic collection, not about real operations. Nothing here approves or runs a
scientific evaluation.
