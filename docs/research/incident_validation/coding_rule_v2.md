# Coding rule v2 for the second taxonomy validation round (fixed 2026-12-19, before any round-2 coding)

Context: the first pilot (seven incidents, two coders) disagreed mainly on whether a leaf must match the mechanism or only
the symptom. This rule settles that before the second round. It was written by the project, which also wrote the taxonomy; the
coders of this round are separate model instances that did not write the taxonomy, and each codes alone.

For each incident record, produce one entry with these fields:

1. `symptom`: one sentence on what is wrong with the data as an observer of the data would see it (missing, late, duplicated,
   wrong, malformed, unavailable), using only what the record states. If the record states no data-level symptom, write
   `none stated`.
2. `primary`: the id of the taxonomy leaf (docs/research/etl_anomaly_taxonomy.json, field `leaves`) whose SYMPTOM and
   definition best match the symptom, regardless of the mechanism or cause. Use `NONE` only when no leaf's symptom describes it.
   Never choose a leaf because of the cause; the cause belongs in field 3.
3. `mechanism`: one of `operator_error`, `software_defect`, `configuration`, `infrastructure`, `upstream_change`,
   `capacity_or_overload`, `migration`, `other`, plus one short free-text phrase. Not used to choose the leaf.
4. `nearest`: when `primary` is NONE, the closest leaf by symptom (or null if none is close).
5. `silent`: true if jobs or checks reported success while the data were wrong or missing, false if failures were visible,
   `unclear` if the record does not say.
6. `confidence`: high, medium or low.
7. `note`: at most two sentences, only if needed to justify a NONE or a low confidence.

Do not use outside knowledge of the incidents; use the record text. Do not read any other file of docs/research/incident_validation
except records.json and records_round2.json, and do not read the other coder's output.
