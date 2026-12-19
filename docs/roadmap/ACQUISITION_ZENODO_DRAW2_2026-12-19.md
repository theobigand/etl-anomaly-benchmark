# Second Zenodo draw (2026-12-19)

The first draw of 300 records (`ACQUISITION_ZENODO_2026-12-19.md`) left the cautious reading of availability short of the 107 clusters the registered rule needs at an effect of 0.10. The same
seeded shuffle (seed 20261219) was therefore read 220 records further, to 520, with no change of rules: the first 300 of the new selection are identical to the first selection
(`verification/evidence/acquisition_zenodo_draw2_2026-12-19/selection.json`). The 7 records that failed in the first draw were retried.

## Result

- Fetch: 520 drawn; 314 stored in all, 190 below the structural rule, 16 failed or unreadable (`fetch_log.jsonl`, which holds both draws; the last entry of a record counts).
- Views: 291 experiment-ready tables after cleaning (the first draw gave 169; 23 stored files fall below four usable columns after cleaning); 127 meet the registered floor, 57 of them new.
- Origin reading of the 57 new tables (`origin_reading.json`, model-assisted, descriptions only): two leave the reserve (a merge of Gapminder teaching tables and a diamond-price study that appears
  to reuse the widely distributed diamonds table); two further records are course exercises of the same family as the earlier block, and one is a second record of the same one-day radio
  measurement event as an earlier record. That leaves 55 tables: 55 clusters on the best reading and 52 additional clusters on the cautious reading.

## Availability for a tabular confirmatory contrast

| Source | Cautious | Best case |
|---|---:|---:|
| Earlier unexposed clusters | 22 | 22 |
| OpenML tables | 8 | 34 |
| Zenodo, first draw | 64 | 66 |
| Zenodo, second draw | 52 | 55 |
| Total | 146 | 177 |

Against 107 needed at an effect of 0.10 (design effect 1.3) and 416 at 0.05. Both readings now pass the requirement of 107 and the target of 130. Independence is a metadata reading: time order and upstream
licence terms of the new tables are not read, and the earlier caveats of the first Zenodo note apply.

## Paper, slides and Explorer

No change, for the reason given in the first note: the acquired tables are not evaluated and none of the three artifacts reports availability.
