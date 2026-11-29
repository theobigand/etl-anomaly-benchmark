# Telemetry alignment and multimodal datasets (#174)

`research/telemetry_alignment.py` builds one row per run from the logs, spans and metric samples of a window, and records the
faults it had to handle.

| Fault | Handling | Recorded in the manifest |
|---|---|---|
| duplicate export | identical items are one item | `faults.duplicates` per modality |
| out of order | rows are ordered by corrected event time | `faults.out_of_order` per modality |
| clock skew | a per-source offset (`estimate_skew` is the median difference of paired event times) is subtracted from that source; a span moves as a whole | `config.skew_ns` |
| delay | an item that arrived more than `max_delay_ns` after its event time is **late**: kept in `late`, left out of the row, because a decision at that time could not have seen it | `faults.late`, `config.max_delay_ns` |
| missing modality | the feature is `None` and `modalities` says which of logs, traces and metrics were available; never zero | `modalities` per row |

A row has the run, its first and last event time, the number of log events, the number and total duration of its spans
(matched by trace id), the metric samples inside the run's time window, and the availability flags. The manifest also holds the
run count and the SHA-256 of the aligned rows, so the same inputs and configuration give the same digest.

This is the dataset the data-only, telemetry-only and hybrid comparison (#180) uses. Operational telemetry only; the
benchmark is not read.
