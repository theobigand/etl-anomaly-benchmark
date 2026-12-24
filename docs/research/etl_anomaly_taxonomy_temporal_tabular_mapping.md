# Mapping to temporal and tabular taxonomies, 2026-12-24

Issue #310. Model-assisted desk reading; not an independent review and not a validation of the
taxonomy. It complements `etl_anomaly_taxonomy_external_mapping.md` (Catalog of Data Errors and
pipeline root causes). Entries: `etl_anomaly_taxonomy_temporal_tabular_mapping.json`; checks:
`research/tests/test_taxonomy_mapping.py`.

## Sources and reading depth

- **classic_tabular**: Merged comparison of Rahm and Do 2000, Kim et al. 2003, Mueller and Freytag 2003, Oliveira et al. 2005 and Barateiro and Galhardas 2005, as tabulated in Gschwandtner et al. 2012, Table 1. Read: secondary: the merged table and section 2 read in full in the authors' copy; the five taxonomies were not coded from their own texts (Rahm and Do pages 1 to 5 read earlier).
- **time_oriented**: Gschwandtner, Gaertner, Aigner and Miksch 2012, A taxonomy of dirty time-oriented data, Tables 2 to 4 (problems with a time-specific form). Read: tables and section 3 read in the authors' copy (layout-preserving text extraction; the per-column marks of the tables were not used).
- **series_outlier_types**: Lai, Zha, Xu, Zhao, Wang and Hu, Revisiting time series outlier detection: definitions and benchmarks, NeurIPS 2021 datasets and benchmarks. Read: sections 3 and 4.1 of the proceedings copy.
- **tabular_anomaly_types**: Han, Hu, Huang, Jiang and Zhao, ADBench, NeurIPS 2022, arXiv 2206.09426, the four synthetic anomaly types. Read: the definitions of the four types (section on synthetic anomalies).

## Counts

| Mapping | Entries | Exact | Partial | Related | Missing | Out of scope | Exact or partial with an implemented operator |
|---|---:|---:|---:|---:|---:|---:|---:|
| classic_tabular | 30 | 8 | 15 | 4 | 2 | 1 | 23 |
| time_oriented | 28 | 1 | 15 | 7 | 5 | 0 | 14 |
| series_outlier_types | 5 | 0 | 3 | 1 | 1 | 0 | 2 |
| tabular_anomaly_types | 4 | 1 | 2 | 0 | 1 | 0 | 3 |

## Missing classes

- Circularity in a self-relationship (classic_tabular): no leaf
- Homonyms (classic_tabular): needs two sources with different meanings for one name
- Too long or short gap between events (time_oriented): no operator on inter-event durations
- Times outside the raster (time_oriented): no raster constraint
- Wrong time zone or local time instead of UTC (time_oriented): no time-zone shift operator
- Uneven or overlapping intervals (time_oriented): no interval unit
- Different time granularity across sources (time_oriented): no two-source granularity operator
- Shapelet outlier (series_outlier_types): no operator changes the shape of a subsequence
- Local anomalies (tabular_anomaly_types): no operator defines deviation relative to the local neighbourhood

## What this does not support

- The counts are conceptual correspondence. An implemented operator is not an evaluation: whether a
  detector was measured on a leaf is recorded in the study reports, and the tier supported by real
  incidents is still zero for every leaf.
- Kim et al. 2003, Mueller and Freytag, Oliveira et al. and Barateiro and Galhardas were not read at
  source. Their rows rest on the merged table of one paper.
- No operator or leaf was added: the missing classes are reported as gaps, with no claim that the
  benchmark should cover them.
