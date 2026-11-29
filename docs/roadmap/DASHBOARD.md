# Offline indicator dashboard (#186)

`research/dashboard.py` renders the KPI catalog (`KPI_CATALOG.md`) into one self-contained HTML file. It is distinct from the
Grafana dashboards, which show live operational telemetry; this one shows archived project indicators and runs offline.

```
python research/dashboard.py --output dashboard.html --date 2026-11-29            # computes the catalog
python research/dashboard.py --output dashboard.html --date 2026-11-29 --kpis kpi.json   # from an archived catalog file
```

* **No network, no framework.** The page has no external script, font or stylesheet. The project has no frontend stack, so
  none was added (no chart library, no second framework). The table is written into the HTML, so it reads without JavaScript;
  a short script only hides rows that the area, label and text filters do not match.
* **Labels.** Every row has a label derived from its area, never chosen by hand: `status` (a count from the registry or the
  verification records, not a result), `demonstration` (a local measurement on one machine) or `exploratory` (synthetic
  scenarios). `pilot` and `confirmatory` exist in the vocabulary, but `build` refuses a row that would claim one: no such
  result exists. A new area without a label rule is an error.
* **No invented values.** A ratio shows its numerator and denominator, and a KPI without a source shows "not available" with
  its reason, never zero. The page shows a snapshot at the stated date; it keeps no history, so it shows no trend.

The labelling and offline checks are in `research/tests/test_dashboard.py`. Charts and drill-down by incident are not part of
this first version; the indicators are the catalog's.
