# One documented processing fault at a second producer: QWI wage-record imputation, 2020 (#521)

Registered before any QWI file of the releases below was downloaded. The owner approved the design on 2026-12-28.
**An isolated incident, read retrospectively. It cannot support a comparison of detector families, and the existing
eligibility thresholds for such a comparison are unchanged.**

## The record

US Census Bureau, *Quarterly Workforce Indicators: Data Notices* (notice for R2024Q4): a processing error made several
states, Michigan and North Carolina, use imputed wage records in recent production quarters including R2024Q4, giving
fewer separations in 2020Q1 and higher employment in 2020Q2; R2025Q1 processing corrects it.

**Michigan only.** North Carolina's R2025Q1 also relocates state-government jobs, so its correction is confounded.

## Files and cells

`qwi_mi_sa_f_gc_ns_op_u.csv.gz` as published in: the faulty release R2024Q4; the corrected release (R2025Q1, or the
earliest later one retrievable); and the previous release R2024Q3. Sources: the Census server where the release is
still there, otherwise the Internet Archive's copy of the Census URL. **If the faulty or a corrected release cannot be
retrieved, the incident is recorded as documented but not evaluable.** A cell is a county, sex, age group and quarter.
Stated targets: separations (`Sep`) in 2020Q1 and employment (`Emp`) in 2020Q2.

## Questions

1. **Is the stated fault visible cell by cell?** Share of cells whose corrected value differs by more than 0.1%, and
   the median relative change, for each target and for the same measure in every other quarter. Visible if the targets
   move in the stated direction and more than the 95th percentile of other quarters.
2. **Would a check available at publication have seen it?** (a) Reconciliation of R2024Q4 with R2024Q3: rank of the
   target quarter among all quarters by share of cells disagreeing above 0.1%. If R2024Q3 already carried the fault
   (targets agree between R2024Q3 and R2024Q4 but not with the corrected release), history cannot see it, and that is
   the result. (b) Within R2024Q4 alone: rank of the target quarter by median absolute change from the same quarter a
   year earlier. **Found** means the target quarter ranks in the top 5% of quarters.

Later releases change other things as well, so a difference between releases is not by itself the fault. No claim
beyond this incident follows.
