# Unit proposals drafted from the synthetic pilots (2026-12-20)

Status: drafts for registration. None is in force: the registry (`research/registry_units.py`), the approved-unit list and the freeze state are unchanged, and no real source, store or log has been run.
Each text takes effect only when it is registered with a date and the approval is recorded; any real run additionally needs the freeze lift and a bound authorization record. The evidence behind each
item is a synthetic pilot, which supports design choices and does not support a detection claim.

## 1. Relational load: calibration amendment (to be registered before any relational run)

Evidence: `docs/roadmap/RELATIONAL_CALIBRATION_STUDY.md` (200 seeds per cell, synthetic).

Proposed changes to the registered rule of the relational load unit:

1. The clean calibration sample is the reference loads together with the clean validation loads (pooled), not the validation loads alone. At 40 loads this moved the mean clean false-alert rate from 0.135 to 0.078
   at a recall cost of 0.02 at the weakest severity.
2. A source enters the unit only with at least 100 clean calibration loads of one fixed size, or the load size is reduced until it does, the size being fixed from the table's row count before any score is read.
   A source that cannot reach 100 loads at the smallest registered load size stays out of the unit and is reported as such.
3. Every relational result reports the clean false-alert rate beside recall, with the share of runs above 0.10, and no result is called a detection result at the 5 percent budget.
4. The conformal threshold is the registered sensitivity analysis (it controls the rate at 0.026 to 0.042 at the price of weak-severity recall), reported beside the primary rule, never in its place.

Not decided: the smallest load size (the study used 100 rows) and whether natural orphan rates that drift over time need a different rule.

## 2. Event window: proposed definition

Evidence: `docs/roadmap/EVENT_WINDOW_UNIT_PILOT_2026-12-20.md` (simulated logs, 2 shapes, 10 seeds).

- Observation: all events of a log inside one consecutive time span, replayed in time order as successive loads. The span is fixed from the log's time range before any score is read; windows are not cut by a fixed
  number of events, because that makes the volume check degenerate (no false alerts, recall 1.00 for partial and duplicate loads).
- Mechanisms: partial load, duplicate load, stale window (replaced by the clean window 1, 3 or 10 windows earlier), schema drop (a column absent, or the activity column).
- Profile: event count, duplicate share, distinct cases, mean inter-event gap, missing share per attribute, and the activity shares.
- Rules: a binary rules detector alerts when a rule is violated (count outside the reference range, window identical to an earlier one, missing share above the reference maximum), without a quantile threshold;
  profile detectors use the 0.95 quantile of clean validation scores and report the achieved false-alert rate (0.075 to 0.111 at 20 validation windows).
- Minimum: 20 clean validation windows is a floor, not an adequate size; the calibration shortfall of the batch unit carries over.

## 3. Document batch: proposed definition

Evidence: `docs/roadmap/DOCUMENT_BATCH_UNIT_PILOT_2026-12-20.md` (simulated nested documents, 2 shapes, 10 seeds).

- Observation: consecutive documents of one collection in source order, closed on a time span or a count with stated variation.
- Mechanisms: partial load, duplicate load, stale batch, null spike (a key holds null) and schema drop (a key or a whole sub-document absent). A null is not an absent key; the profile carries both.
- Profile: batch size, duplicate share, mean present keys per document, absent share and null share per key, and category shares.
- Rules: a per-key rules detector needs a stated false-alert allowance per check; with many keys and one range check each the pilot gave a clean false-alert rate of 0.155.
- The profile must carry absence and null shares: detectors that see only value distributions missed key removals (recall 0.00 to 0.21).

## Authorization

Nothing here authorizes a run. The units stay proposed until registered; the unit executor still refuses real runs outside the approved units.
