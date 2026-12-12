# Taxonomy validation against public incidents: blinded two-coder pilot (F-02, #310), 2026-12-12

Scope and honesty limits. Seven real, publicly reported incidents; two coders, both model instances. Coder A is the model that wrote the taxonomy mapping, so it is not independent of the taxonomy; coder B received only the incident text and the leaf definitions and never saw A's coding (A's file was frozen first, sha256 `07efc5dc9b5fab47300dd9f971794760265494c951bb359771107a26b9a7a3ae`). This is model-assisted validation, not human validation. Seven incidents give an agreement estimate with no useful precision; it is a pilot. The incident records were extracted from the pages by a delegated fetch reader (model-assisted), not by hand, and one source (the New Stack article) could not be read. Real incidents are kept apart from the synthetic incident catalogue (`etl_anomaly_taxonomy_incident_coverage.md`) and from injected faults.

Sources: two primary reports of the affected organisation with high evidence (LinkedIn Hadoop 2020, Amplitude 2016), two Cloudflare reports (2023 analytics outage, 2024 lost logs; analytics and logging part only), two first-person retellings by one author (medium evidence), one vendor anecdote (low evidence, unnamed company). `records.json` holds the records; `coding_A.json` and `coding_B.json` the codings.

## Result

| Incident | Coder A | Coder B | Agree on the primary label |
|---|---|---|---|
| I1 LinkedIn, reimaged Hadoop hosts, lost blocks | NONE (nearest B1) | NONE (nearest B1) | yes |
| I2 Amplitude, deleted metadata tables | NONE (nearest T3) | T3 | no |
| I3 Cloudflare 2023, facility power loss | NONE (nearest T4) | T4 | no |
| I4 Cloudflare 2024, blank config, 55% logs lost | B1 | NONE (nearest X3) | no |
| I5 renamed upstream field | S5 | S5 | yes |
| I6 empty partition processed as success | B1 | B1 | yes |
| I7 timestamp bug dropped 12% of records (low evidence) | B1 | NONE (nearest B1) | no |

- Exact agreement on the primary label: 3 of 7 (0.43); Cohen's kappa 0.22 (chance agreement 0.27). Treating NONE as its nearest leaf, the best-fit leaf agrees on 6 of 7 (0.86); the one remaining disagreement is I4 (B1 against X3).
- Reading: where an incident is a data anomaly (schema rename, empty batch) both coders choose the same leaf. The disagreements are about whether a leaf must match the mechanism or only the symptom. A coded the mechanism strictly (NONE for infrastructure causes), B coded the observed symptom (T3, T4). The coding rule was not specific enough; it has to state that the primary label is the symptom, with the mechanism recorded separately.
- Unmapped: no leaf covers loss or corruption of data at rest (I1; both coders), and no leaf covers a delivery failure caused by a control-plane error that fails open and overloads a buffer (I4; B called it NONE, A mapped the symptom to B1). Mechanisms of I2, I3, I4, I7 are operational or infrastructural, outside what a detector on the data can see; they appear only through their symptoms (staleness, gaps, partial loads).
- Four of seven incidents were silent in the sense that jobs reported success while data was wrong or missing (I5, I6, I7, and I4 for log loss); the taxonomy has no property for it.

## Taxonomy proposals (not applied)

Proposals from coder B, and the evidence for each. None is applied to taxonomy v0.2: seven incidents, two model coders and one non-independent coder are not enough to change leaves.

1. Data loss or corruption at rest (I1). Supported by both coders; candidate leaf for v0.3.
2. A "silent success" property (job green, data wrong or missing) as an attribute of leaves rather than a leaf (I5, I6, I7).
3. Control-plane failure with fail-open behaviour distinct from X3 (I4); one incident only.
4. Transformation-induced record drop (I7); low-evidence source; needs a better source.
5. Late-then-caught-up against permanently stale (I2, I3); consistent with T3 and T4 as written.

## Next steps for F-02

- Fix the coding rule (symptom first, mechanism second) and repeat with at least 20 incidents from primary reports, read in full by a person or at least in full text, with a coder who did not write the taxonomy.
- Candidate sources: further engineering post-mortems of data platforms; the first-person retellings should be replaced by primary ones.
- Real-incident coverage does not validate the injected-fault design: it only checks that observed symptoms have a home in the taxonomy.
