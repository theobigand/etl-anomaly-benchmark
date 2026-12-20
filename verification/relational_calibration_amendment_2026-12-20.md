# Registered amendment: calibration of the relational load rule, for exploratory use (2026-12-20)

The owner approved this amendment on 2026-12-20. It applies to exploratory and calibration studies of the provisional relational load unit only. It is not in force for the confirmatory study, which is not authorized,
and it changes no registered confirmatory rule.

Evidence: `docs/roadmap/RELATIONAL_CALIBRATION_STUDY.md` (synthetic, 200 seeds per cell) and `docs/roadmap/RELATIONAL_NATURAL_ORPHAN_SOURCES_2026-12-20.md` (which sources carry natural orphans). The text below is the draft of
`verification/unit_proposals_2026-12-20.md`, section 1, registered without change of substance.

1. The clean calibration sample is the reference loads together with the clean validation loads (pooled), not the validation loads alone; the registered validation-only quantile stays as the comparison rule.
2. A source enters the unit with at least 100 clean calibration loads of one fixed size, or the load size is reduced until it does, the size being fixed from the table's row count before any score is read. A
   source that cannot reach 100 loads at the smallest load size stays out and is reported as such.
3. Every relational result reports the clean false-alert rate beside recall, with the share of runs above 0.10; no result is called a detection result at the 5 percent budget.
4. The conformal threshold is a sensitivity analysis reported beside the primary rule, never in its place.

Not decided, and therefore not part of the amendment: the smallest load size; whether natural orphan rates that drift over time need another rule (the exploratory study of 2026-12-20 measures drift and decides
nothing); any use of the rule in a confirmatory family.
