# Targeted search for naturally labelled pipeline data, and source checks (2026-12-23, second pass)

Model-assisted. Records were read through the Zenodo API and the arXiv PDFs; only the passages
needed for the decision were read. No dataset was downloaded.

Queries (web search, 2026-12-23): "public dataset data pipeline incidents labeled anomalies ETL job
runs data quality incidents benchmark download 2025 2026"; "Zenodo data pipeline failure dataset
Airflow DAG run logs labeled anomalies data quality CC BY".

| Candidate | Provenance | Licence | Labels and how they were made | Decision |
|---|---|---|---|---|
| GHALogs (Zenodo 10154920, 2024) | GitHub Actions runs of public projects | CC BY-SA 4.0 | run metadata and full logs; no anomaly annotation; a failed run is the platform's status | not eligible: CI, not data pipelines, and no independent anomaly label; 142 GB of logs |
| LogChunks (Zenodo 3632351, 2020) | 797 Travis CI logs, 80 repositories | CC BY 4.0 | manual marking of the log passage that explains a failed build | not eligible: build failures with a cause annotation, no normal runs, no data-integrity label |
| Flow-Bench (arXiv 2306.09930) | computational workflows on a testbed | MIT (stated in the paper) | injected CPU and disk stress | not natural evidence; possible injected operational source, not adopted |
| "EDD" ETL subset (arXiv 2511.00462) | not identified in the paper | none stated | "system logs and automated verification rules" | rejected: no identifier, link or licence for the data |
| ETL profiling study (arXiv 2612.00456) | public weather and electricity feeds | code MIT | injected by the authors | not natural evidence; its authors state injection for lack of labelled incidents |

Negative result: this pass found no naturally labelled ETL or data-pipeline dataset. It used two
queries and did not search vendor incident pages or repositories behind a login.

## Source checks

- Lakhina, Crovella and Diot, "Diagnosing network-wide traffic anomalies", SIGCOMM 2004: abstract
  and subspace construction read in the copy hosted at Rutgers University. It motivates the
  principal-component residual detector for correlated service signals. Its evaluation concerns
  volume anomalies in backbone traffic, not this data.
- Holm (1979) and Khatri and Brown (2010): still not read at source. The search surfaced only an
  apparently redistributed journal scan for Holm, which was not treated as an authorized copy.
