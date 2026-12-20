# Registration: the event-window unit on real event logs (2026-12-20)

Registered before any run of `tools/event_window_real_study.py` on real logs; the tool was smoke-tested once on one real view (sepsis, one seed, outside the authorization gate, written to a scratch file that is not kept) to measure run time; the output was not read, and the log is among those listed below as already exposed. The owner
approved the study on 2026-12-20. Purpose of the study: exploratory calibration of the proposed event-window unit; it is not a detection result and not confirmatory.

## Question

How do the false-alert rate and the recall of injected load faults of the four window detectors change with the window definition (fixed event count, equal time span, adaptive window), the window
size and the event rate of real logs, and does the clean false-alert rate follow the nominal 0.05 when windows are taken in time order, as it would in operation?

## Data

Thirteen real event logs already acquired as registered views: ten process-mining logs of one repository (road fines, sepsis and eight business-process logs) and three emergency-dispatch logs (Austin,
Cincinnati calls, Cincinnati fire). All thirteen were already evaluated exploratorily in the pilot or in the first, second or fourth exploratory studies (disposition `evaluated` in `exploratory-e4-small-sources-2026-12-06/utilization/inventory.json`); none is in a reserved partition or in the confirmatory candidate list, so this study exposes nothing new. The views are
read for their timestamps, case, activity and resource columns only. No fault label of the real logs exists or is read; faults are synthetic and injected by the tool.

## Procedure

Six window definitions per log: counts of 200, 500, 1,000 and 2,000 events; equal time spans with the average count of 1,000 events; adaptive windows (closed at an idle gap above the 0.9 quantile of the
gaps once at least half the target count is reached, or at twice the target). The first 400 windows in time order are kept; a definition with fewer than 30 windows, or with any window of fewer than 20 events, is skipped and listed (the second condition was added after the first launch stopped with an error on a window of one event, before any result existed; the pilot's partial-load fault needs at least two events to drop). The first 40
percent of windows are the reference, the next 20 percent the clean validation part, the last 40 percent the test windows, 30 percent of which carry one fault of the pilot's four mechanisms at one of
three levels (partial load, duplicate load, stale batch, schema drop). Detectors and thresholds are those of the synthetic pilot (volume and freshness rule, distribution distance, nearest neighbours,
isolation forest; 0.95 quantile of the clean validation scores). Five seeds place the faults. The whole procedure is repeated with the windows in random order (the control): any excess false-alert rate
in time order that disappears here is a property of the order of the windows (drift), as in the relational study.

## Reading rule, fixed now

For each detector and definition: the median over logs of the per-log mean clean false-alert rate, and the number of logs at or below 0.10, in time order and in random order. For the three quantile
detectors, a median above 0.10 in time order with a median at or below 0.10 in random order is attributed to the order of the windows; a median above 0.10 in both is attributed to the profile or the
calibration part (too few validation windows: 40 to 80 windows give 8 to 16 clean validation windows at 400 windows). The volume and freshness rule has no nominal rate and is reported as it is. Recall
is reported per mechanism at the mildest level (level 0), as the strictest case; stronger levels are in the results file. No claim about detector quality on real faults follows.

## Limits stated in advance

Thirteen logs, ten from one repository; logs without enough events for 30 windows are skipped by definition; times of the dispatch logs are call times; the first 400 windows only; faults are synthetic;
the validation part is small at 400 windows, which limits any quantile threshold; exploratory.

## Authorization

The run goes through the same gate as every real run: a scope entry for the purpose `descriptive` (scopable and not lifted before), bound to a frozen panel of the thirteen logs and an exposure ledger, and a bound
authorization record checked by `check_unit_authorization`. The amendment of the proposed event-window unit (windows of a fixed count of events, replayed in time order) is registered for exploratory
use only with this study; it does not enter the confirmatory protocol.
