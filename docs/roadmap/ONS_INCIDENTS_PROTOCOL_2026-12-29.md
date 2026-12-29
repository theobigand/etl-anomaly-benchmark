# Processing corrections at the Office for National Statistics (#521)

Registered before any data file was downloaded. The owner approved the design on 2026-12-29. Retrospective.

**Seen before this protocol:** the previous-versions pages of Consumer Trends and the UK Economic Accounts (notice
texts and dates, not values). Each page lists *superseded* files with the reason and date they were superseded, so
the file listed against a correction is the one as issued before it.

## Screened pages

Previous-version pages of these time-series datasets, a list fixed now: consumer trends, UK economic accounts,
quarterly national accounts, consumer price inflation (MM23), producer price inflation (MM22), labour market
statistics, index of production, index of services, retail sales, balance of payments (Pink Book), Blue Book,
business investment. A page that cannot be located is reported and not replaced.

## Eligibility

A superseded file qualifies when its notice states an error in the producer's own processing or calculation
("processing error" or "processing issue", a calculation error, or series not updated or wrongly computed by the
producer), not a supplier's late or wrong data, and both it and the next version download. One described error seen
in several datasets or versions is **one incident**. Primary cell: a series and period present in both files that
differs by more than 0.1%, restricted to series and periods the notice names when it names them. The panel rule is
unchanged: at least five incidents, 30 primary cells, none above 60%. Passing starts no detector-family comparison.
A file that does not differ as the notice says is reported as not holding the fault.

## Checks

1. **previous release**: the relative change of a cell from the release before the faulty one exceeds the largest such
   change of that series across the four release pairs before that;
2. **jump**: the change from the previous period (same frequency) exceeds the largest in the series' periods before the
   first affected one, at least 20;
3. **annual against quarters**: where an earlier release shows a series' annual value to equal the sum or the mean of
   its four quarters (within 0.5% in 95% of years), the discrepancy exceeds the largest in the release before the
   faulty one.

Cut-offs are fixed as written. Controls: the corrected file on the same cells, unchanged cells of the faulty file in
the same series and periods, and series the correction did not change. State detection and localisation are reported
per incident; no onset or recovery is claimed. No outside reference exists for these compilations and none is assumed.

## Eligible notices (2026-12-29, after reading the notices, before any data file)

The pages of all twelve datasets were read. The notices judged eligible, with the years each names, are the list in
`tools/ons_incident_study.py`; repeats of one notice across datasets are listed once. Excluded: notices stating no
cause, removals of series published by mistake, spreadsheet-only and labelling errors, test data, methodology changes
and supplier data. Four "series not updated" notices are also counted as one defect (`by_defect`). Where a notice
names series, the scope is those that differ; otherwise every series that differs in the named years.
