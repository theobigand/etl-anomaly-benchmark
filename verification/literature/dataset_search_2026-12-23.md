# Search for further annotated datasets (model-assisted reading through page extraction; checksums of the two adopted files were verified after download)


**No labelled ETL or data-quality dataset turned up in this search.** Every candidate below is operational telemetry. PreDist is the best new option, followed by MetroPT-3.

All pages were read through a fetch tool that returns a small model's extraction, not raw text. Check licence quotes and numbers against the page before registering anything. Nothing was downloaded, so no file contents or checksums were verified.

## Candidates, best first

### 1. PreDist, district heating substations: eligible, natural
- **Sources:** [record](https://zenodo.org/records/17522255), [README](https://zenodo.org/api/records/17522255/files/README.md/content), [paper](https://arxiv.org/html/2511.14791)
- **Producer:** Fraunhofer IEE, with data from operator enercity Netz GmbH.
- **Licence:** `cc-by-4.0` (record metadata).
- **Files:**
  - [predist_dataset.zip](https://zenodo.org/api/records/17522255/files/predist_dataset.zip/content), 266,810,414 B, MD5 `a99bf6aedaffd9a4b27ad88959130d20`
  - [README.md](https://zenodo.org/api/records/17522255/files/README.md/content), 8,884 B, MD5 `328e77a9cbe3a3b7626c5c9bc8d111d5`
- **Labels:** per manufacturer, `faults.csv` (report date, description, possible anomaly start and end, training window, fault label), `normal_events.csv` and `disturbances.csv`. They come from service reports and maintenance logs. The dataset authors assigned the categories and call them "expert estimates rather than ground truth".
- **Data:** 10-minute instantaneous readings from 93 substations, 10 to 41 channels, 239 series-years. Row count not reported.
- **Timestamps:** all shifted by one undisclosed constant of several years. Intervals and daily and weekly patterns are preserved.
- **Events:** 73 faults and 65 normal events. The paper's per-manufacturer split of normal events is inconsistent.
- **Problems:**
  - Completeness averages 91% (82% for one manufacturer), with gaps of up to about two years.
  - Only customer-noticed faults are labelled, so "normal" periods may hide others.
- **Check after download:** whether every fault has a filled start and end, and at least 5 marked units in the future block.

### 2. MetroPT-3, metro compressor: eligible with a split risk
- **Source:** [UCI record](https://archive.ics.uci.edu/dataset/791/metropt+3+dataset)
- **Producer:** the Porto metro predictive-maintenance project.
- **Licence:** "Creative Commons Attribution 4.0 International (CC BY 4.0)".
- **File:** [zip](https://archive.ics.uci.edu/static/public/791/metropt+3+dataset.zip), 208.3 MB, one CSV. No checksum published.
- **Labels:** the data is unlabelled. A table of company failure reports on the page gives four air-leak intervals: 18 April, 29–30 May, 5–7 June and 15 July 2020. There is no label file, so it must be transcribed.
- **Data:** 1,516,948 rows, 15 channels (7 analogue, 8 digital), February to August 2020.
- **Sampling:** the page says both 1 Hz and 0.1 Hz. The row count suggests about 0.1 Hz (my inference).
- **Problem:** with the 60/20/20 split, the future block may hold only one event or none. Count this before registering.
- **Independence:** same project family as [MetroPT2](https://zenodo.org/records/7766691) (CC BY 4.0, two failures, April to July 2022). Count them as one provenance group.

### 3. CARE to Compare, wind turbine SCADA: eligible only if the 2 GB preference is relaxed
- **Sources:** [v6 record](https://zenodo.org/records/15846963), [paper](https://arxiv.org/html/2404.10320v2)
- **Producer:** Fraunhofer IEE. It shares an author with PreDist, so **the two are not independent producers**.
- **Licence:** "Creative Commons Attribution Share Alike 4.0 International".
- **File:** [CARE_To_Compare.zip](https://zenodo.org/records/15846963/files/CARE_To_Compare.zip?download=1), 5.5 GB, MD5 `2547b58c21ac8c242d13232860cf500c`. The older record 14006163 has a different file; do not use it.
- **Labels:** from service reports and fault logbooks, in `event_info.csv` plus a per-row turbine status.
- **Data:** 10-minute sampling, 36 turbines, 3 farms with 86, 257 and 957 features. 95 event datasets, each with one training year and 4 to 98 days of prediction data. Row count not reported.
- **Events:** the record says 45 anomaly and 50 normal; the paper's table says 44 and 51.
- **Timestamps:** shifted, so order across datasets is distorted.
- **Problems:**
  - Missing values are replaced by zeros in two farms.
  - Event starts are estimated for one farm and may be late elsewhere.
  - Minimum, maximum and standard deviation columns are often implausible.

### 4. Batch distillation plant: eligible only as "physically induced anomalies"
- **Source:** [record](https://zenodo.org/api/records/25055495), published 2026-12-16
- **Producer:** RPTU Kaiserslautern-Landau, TU Munich and Fraunhofer ITWM.
- **Licence:** `cc-by-4.0`.
- **Files** (base URL `https://zenodo.org/api/records/25055495/files/<name>/content`; names start `NN_Batch_Distillation_Plant_M-202210_`):

| File suffix | Bytes | MD5 |
|---|---|---|
| `00_..._Timeseries_Label_Anomaly_Metadata.zip` | 1,737,200 | `9f83fcd660745140bf884004a4db7c6e` |
| `01_..._Timeseries_Sensors.zip` | 36,470,058 | `ecf2ee25f32d758bdd1e31820d77883e` |
| `02_..._Timeseries_Actuators.zip` | 8,777,587 | `d345a725171ea2fecd0b608752998d63` |

- **Labels:** expert annotations of time windows and causes. Version 1.1.4 has 266 events and 1,712 windows over 119 experiments.
- **Data:** 1 Hz, 18 sensors and 13 actuators (from a search summary). Row count and timestamp semantics not checked.
- **Problems:** the anomalies were deliberately induced, and annotations were revised between versions. Only the three subsets above are needed; the full record is far over 2 GB.

### 5. BGL supercomputer log (LogHub): proxy for now
- **Sources:** [Zenodo](https://zenodo.org/api/records/8196385), [LogHub](https://github.com/logpai/loghub)
- **Producer:** Lawrence Livermore system, redistributed by LogPAI.
- **Licence:** `cc-by-4.0`, but the description also says "freely available for research or academic work".
- **File:** [BGL.zip](https://zenodo.org/api/records/8196385/files/BGL.zip/content), 57,489,019 B, MD5 `4452953c470f2d95fcb32d5f6e733f7a`; 708.76 MiB raw.
- **Labels:** first column of each line; "-" means no alert, otherwise an alert category.
- **Not verified:** who tagged the lines and how, message and alert counts, time span, sampling (it is an event log). Both attempts to read the original paper failed, so protocol rule 4 keeps it proxy-labelled.

## Pending or rejected

| Source | Verdict and reason |
|---|---|
| [ChronoGraph](https://github.com/bit-ml/ChronoGraph) | Pending. Microservice telemetry, 17 incident-derived segments, 30-minute steps ([paper](https://arxiv.org/html/2509.04449)). Repository is Apache-2.0; data licence and label file not identified. Worth one more check. |
| [ESA anomaly data](https://zenodo.org/records/12528696) | Over size: 3.7 to 4.1 GB per mission. CC BY 3.0 IGO, curated annotations. A newer version exists, not checked. |
| [Server Machine Dataset](https://github.com/NetManAIOps/OmniAnomaly) | Proxy. Labelling procedure and timestamps undocumented. |
| [AIOps KPI](https://github.com/NetManAIOps/KPI-Anomaly-Detection) | Proxy. MIT repository; labelling procedure not on the page. |
| [GAIA](https://github.com/CloudWise-OpenSource/GAIA-DataSet) | Rejected. MicroSS anomalies are simulated, companion labels undocumented, Apache/GPL conflict. |
| [Water network](https://zenodo.org/api/records/15096167) | Rejected. Features are already detector scores, and labels are ±7 days around leaks. |
| [Compute cluster](https://zenodo.org/api/records/10058230) | Rejected. Unlabelled, 23 GB. |
| [TUD telemetry](https://zenodo.org/api/records/18311353) | Rejected. No labels described. |
| [PIADE packaging](https://zenodo.org/api/records/7071747) | Rejected for natural class. Machine alarm codes, no anomaly marking procedure. |
| [CESNET-TimeSeries26](https://arxiv.org/html/2610.14799) | Rejected. No general labels, 141 GB compressed. Lists 13 capture outages. |
| [IPD](https://zenodo.org/api/records/15720797) | Rejected. Pipeline insulation images, and the record holds only the paper. |
| [ETL autoencoder paper](https://arxiv.org/pdf/2511.00462) | Rejected from the search summary only: labels are automated; no data record found. |

## Search log, 2026-12-22

| Query topic | Result |
|---|---|
| ETL job failures or data pipeline anomalies, operator annotations | **Negative**: no usable labelled set |
| Expert or technician quality-control flags on sensor data, pipeline errors | **Negative** for pipeline errors; found batch distillation |
| Public data-pipeline incidents with labelled time series | **Negative** for pipelines; found PreDist, ChronoGraph, MetroPT2 |
| Industrial data labelled from maintenance logs | PIADE and pump leads; pump record not opened |
| Water or district heating with operator fault reports | PreDist, water network |
| HPC node anomalies labelled by administrators | M100: licence and size of the label subset not checked |
| CARE, ESA, GAIA record searches | Records located |
| BGL alert tagging procedure | **Not confirmed** at source |

M100 ([paper](https://www.nature.com/articles/s41597-023-02174-3)) is the main lead left unexamined.

Skipped: downloads, per-block event counts, and the protocol's linkage check against your exposed groups. Main risk: MetroPT-3 and PreDist could still fail the 5-marked-units rule once split.

## After download

MetroPT-3 records every 10 seconds, not 1 Hz. PreDist: 17 eligible fault series and 65 normal series under the registered rule. Both adopted. The other candidates were not downloaded.
