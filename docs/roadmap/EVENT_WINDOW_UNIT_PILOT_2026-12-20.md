# Event-window unit: synthetic validation pilot (2026-12-20)

Status: exploratory engineering validation on simulated logs. It does not approve the unit, touches no real log, and changes no registry. The
unit stays proposed. The tool is `tools/event_window_pilot.py` (the protocol is its docstring, committed with the code before the recorded run).

## Question

Can consecutive events of a log, cut into windows and replayed as loads, be run through the temporal-batch machinery: four carried-over faults
(partial load, duplicate load, stale batch, schema drop), a profile per window, and a 0.95-quantile threshold on clean validation windows? And which
window definition makes the unit meaningful?

## Design

Two simulated process shapes (8 and 25 activities), 10 seeds each, 100 windows of about 200 events, first 40 percent reference, next 20 percent clean
validation, last 40 percent test with 30 percent of windows faulted (three levels per fault). Four detectors: a rules detector (volume range, exact repeat of
an earlier window, completeness above the reference maximum), distribution distance, k-nearest-neighbour distance and isolation forest on the profile.
Two window definitions: a fixed number of events per window, and a fixed time span (the count varies). Records:
`event_window_pilot_events_2026-12-20.json` and `event_window_pilot_time_2026-12-20.json`.

Amendment, recorded after the first pass: the first pass thresholded the rules detector at the 0.95 quantile of its binary scores. That quantile becomes 1 as soon as two
validation windows violate a rule, after which no alert is possible, so a binary rule has no calibrated threshold. The rules detector now alerts when a rule is violated,
and the other three keep the quantile. The first-pass records are kept (`*_first_pass_*`); the amendment changed only the rules detector (partial-load recall in time
windows 0.35, 0.93, 1.00 became 0.38, 1.00, 1.00; duplicate-load 0.38, 0.50, 0.94 became 0.42, 0.50, 0.94).

## Findings

1. With a fixed number of events per window the volume rule is degenerate: the count never varies, so the rules detector has no false alerts and finds
   every partial and duplicate load at every level (recall 1.00). That result is a property of the window definition, not of the detector, and
   would overstate every rule baseline. The time-span windows give the rules detector a false-alert rate of 0.048 and recall for a partial load of
   0.38, 1.00 and 1.00 at the three levels. A proposed unit definition should therefore cut by time span (or ingest interval), not by event count.
2. The 0.95-quantile threshold on 20 clean validation windows gives clean false-alert rates of 0.075 to 0.111 for the three profile detectors, as the
   temporal-batch calibration note predicts (about 0.093 at 20 windows): the shortfall carries over to this unit.
3. The distribution detectors do not see a stale or duplicated window: their recall for stale loads is 0.05 to 0.27 and for duplicates 0.06 to 0.78 in
   time windows, because the activity shares barely change. The k-nearest-neighbour detector sees duplicates (recall 0.50, 0.78, 1.00) through the
   duplicate-share and count features, which is a design property of the profile. Stale windows are found only by the exact-repeat rule.
4. A removed column is found at every level by the rules detector (recall 1.00) and, at its highest level (the activity column), by all four detectors.
5. Seeds are few and levels carry 14 to 26 windows each, so single cells are noisy; for example the exact-repeat rule's recall for a one-window lag
   (0.38) is below the 0.7 expected from how often the preceding window was delivered clean, which this pilot does not explain.

## Not done

Real event logs (needs the freeze lift and an authorization record), a promoted `research/` implementation (it would need a governed module, policy
entry and mutation record), the document-batch unit, a case-level fault (a case split across windows), and an approved unit definition. The window
definition for the proposal should follow finding 1.
