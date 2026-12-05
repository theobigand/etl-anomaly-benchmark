# Study E2: structural protocols P-SEQ, P-REL and P-NEST (registered 2026-12-04, before any run)

Purpose `exploratory`; evidence class exploratory, not confirmatory.

## Questions

1. Do the rule baseline and the classical ML family differ, per operator, on event sequences, relational links and nested
   paths, and does that depend on the fault mechanism?
2. Does a path-scoped fit (one model on the target path only) make the neighbour detectors feasible on P-NEST, where the
   pilot's pooled all-paths fit timed out on `clinicaltrials_gov`, and does it change recall?
3. How do two distinct mechanisms of the same defect class compare (order swap versus event drop; absent field versus wrong
   type)?

## Population (outcome-blind)

Every cluster that is unexposed, meets the registered floor and has only structural participations: 23 clusters, P-SEQ 4,
P-REL 17, P-NEST 2 (the `planned_exploratory_structural` disposition, 24 groups; where a cluster has two groups the one with
more units is used). No reservation: confirmatory sizing is defined on the primary protocols P-TAB and P-TS only.

## Arms

| Protocol | Operator (severity) | Fit |
|---|---|---|
| P-SEQ | adjacent swap (registered) | pooled |
| P-SEQ | event drop, 1 event per labelled trace | pooled |
| P-SEQ | event drop, 3 events per labelled trace | pooled |
| P-REL | foreign key replaced by an absent key (registered) | pooled |
| P-NEST | path removal (registered), type change (1) | pooled and path-scoped, each |

Detectors: the protocol's constraint rule baseline and the seven classical detectors; 296 runs. One seed per participation,
derived from the owner seed, group and protocol, shared by arms and detectors. Positives follow the registered rule
(max(20, 1 percent of units)), so test sets under 2,000 units have a recall ceiling below 1 and clusters are compared within,
not across, ceilings.

## Engine changes registered with this study (tested, see `research/tests/test_structural_operators.py`)

- P-SEQ `drop_event` and P-NEST `type_change` operators, with an effectiveness check (an operator that changes nothing fails
  the run and is recorded).
- P-NEST `path_scoped` preprocessing: fit and score on the target path only. Evaluated units are unchanged.
- P-REL referential closure: when the parent table was cut by the row cap, child rows whose key is absent from the cut parent
  are removed and counted (`orphans_dropped`); a complete parent keeps its natural orphans.
- P-TS series are held as float before injection (E1b amendment).

## Reading rules

The constraint baselines read exactly the property an operator breaks, so their recall is a harness ceiling, not a finding
about rules in general. Results are reported per protocol and arm with cluster-level uncertainty and Holm correction over the
arms of this study; failures and timeouts stay in the denominator.
