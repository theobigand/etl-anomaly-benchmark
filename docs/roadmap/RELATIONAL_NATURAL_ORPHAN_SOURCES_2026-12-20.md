# Where natural orphans exist: what the relational calibration question can be tested on (2026-12-20)

The label-free rule of the relational load unit is calibrated on the orphan shares of clean loads, and the calibration study (`RELATIONAL_CALIBRATION_STUDY.md`) found its false-alert control depends on the natural
orphan rate and on the number of validation loads. A real-source calibration study therefore needs sources with natural orphans. `tools/relational_orphan_inventory.py` counts them from the recorded relation
counts of the view manifests; no table is opened (`verification/evidence/relational_orphan_inventory_2026-12-20/inventory.json`).

## Result

- 189 declared keys in 37 relational views (one polymorphic key the unit does not model is left out). 163 keys have no natural orphan at all (their threshold is zero and the rule is trivial), 8 are below 0.1 percent, 16 lie between 0.1 and 30 percent, 2 are above.
- A key is usable for a calibration study with at least 2,400 references (100 loads of 24 rows) and a natural share between 0.1 and 30 percent: 15 keys, in only three views and three source families: the
  federal campaign finance tables (four keys), the StackExchange sites (ten keys, one source family, the votes-to-posts key of each site) and a grants table (one key).
- The 29 transit feeds registered on 2026-12-19 have no natural orphan on any relation, so a run on them exercises the injection and the load mechanics and gives a false-alert rate of zero by construction. They
  widen the set of sources for the unit but cannot answer the calibration question.

## Consequence

The calibration question can be tested on at most three source families, which is exploratory evidence only (no inference across sources) and, for the votes-to-posts keys, a single curator and a single schema. The
drafted amendment (`verification/unit_proposals_2026-12-20.md`, section 1) is therefore justified by the synthetic study and not by any real source, and any real calibration run would be a descriptive study of three
families with its own panel, exposure ledger and authorization record. Sources with natural orphans of moderate rate are the acquisition target for the relational stratum (a different target from more clean relational
sources): public tables with referential gaps, for instance procurement awards against suppliers or contributions against committees.

## Limits

Counts come from recorded manifests built when the views were registered; the share is the share of references, not of loads, and the orphan rate can vary between loads (the calibration study's harder case).
