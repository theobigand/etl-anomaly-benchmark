# Licence classes of the confirmatory candidate list (2026-12-20)

Command: `python tools/candidate_licences.py --output verification/evidence/candidate_licences_2026-12-20/licences.json`

The 260 candidate records are 204 Zenodo records, 35 OpenML tables and 21 earlier tables. What each licence statement rests on differs by source:

- Zenodo: the record's own statement, read from the metadata of the three acquisition draws. Upstream terms of the underlying data were not read for any of the 204 records.
- OpenML: the catalogue string recorded at selection. The bare string "Public" is not a licence (OpenML uses it as a visibility value), so five tables with that string are classed as ambiguous.
- Earlier tables: the class and upstream status of their entry in `verification/evidence/dataset_registry_v2/acquired_sources.json`.

| Source | Class | Records |
|---|---|---:|
| Zenodo | open (CC BY, CC0, share-alike, ODbL, ODC-By) | 198 |
| Zenodo | non-commercial (CC BY-NC, CC BY-NC-SA) | 6 |
| OpenML | open (CC0, CC BY, CC BY-SA, ODbL) | 29 |
| OpenML | ambiguous ("Public": 4135, 44270, 45071, 46515, 46561) | 5 |
| OpenML | non-commercial (CC BY-NC-SA 4.0: 43835) | 1 |
| Earlier | open, upstream terms verified | 16 |
| Earlier | research only, upstream terms verified | 1 |
| Earlier | no entry joined by name in the register (cubico_kelmarsh, fugaku_riken, montreal_contracts, pnnl_epri_bess) | 4 |

No Zenodo record lacks a statement and none carries a no-derivatives term. Four earlier tables are not joined to a register entry by this key (they may be recorded under another system name); their licence is
unresolved here and is an open item, not a confirmed one.

Effect on the cluster counts of the list:

| Reading | Records | Cautious clusters | Best-case clusters |
|---|---:|---:|---:|
| all candidates | 260 | 225 | 259 |
| without non-commercial records (Zenodo 6, OpenML 1) | 253 | 221 | 252 |
| strict: also without the five ambiguous OpenML tables and the five earlier tables not verified open | 243 | 215 | 242 |

Reading. Non-commercial licences allow academic research, the use made of the tables (the project registers `research_only` sources in the same way), so they are not excluded by default. Even the strict
reading leaves 215 cautious clusters, far above the 107 raw clusters of the single contrast, so no sizing conclusion changes. The record statements are the depositors' own and may differ from the upstream
terms of the underlying data; closing that gap needs a reading of each upstream source and is carried into the freeze record as an open item, as are the ambiguous and unjoined entries named above.

Paper, deck, Explorer: unchanged; no figure of the paper depends on these classes.
