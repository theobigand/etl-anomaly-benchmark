# Completion of pending candidate reviews, 2026-12-24

Model-assisted desk reading of candidates already listed in `incident_search_2026-12-22.md` and
`dataset_search_2026-12-23.md`. No new search and no dataset download. Licences and counts are as
stated on the pages read.

| Candidate | Provenance | Licence and access | Annotation and independence | Structure | Read this time | Decision |
|---|---|---|---|---|---|---|
| ChronoGraph | Bitdefender microservices, public GitHub repository | repository LICENSE Apache-2.0; no separate data licence; data in Git LFS (1.8 GB of node features and three edge files of about 1.1 GB) | node-level disruption labels "flagged by Bitdefender experts"; inside the node feature file; independent of this project | 708 services, 5 node and 8 edge features, directed graph | README, repository tree, LFS pointers and the label loading in `code/anomaly_det.py` | natural-labelled operations telemetry, not ETL data; not adopted: it adds no evidence on ETL faults beyond the telemetry already evaluated |
| Marconi100 (M100) | CINECA supercomputer, Nature Scientific Data article | article CC BY 4.0; the Zenodo data licence was not checked | anomaly column taken from Nagios, an automated monitoring system | node telemetry, 49.9 TB before compression in full | article page: description, anonymisation and the anomaly subset | rejected for the natural class (machine-generated labels); not ETL data |
| Federal Audit Clearinghouse duplicate rows | US government data portal | data terms not stated on the page read | producer's report of a double-submission defect in 2023 rows | tables of audit submissions | the whole concern page | documented incident (duplicate records); the page links a repair log, so the affected state may no longer be downloadable; descriptive only |
| Wikimedia traffic loss, June 2021 to January 2022 | Wikimedia Data Platform issue page | dumps CC0 (stated on the dumps page read earlier) | producer's incident report with dates and magnitude (global pageviews under-reported by 2 to 4%, later 5 to 8%); independent | hourly aggregate counts | the issue page through the wiki API (summary and regional sections) | the one documented partial-load incident with producer-stated period and magnitude; not evaluated: needs the hourly dumps around the period and a registered protocol, and a loss of a few percent sits inside ordinary variation |
| Loghub BGL | Lawrence Livermore system, redistributed by LogPAI | research and academic use; CC BY 4.0 on the Zenodo record | alert tags from the original study; the tagging procedure is not described in the Loghub paper | supercomputer log, 4.7 million lines | Loghub paper (arXiv 2008.06448), dataset section | stays proxy-labelled until the original study is read |

Outcome: negative. No eligible, independently annotated ETL or data-pipeline dataset. The only new
possibility worth a later protocol is the Wikimedia partial-load incident, as incident evidence.

Still not reviewed at source: GAIA label subsets, the Server Machine Dataset labelling procedure,
the ETL-autoencoder data record, the newer version of the ESA data.

## The four candidates left open, read later the same day

Model-assisted reading of public pages and papers. No dataset was downloaded.

| Candidate | Read this time | Annotation and independence | Licence as stated | Decision |
|---|---|---|---|---|
| GAIA (CloudWise) | repository README | the MicroSS scenario is a simulated service with injected anomalies and their injection records; the companion metrics carry binary labels and the page does not say who set them or how | Apache-2.0 (repository) | rejected for the natural class: injected, or labels of unstated origin; not ETL data |
| Server Machine Dataset | OmniAnomaly repository README and camera-ready paper | the test half is "labeled by domain experts based on incident reports" (paper) | no data licence found in the README | naturally annotated server telemetry, not ETL data; not adopted: no stated data licence and it adds nothing about ETL faults |
| Data of the ETL autoencoder study (arXiv 2511.00462) | full text, dataset section | "the ETL subset of the EDD dataset", with no reference or link found; labels "generated based on system logs and automated verification rules" | none stated | rejected: the data cannot be identified or obtained, and the labels are machine-generated |
| ESA Anomaly Dataset (Zenodo 12528696) | ESA-ADB repository README and record description | manual annotation by spacecraft operations engineers and machine-learning experts, cross-checked with algorithms | data licence not checked on the record read | naturally annotated satellite telemetry, not ETL data; not adopted in this milestone (no new study) |

Outcome unchanged: no eligible, independently annotated ETL or data-pipeline dataset was found.
