# Single-source pilot on the Johns Hopkins correction log, redesigned (issue #521)

Committed before the eligibility count below was computed and before any detector was run. Approved
by the owner on 2026-12-26 (research instruction following PR #533).

**Status: retrospective and exploratory.** The drafted split (last 20% of days) holds no primary mark.
This redesign was made knowing that every stated processing fault dates from March 2020 to March
2021, and knowing the reasons and which rows are confirmed in the history. It is not a
prospectively independent evaluation. One producer: no ranking of families, no interval over
datasets.

## Unit and marks

- **Unit:** one location's cell for day d **as first published**: the first commit of the time-series
  file that has the column d. A detector sees that version only; it holds days up to d.
- **Primary mark:** a cell named by an errata row with a stated processing fault
  (`tools/jhu_errata_check.py`) whose first-published value is shown wrong by the history: equal to
  the old value where the row states values; otherwise different from the value in the newest version
  up to seven days after the update day. Marks come from the producer's log and history, never from a
  detector.
- **Incident:** one producer reason about one place and event (for example one state's duplicate
  removal), counted once across files and across national totals that repeat it.
- **Unmarked:** all other locations of the same file and day. Not proven correct.

## Evaluability rule (stop rule)

Proceed to detectors only if, among first-published cells, there are **at least 5 incidents** with a
primary mark, **at least 30 primary cells**, and **no single incident holds more than 60%** of them.
Otherwise record a no-go and run nothing. The thresholds are not changed after the count.

## If evaluable

Rolling origin, no fitting on later days: for day d, the alert threshold is the 0.99 quantile of the
detector's scores over all locations of the same file on days d-30 to d-1, each taken from the
version published for day d. Detectors, fixed now, no tuning: daily increment below zero (rule);
increment divided by the location's mean increment over the previous 14 days (rule); isolation forest
and 10 nearest neighbours on those two quantities and the logarithm of the previous count, fitted on
the same 30 days. Report recall per incident and pooled, alerts per 100 unmarked cells. No claim of
superiority.

## Reopening after a no-go

A further attempt needs either a second producer that keeps as-published and corrected states with
stated processing faults, or new dated incidents from a live pipeline; the search is not repeated on
the sources already read.
