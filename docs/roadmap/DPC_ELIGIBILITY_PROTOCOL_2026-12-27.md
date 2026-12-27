# Second producer for natural incidents: eligibility protocol (#521)

Registered before any marked cell was counted and before any detector was run. The owner approved the design on
2026-12-27. Retrospective and exploratory.

## The candidate

[pcm-dpc/COVID-19](https://github.com/pcm-dpc/COVID-19): the Italian Civil Protection Department's daily
regional figures, CC BY 4.0, repository history kept. Regions report to the department, which collects and
publishes. Dated notes (`note/dpc-covid19-ita-note.csv`) record what the regions corrected. It was not among
the sources screened before. It is independent of the Johns Hopkins collection as a producer of these files; the
Johns Hopkins series for Italy derive from it, so their Italian rows are not a second source.

**Seen before this protocol:** the file list, the note file's size, how many notes contain a few words
(duplicate 173, error 33), and about fifteen note texts. No value was compared between versions.

## Unit and marks

- **Unit:** one region's value of `totale_casi`, `deceduti`, `dimessi_guariti` or `tamponi` for day d **as first
  published** (the first committed version of the daily regional file of day d).
- **Processing-fault note:** a note segment that names a region and contains one of the stems `duplicat`,
  `errore`, `errat`, `erroneamente`, `refuso`. A segment starts where the note names a region or autonomous
  province. Reclassifications and recalculations without such a word are not faults.
- **Primary mark**, by either route:
  1. *restated*: the value in the newest committed version of that daily file differs from the first published
     one, and a processing-fault note for that region is dated from d to d+7;
  2. *stated*: a processing-fault note of day d+1 gives the corrected number for the previous day
     ("n corretto N" and close spellings) and it differs from what was first published for day d.
- **Incident:** one region and one note date.
- **Unmarked:** the other regions of the same file and day. Not proven correct.

## Evaluability rule (stop rule, identical to the Johns Hopkins pilot)

At least **5 incidents** with a primary mark, at least **30 primary cells**, and **no single incident above
60%** of them. Otherwise a no-go is recorded and no detector runs. Thresholds are not changed after the count.

## If evaluable

The detectors, rolling origin, 0.99 threshold and reporting of `JHU_PILOT_PROTOCOL_2026-12-26.md`, unchanged, on
the increments of each marked variable. Recall per incident and pooled, alerts per 100 unmarked cells. Results
of the two producers are reported separately; no family ranking and no pooled estimate from two producers.

## What a pass would not give

Two producers of the same kind of data (COVID-19 reporting) are not a representative panel of ETL pipelines,
and two is too few for an interval over producers.
