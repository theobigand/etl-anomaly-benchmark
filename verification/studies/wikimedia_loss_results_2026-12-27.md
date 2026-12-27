# Volume monitors on documented page-view losses (#521, 2026-12-27)

Protocol `docs/roadmap/WIKIMEDIA_BATCH_LOSS_PROTOCOL_2026-12-27.md`, committed before the series were fetched.
Retrospective and exploratory. Output and file digests: `verification/evidence/wikimedia_loss_2026-12-27/report.json`.

Eight documented incidents of one producer, independent of the PUDL producer. Unit: one hourly load. Seasonal
deficit monitor, flag rate 1% on control hours:

| Incident | Affected hours | Stated loss | Flagged share | Noticed in the first 24 h (chance) | ROC AUC |
|---|---:|---|---:|---|---:|
| IPSec enabling, 2015 | 1 | 19% | 1.00 | yes (0.01) | 1.00 |
| Kafka failover, 2019 | 1 | not stated | 1.00 | yes (0.01) | 1.00 |
| first Kafka upgrade, 2015 | 24 | not stated | 0.29 | yes (0.21) | 0.90 |
| second Kafka upgrade, 2015 | 24 | not stated | 0.25 | yes (0.21) | 0.61 |
| firewall rule, 2015 | 2 | not stated | 0.00 | no (0.02) | 0.92 |
| cache-host install, 2021-2022 | 5,712 | 2.8 to 4.3% | 0.02 | no (0.21) | 0.49 |
| Singapore data centre, 2023 | 7 | 2.8% | 0.00 | no (0.07) | 0.08 |
| silent log shipper, 2025 | 1,776 | about 2% | 0.00 | no (0.21) | 0.56 |

Both monitors find two of the eight incidents and notice four. The sudden-deficit monitor is close to the seasonal
one except on the Kafka upgrades; per-incident figures are in the report.

## Reading

- **Neither monitor reliably detected the losses stated at 2 to 4%** in the total series: the flag rate inside them
  is the background rate or lower, over seven hours as over eight months. This is a result about these two monitors
  on this series. It does not show that the losses cannot be detected from finer series or with other methods.
- **The losses found are short and deep**, or the Kafka upgrades, where only part of the named day was flagged. The
  day is the finest boundary the producer gives there, so the unflagged hours may well have been complete.
- Probable explanation, not tested: a loss of months moves the monitor's own baseline, so it could at best be seen
  at its onset.
- The producer finds such losses by checking host sequence numbers against what arrived. That needs records that
  are not public and was not tested.

## Limits

One producer and one series. The truth is a documented window, not a measured loss per hour. The thresholds were set
in hindsight from hours around each window, which assumes those hours were complete. Some values inside the windows
had been seen before. Finer series (per project or region) were not tried and could localise a regional loss; that
would need its own protocol.
