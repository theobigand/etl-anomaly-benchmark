# Licence and origin table of the 177 listed candidates (2026-12-20)

`tools/candidate_provenance.py` joins the unfrozen candidate list with evidence that already exists: catalogue licence of the OpenML and Zenodo
selections, the model-assisted origin readings (catalogue descriptions only, no data row read), and, for the 21 earlier groups, the acquired
source registry. It is the part of amendment condition 2 that metadata can settle: where a licence or origin is present, and where it is absent.

Result (`provenance.json`):

- Licence present for 172 of 177 records. 143 carry a Creative Commons attribution or public-domain statement and 2 a share-alike or database licence; 6 carry
  non-commercial terms (CC BY-NC, BY-NC-SA), which allow research use; 5 are labelled only "Public"; 1 is research-only; the earlier registry labels 15 as "open".
- Licence not found by the join for five earlier groups: `cubico_kelmarsh`, `fugaku_riken`, `montreal_contracts`, `pnnl_epri_bess`, `uci:760`. Their
  terms were read at acquisition in earlier work but are not joined here; they stay unconfirmed until read again.
- Origin class present for all 177 (21 from the earlier registry). Three are `unstated`; 27 are Kaggle mirrors and 5 course projects, which the
  cautious reading already merges into blocks.

Limits: the licence and origin are the catalogue's statements, read by a model-assisted reading of descriptions; upstream terms of a mirrored table
are not read, and a catalogue licence is not a legal opinion. Nothing here changes the candidate list, the freeze or the reserve.
