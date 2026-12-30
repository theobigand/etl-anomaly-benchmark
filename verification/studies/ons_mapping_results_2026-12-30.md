# Relations read from the producer's tables (2026-12-30)

Protocol `docs/roadmap/ONS_MAPPING_PROTOCOL_2026-12-30.md`, committed with the mapping before the run (commit
7bd33992). Output `verification/evidence/ons_mapping_2026-12-30/report.json`. **Retrospective and exploratory:** every
incident had been read before. No change was made to the protocol, the mapping or the code after the results.

The tables mapping kept 5,001 relations and removed 102 that the producer's reference table contradicts.

## Coverage and why relations fail (51,668 wrong values)

| Mapping | Covered | Relation broken | Every relation preserved | No relation |
|---|---:|---:|---:|---:|
| Titles | 26,980 (52.2%) | 1,071 | 25,909 | 24,688 |
| Tables | 3,013 (5.8%) | 153 | 2,860 | 48,655 |
| Both | 27,745 (53.7%) | 1,096 | 26,649 | 23,923 |
| Both, screened on history | 27,439 (53.1%) | 690 | 26,749 | 24,229 |

- **Mappings were not the main cause of misses.** The tables add 765 covered values that titles lack; 740 of them
  preserve the relation and 25 break it.
- **Under both mappings together,** 51.6% of wrong values keep every relation true, 46.3% take part in none and 2.1%
  break one.
- **The tables mapping is far narrower.** Most title coverage is the quarters-to-year sum of series that the six
  reference files do not show; 883 values broken under titles are uncovered under tables.

## Measures, mean over incident clusters

| Arm | Recall | False alerts | Precision | Localisation |
|---|---:|---:|---:|---:|
| **Complete population (32 units)** | | | | |
| Titles check | 0.077 | 0.0118 | 0.019 | 0.017 |
| Tables check | 0.044 | 0.0070 | 0.007 | 0.038 |
| Both check | 0.094 | 0.0179 | 0.010 | 0.018 |
| Screened check | 0.044 | 0.0007 | 0.064 | 0.026 |
| Classical, no residuals | 0.096 | 0.0105 | 0.016 | 0.016 |
| Classical, title residuals | 0.122 | 0.0106 | 0.019 | 0.022 |
| Classical, table residuals | 0.100 | 0.0108 | 0.014 | 0.015 |
| **Common covered values (8 units, 2,248 values)** | | | | |
| Titles check | 0.257 | 0.0277 | 0.014 | 0.029 |
| Tables check | 0.250 | 0.0043 | 0.033 | 0.150 |
| Classical, no residuals | 0.060 | 0.0078 | 0.006 | 0.007 |
| Classical, title residuals | 0.132 | 0.0098 | 0.012 | 0.014 |
| Classical, table residuals | 0.168 | 0.0086 | 0.010 | 0.007 |

| Contrast (95% cluster bootstrap) | Complete | Common covered |
|---|---|---|
| Tables minus titles check, recall | -0.033 [-0.117, 0.032] | -0.007 [-0.019, 0.000] |
| Tables minus titles check, false alerts | -0.0049 [-0.0088, -0.0009] | -0.023 [-0.029, -0.017] |
| Screened minus unscreened check, recall | -0.049 [-0.107, -0.002] | -0.132 [-0.381, 0.000] |
| Screened minus unscreened check, false alerts | -0.017 [-0.025, -0.010] | -0.027 [-0.035, -0.018] |
| Table residuals minus none, classical recall | 0.004 [-0.017, 0.028] | 0.108 [0.000, 0.257] |
| Table minus title residuals, classical recall | -0.022 [-0.058, 0.008] | 0.036 [-0.006, 0.114] |
| Tables check minus classical without residuals, recall | -0.052 [-0.144, 0.034] | 0.190 [0.000, 0.444] |

Fault specificity rests on only two units for the checks and is not interpreted.

## Expectations

1. Tables cover more for labour and turnover releases: **barely** (7 labour and 6 turnover values against none).
2. Tables flag fewer unchanged values: **held**.
3. Most newly covered values preserve their relations: **held** (740 of 765).
4. History screening lowers false alerts and costs little recall: **half refuted**; it cuts false alerts by an order of
   magnitude and roughly halves the check's recall.

## Limitations

- The reference files are of the current vintage and do not show every series; chained-volume consumer trends tables
  were not among them, so the tables mapping misses sums that the titles rightly assign.
- Sector-account relations follow the classification codes; those without table values to test them are unchecked.
- One producer, labels from differences between releases, incidents read before.

## Addition after the results: is a violation specific to the fault?

Post hoc and descriptive (`tools/ons_attribution.py`, `ons_attribution_2026-12-30/report.json`).

| Mapping | Broken, holds when corrected | Broken in both files | Specific share of all wrong values |
|---|---:|---:|---:|
| Titles | 795 | 276 | 1.5% |
| Tables | 115 | 38 | 0.2% |
| Both | 802 | 294 | 1.6% |
| Both, screened on history | 631 | 59 | 1.2% |

A quarter of the violations under both mappings are not evidence of the fault. Localising the erroneous term is a
separate question, measured above as localisation and weak on the complete population. "No relation" means none
among those evaluated: the tables are current editions, obtained retrospectively and showing part of each release, so
the counts do not describe what complete metadata available at publication would cover.
