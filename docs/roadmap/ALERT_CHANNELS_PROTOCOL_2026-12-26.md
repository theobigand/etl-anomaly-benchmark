# Separate rule and model alert channels at a fixed budget: protocol (issue #524)

Committed before any score or value of this study was computed. Approved as recorded in
`APPROVED_DECISIONS_2026-12-26_RESEARCH_PROGRAMME.md`. Exploratory, injected faults, exposed data.
The hybrid follow-up results on the same data were known when this was written.

## Population and data

The clusters, arms, loads, splits, seeds, detectors and test fault realisations of
`HYBRID_FOLLOWUP_PROTOCOL_2026-12-24.md`. Test scores are the retained ones. New: the same faults,
severities and share injected into the **validation** loads (generator seeded with the cell and an
extra index, so it differs from the test draw). Models are refitted with the same seeds; the run
stops for a cluster whose clean validation scores differ from the retained ones.

## Policies

Alert budget B of clean validation loads: 0.05 (primary) and 0.10. With n validation loads,
K = floor(B n). A cutoff for k alerts is the (k+1)-th largest clean validation score; an alert is a
score strictly above it, so ties never alert.

- **Channels:** constraint rules plus one model (isolation forest; nearest neighbours). A load alerts
  if either channel does and counts once. The pair (k_rules, k_model) is chosen among all pairs whose
  union raises at most K alerts on clean validation loads, by the highest mean recall on the faulted
  validation loads. Overlap therefore frees budget for either channel. Ties: fewer clean alerts, then
  the larger rules count, then the smaller model count. Either count may be zero.
- **Sensitivity:** the pair chosen leaving out the evaluated mechanism, since choosing with the same
  fault operators as the test is optimistic.
- **Comparators:** rules alone and each model alone at K; the three existing fusion pipelines under
  their registered pooled rank at B; the distribution distance alone at K.

## Measures and analysis

On test loads: recall on effectively faulted loads, false-alert rate on unchanged loads, share of
faults found by rules only, model only, both, faults lost relative to rules alone, by mechanism and
cluster; the chosen split; scoring seconds per load and fit seconds per cluster (shared machine,
indicative only). Per cluster, the mean over seeds and cells; then the mean over clusters with a 95%
cluster bootstrap and paired differences from rules alone. Arms are never pooled. A policy is not
called better on recall when its false-alert rate is higher.
