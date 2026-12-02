# OpenAlex in C6 / P-NEST: disposition

Date: 2026-12-02. Structural reading of the raw snapshot only; no detector, score or injection.

The frozen `openalex` view holds five relational CSV tables, so the structural dry run for `C6 / P-NEST` fails with
`no_table`: no JSON-lines document file exists. The raw snapshot (`data/acquired/openalex_works/2026-11-21/raw`, 1,000
sampled works) is natively nested, so the failure comes from the frozen view, not from the data.

`research/openalex_nested.py` builds one document per work from that snapshot. Authorships keep their nested
institutions, topics and referenced works stay arrays. Author identifiers are pseudonymised with the registry salt;
display names, ORCID iDs, raw author names, raw affiliation strings and landing or PDF URLs are dropped at every depth.
Result on the snapshot: 1,000 documents, 73 distinct structural paths, 31 of them array paths. No frozen file, digest or
manifest was changed, and the view is not registered in the readiness evidence.

Remaining step, which is governed and therefore not done here: register the view as an additive registry dataset for
`C6 / P-NEST` (new view name and digest, readiness fact, golden manifest entry) together with the `nested_path` amendment
in `unit_amendment_proposals.md` (D-13). Until then `openalex` keeps `C5 / P-REL` as its passing participation and the
count stays 245 / 246. The C6 participation is expected to pass structurally once registered, and `openalex` remains in
the `below_floor_descriptive_or_sensitivity` cohort, so its evaluation is descriptive or sensitivity work, not
confirmatory.
