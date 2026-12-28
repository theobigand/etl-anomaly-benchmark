# One documented processing fault at a second producer: QWI, Michigan, 2020 (#521, 2026-12-28)

Protocol `docs/roadmap/LEHD_INCIDENT_PROTOCOL_2026-12-28.md`, committed before any of the three files was downloaded.
**One incident, read retrospectively.** Releases R2024Q3, R2024Q4 (faulty) and R2025Q1 (corrected) of
`qwi_mi_sa_f_gc_ns_op_u`, from the Internet Archive's copies of the Census URLs; hashes in
`verification/evidence/lehd_incident_2026-12-28/report.json`.

The Census Bureau's data notice states that a processing error made Michigan and North Carolina use imputed wage
records, lowering separations in 2020Q1 and raising employment in 2020Q2.

| | Separations, 2020Q1 | Employment, 2020Q2 |
|---|---:|---:|
| cells (county, sex, age group) | 2,264 | 2,268 |
| cells changed by more than 0.1% in the corrected release | 96% | 96% |
| median change, corrected over faulty | **+9.9%** | **-2.4%** |
| 95th percentile of other quarters: share changed; median change | 80%; 0.0% | 84%; 0.2% |

**The stated fault is visible cell by cell**, in the stated direction and only in the named quarters (question 1 met).

**History could not see it** (question 2a). The target quarter ranks 10th and 14th of 85 by share of cells that differ
between R2024Q3 and R2024Q4: not found. The median difference between those two releases in the target quarters is
zero, and between R2024Q3 and the corrected release it equals the correction (post hoc,
`producer_replication_2026-12-28/posthoc.json`): the previous release already carried the fault.

**The within-release check says nothing about the fault** (question 2b). By change from a year earlier the target
quarter ranks 1st and 2nd of 81, which meets the registered definition of "found". It ranks exactly the same in the
corrected release: the check sees the pandemic. The registered definition lacked a specificity condition. For
separations the faulty value moved *less* from the year before (0.42) than the corrected one (0.59), so the fault made
the quarter look more ordinary.

**What this adds.** A second producer with a documented processing fault and recoverable faulty and corrected values,
beside the PUDL incidents. It is one incident: it does not meet the thresholds for a comparison of detector families
(five incidents, none above 60% of cells), which are unchanged, and no family is ranked. Later releases also
re-estimate history, so a single cell's difference is not by itself the fault. North Carolina was left out because
the same release relocates its state-government jobs.

## Amendment, 2026-12-28: what "faulty" means here

The producer attributes one processing fault to the named measures and quarters. It does not certify each cell.
A later release also re-estimates history, so the 96% of cells that change include ordinary revision: in other
quarters the 95th percentile of the share of cells changed is 80 to 84%. What separates the named quarters is the size
and direction of the median change (+9.9%, -2.4%, against 0.0 to 0.2%). No cell is treated as verified ground truth.
