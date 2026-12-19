# Relational load unit: amendment and dry run (approved 2026-12-19, exploratory use only)

The owner approved the `relational_load` unit as a registered exploratory unit for relational sources, separate from the temporal batch protocol and never pooled
with it. This is an approval for exploratory use; it does not make the unit a confirmatory design.

## Definition

- Observation: a load of consecutive child rows of one declared key, in file order (the file order is not a load time).
- Truth: rows with an injected unresolved reference (`research/relational_faults.py`); natural orphans are part of every load and are never labelled faulty.
- Detector input: the orphan share of the load. Rule: threshold at the 95th percentile of the orphan shares of the clean validation loads; a load alerts when its
  share is strictly above it.
- Metrics: recall on faulty loads and the false-alert rate on clean test loads, both reported.
- Code: `research/relational_units.py` (`relational_cells`), tested on synthetic tables; the declared keys of 32 relational views were recomputed
  (`verification/evidence/dataset_registry_v2/relational_keys.json`).

## Dry run (synthetic tables, five registered seeds, injected-orphan levels 0, 1 and 2)

Evidence: `verification/evidence/relational_load_dry_run_2026-12-19/dry_run.json` (`tools/relational_load_dry_run.py`). The unit runs end to end and is
deterministic. With no natural orphans the threshold is zero, recall is 1.0 and the false-alert rate 0.0 at every level. With a steady 3 percent natural orphan
share the mean threshold is 0.044, recall stays 1.0, but the false-alert rate on clean test loads is 0.42 to 0.47.

## Limit the dry run exposes

The label-free threshold does not hold the 5 percent budget when natural orphans exist: with loads of a few dozen rows and a handful of validation loads, the
95th percentile of a noisy share is unstable, so a clean test load exceeds it far more often than 5 percent of the time. Recall values from this unit must
therefore never be read without the achieved false-alert rate beside them, and no real-source result may be called a detection result at the 5 percent budget.
A sweep on one 24,000-row table with a 3 percent natural orphan share (same file, `validation_sweep_24000_rows_3_percent_natural`) shows the cause is the
number of validation loads: with 8 validation loads (40 loads) the clean false-alert rate is 0.25, with 20 it is 0.06, with 40 it is 0.07 and with 80 it is 0.01. The registered
design for any real-source run therefore needs at least 20 to 40 validation loads (100 to 200 loads of a source, loads of at least 60 rows) and must report the achieved rate; a source too small for that
stays out of the unit. One table, five fault seeds: this is a pointer to the design requirement, not an estimate of the rate.

## Authorization

No real source was run. A real-source exploratory run needs its own registered panel, authorization record and scope binding.
