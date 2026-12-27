# Alerts recorded before their outcomes are known (#521)

Registered on 2026-12-27, before the checks were run on the release named here. The owner approved the design.

The checks of parts A and B of the [reconciliation protocol](PUDL_RECONCILIATION_PROTOCOL_2026-12-27.md) are applied,
unchanged, to PUDL **v2026.12.0** (published 2026-12-08), the newest release on 2026-12-27, with v2026.11.0 as the
previous one. Every flagged unit is written to `verification/evidence/pudl_prospective_2026-12-27/alerts.csv` and
committed. That commit is the record of the predictions.

**What had been seen.** The release notes up to v2026.12.0 and their unreleased section as downloaded on 2026-12-27.
No unreleased fix noted there concerns a column these checks read; one splits two utility identifiers, which could
touch the owner-name check, and alerts on those utilities earn no credit.

**Scoring, later.** When a release published after 2026-12-27 is out, a recorded alert is confirmed if that release
changes or adds a value of the flagged unit in a column the check reads **and** its release notes attribute the
change to PUDL's own processing. Fixes already listed on 2026-12-27 earn no credit. Reported per check: confirmed
alerts over alerts (a lower bound of precision, since a fault may go unreported), and the confirmed share of the
units that later fixes change in the same tables (recall). No check, threshold or unit is altered before scoring.
If no later fix touches these tables, the result is that nothing can be scored.
