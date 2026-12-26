# Disposition of structures that stay unevaluated (2026-12-26)

For #329. Generated from `verification/evidence/coverage/group_coverage_matrix_2026-12-23.json` (one disposition per
group) and the small-source study records (`verification/evidence/exploratory-e4-small-sources-2026-12-06/`:
`selection.json` for reasons per protocol before the runs, `utilization/inventory.json` for reasons after them). No
detector was run for this record. The 23 reserved and 9 reserved outcome-exposed groups are not listed: they stay
sealed or excluded from confirmation as before.

| Group | Disposition | Recorded reason |
|---|---|---|
| `a_day_in_daylight` | descriptive profile only | P-SEQ: below_small_source_floor: 20 test units, need 100 |
| `cpsc_recall_notices` | descriptive profile only | P-NEST: load_failed: DataQualityFailure: no nested object path |
| `edp_wind_farm_portugal` | excluded with evidence | P-TS: below_small_source_floor: 2 test units, need 100 |
| `epa_aqs` | excluded with evidence | P-TS: below_small_source_floor: 0 test units, need 100 |
| `fda_maude` | excluded with evidence | P-NEST: load_failed: DataQualityFailure: no nested object path |
| `federal_register` | descriptive profile only | no run could inject faults: too few usable units for the operator |
| `fraunhofer_iee_care_wind_b` | excluded with evidence | P-TS: below_small_source_floor: 1 test units, need 100 |
| `gene_ontology_consortium_annotations` | attempted without result | every pilot run failed a precondition of the fault operator (correction of 2026-12-23) |
| `github_advisory_database` | descriptive profile only | P-NEST: represented_in_cluster: a larger group of this cluster is selected |
| `gtfs_fr_optymo` | excluded with evidence | no run could inject faults: too few usable units for the operator |
| `loghub_collection` | descriptive profile only | P-SEQ: below_small_source_floor: 45 test units, need 100 |
| `met_museum` | descriptive profile only | P-NEST: load_failed: DataQualityFailure: no nested object path |
| `mimic_iv_bidmc` | excluded with evidence | every run was refused: the injected positives or alerts fall below the profile floor |
| `mitre_attack_knowledge_base` | attempted without result | every pilot run failed a precondition of the fault operator (correction of 2026-12-23) |
| `moodle_lms_events` | excluded with evidence | P-SEQ: below_small_source_floor: 60 test units, need 100 |
| `nist_nvd` | descriptive profile only | P-NEST: represented_in_cluster: a larger group of this cluster is selected |
| `openalex` | descriptive profile only | P-REL: load_failed: DataQualityFailure: no single-column declared foreign key with both tables; P-NEST: load_failed: StopIteration |
| `seattle_fire_911_dispatch` | descriptive profile only | P-SEQ: load_failed: DataQualityFailure: no case and event-type column pair |
| `stackexchange` | excluded with evidence | P-REL: load_failed: DataQualityFailure: no single-column declared foreign key with both tables |
| `unisg_smart_factory` | excluded with evidence | P-TS: below_small_source_floor: 67 test units, need 100; P-SEQ: below_small_source_floor: 71 test units, need 100 |

## Items carried from earlier issues

- **The 94 older pool tables** outside the numeric typed experiment were taken by the separate mixed-schema protocol
  (`verification/typed_mixed.md`, earlier issue #77), registered before its runs and never pooled with the numeric one.
- **Eight tables under 200 rows** (from the older table pool): not run. The registered rule of the typed experiment
  (`verification/typed_mixed.md`) excludes them because six groups of faults cannot be split 70/15/15; running them would
  relax eligibility, which #329 rules out.
- **Nested registration of OpenAlex**: not built. Its frozen view holds relational tables and no JSON-lines file, so
  the nested protocol cannot load it. An additive view would serve no registered study.

## Criteria

The 20 excluded or unresulted groups above each have a disposition and a reason. No new protocol was introduced; the
sequence, relational and nested protocols used by the structural and small-source studies were registered before their
runs. The small-source profile has lower floors, was registered as a separate exploratory profile and is never pooled
with the registered studies.
