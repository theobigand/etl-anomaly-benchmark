# Second acquisition: open single-table records from Zenodo (2026-12-19)

The owner approved outcome-blind confirmatory acquisition on 2026-12-18. The first catalogue (OpenML) gave tables with no stated origin, so independence could not be read.
Zenodo records state their authors and licence, so this acquisition forms provenance clusters from metadata. No label, score or detector result was read, and no reserve
cluster was opened.

## Rules (fixed in `tools/zenodo_acquire.py` before any file was fetched) and amendments

- Admission: open-access dataset records of a month window from January 2012 to November 2026, up to 200 records per month (the anonymous interface caps a page at 25
  records and the sample is the search engine's own order, not random); an open licence; exactly one tabular file (csv, csv.gz, tsv) of 50 KB to 80 MB; a stated author; no
  description naming a benchmark, a mirror of another repository or generated data.
- Clusters: records sharing a normalised author are one cluster, and so are records whose titles open with the same five words. One record per cluster is drawn, with a
  seeded shuffle (seed 20261219), 300 in all.
- Amendments, all before the first file was fetched: the page size was lowered from 100 to 25 (the interface refused 100); a first discovery pass wrongly removed 4,555 records
  because the licence id for CC0 is `cc-zero` and the rule did not know it, so the pass was discarded and rerun; the title-opening cluster rule was added after the first
  draw showed one institution uploading a record per collector. After fetching: files that are not valid UTF-8 are read as Latin-1 and failed records are retried.

## Result (`verification/evidence/acquisition_zenodo_2026-12-19/`)

- Discovery: 24,640 records logged, 5,896 admitted (18,744 removed, mostly for the file count or size); 3,517 clusters after merging.
- Fetch: 300 drawn; 185 stored, 108 below the structural rule (fewer than 1,000 rows or four columns), 7 failed.
- Views: 169 tables experiment-ready after cleaning (71 mostly numeric, 98 mixed), each its own cluster. Of these, 70 meet the registered size floor for the tabular protocol.
- Licences recorded: 110 CC BY 4.0, 65 CC0, and 10 others (four non-commercial, which is acceptable for local academic use; the views are never redistributed).

## Origin reading of the 70 floor-meeting tables

A model-assisted reading of each record's title, description and related identifiers (`verification/evidence/acquisition_zenodo_2026-12-19/origin_reading.json`; no data row,
label or score was read). Four tables leave the reserve: a teaching dataset that ships with a plotting package, annotations of a credentialed clinical database, a course
exercise test file, and a record whose creator field is withheld. Three web-scraping exercises from one course family are read as one block. That leaves 66 tables: 66 clusters
on the best reading and 64 on the cautious one. Time order and upstream licence terms were still not read. All 70 tables load through the executor's table loader (`tools/registry_loadability.py`,
`loadability_floor_meeting.json` in the evidence directory); no label or score was read.

## Meaning for the confirmatory design

Counting only tables that meet the floor, the independent clusters available for a tabular confirmatory contrast are now 22 earlier (the 56 available at the pilot minus the 34 used by the first exploratory study), between 8 and 34 from OpenML after
the origin reading, and 66 from Zenodo after its origin reading (64 on the cautious reading): 94 on the cautious reading and 122 on the best case. The best reading passes the 107 clusters the registered rule needs at an effect of
0.10 and design effect 1.3 (122), the cautious reading does not (94), and both fall far short of the 416 needed at 0.05.

## Paper, slides and Explorer

No change: the acquired tables are not evaluated, the published corpus counts describe the evaluated corpus, and the confirmatory availability is a planning figure that none of the
three artifacts reports. The amendment note for the confirmatory effect (`verification/confirmatory_effect_amendment_2026-12-19.md`) changes nothing they state either.

## Not done

- Time order of the 66 tables was not read, and the origin reading used descriptions only; an author list can hide a shared laboratory, and a title can hide a shared project. Independence is a metadata
  reading, not a finding.
- Upstream licence terms beyond the record statement were not read.
- The 99 tables below the floor and the 7 failures have no evaluation pathway yet; the 38 reserve tables from the first catalogue that are below the floor are in the same case.
- The corpus coverage table and utilization ledger still count the original 235 groups.
