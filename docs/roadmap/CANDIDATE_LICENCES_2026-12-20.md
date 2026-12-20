# Licence classes of the confirmatory candidate list (2026-12-20)

Command: `python tools/candidate_licences.py --output verification/evidence/candidate_licences_2026-12-20/licences.json`

The 260 candidate records are 204 Zenodo records, 35 OpenML tables and 21 earlier tables. The licence of each Zenodo record is the record's own statement, read from the metadata of the three acquisition
draws; no upstream terms were read (`licence_basis`: "record statement; upstream terms not read" for all 204). OpenML tables entered through the open-licence filter of the candidate tool, and earlier
tables are covered by `verification/dataset_licence_register.md`; neither group is classified again here.

| Class (Zenodo records) | Records |
|---|---:|
| open (CC BY, CC0, share-alike, ODbL, ODC-By) | 198 |
| non-commercial (CC BY-NC, CC BY-NC-SA) | 6 |
| no derivatives | 0 |
| statement missing | 0 |

Effect on the cluster counts of the list:

| Reading | Records | Cautious clusters | Best-case clusters |
|---|---:|---:|---:|
| all candidates | 260 | 225 | 259 |
| without the six non-commercial records | 254 | 221 | 253 |

Reading. Non-commercial licences allow academic research, which is the use made of the tables (the project registers `research_only` sources in the same way), so the six records are not excluded by
default; excluding them anyway lowers the cautious count by four clusters, which changes no sizing conclusion (the single contrast needs 107 raw clusters). Share-alike records can be analysed; the
project redistributes none of the raw tables. The licence statements are the depositors' own and may differ from the upstream terms of the underlying data; that gap is not closed by this note and is carried
into the freeze record as an open item for the Zenodo records (record statement only). No candidate has a missing licence statement, so the missing-licence item of the freeze package concerns upstream
terms, not the records.

Paper, deck, Explorer: unchanged; no figure of the paper depends on these classes.
