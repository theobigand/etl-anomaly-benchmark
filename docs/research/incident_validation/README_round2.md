# Taxonomy validation against public incidents: second round, 23 incidents, two blind coders (2026-12-19)

Scope and honesty limits. This is model-assisted validation, not human validation. The 16 new records (I8 to I23) were
collected from primary engineering post-mortems by one delegated model reader that did not see the taxonomy
(`records_round2.json`, search log `round2_search_log.md`, with 10 rejected sources). The fetch tool returned model-written
summaries of the pages, not verbatim text, so every record is a reader's account of its source; 14 are marked high evidence
(full page arrived) and two medium. Round one's seven records (I1 to I7) were coded again under the new rule. The coding rule
was written by the project, which also wrote the taxonomy (`coding_rule_v2.md`, committed before any round-2 coding: the
primary label is the symptom, the mechanism is recorded separately). Two separate model instances, C and D, coded all 23
incidents alone and without reading each other or the round-one codings; neither wrote the taxonomy. Their files are
`coding_C.json` (sha256 `b53cd2ed3798159e6a45b52fa5a35810ae908bbdccde6e3703f20c20e8b6ff45`) and `coding_D.json`
(`d26474c6db9d2d97eeb8e8bc607ace56f3b702a518a5f28daefca953b84d2abd`). They share a model family, so their agreement is not
independent evidence in the way two human coders would be. Agreement computed by `tools/incident_agreement.py`
(`agreement_round2.json`).

## Result

- Exact agreement on the primary label: 15 of 23 (0.65); Cohen's kappa 0.58, percentile bootstrap interval over incidents
  0.35 to 0.78. Round one (7 incidents, a different rule, one coder who wrote the taxonomy) gave 0.43 and 0.22; the two rounds
  differ in rule, coders and sample, so the rise is not a clean effect of the rule.
- NONE (no leaf matches the symptom): 3 of 23 for C, 2 of 23 for D. Both coders use NONE for the GitHub two-data-centre
  divergence (I10) and for the Astronomer scheduler crash loop (I16, no data effect stated by the source).
- The eight disagreements: stale data against a gap (T3 against T4: I3, I23, and I9 where D chose a resource leaf), job failure
  or partial publication (X3) against a symptom leaf (I1, I12, I18), a partial load against a partial gap (I4), and silent
  value corruption against a partial load (I5).
- Mechanism categories (C): software defect 8, operator error 3, capacity or overload 3, infrastructure 2, configuration 2,
  upstream change 2, migration 2, other 1. The coders disagree on whether a job succeeded silently in two incidents (one says
  unclear): 6 and 5 incidents are coded silent, which supports the property proposed in round one but remains a model reading.

## What it supports and what it does not

- Where the symptom is a data defect the coders mostly agree; the disagreements concentrate on boundaries the taxonomy states
  loosely (late against missing, execution failure against its data effect). Those are candidate clarifications of leaf
  definitions T3, T4 and X3, not changes to the taxonomy; none is applied.
- Two incidents have no matching leaf for both coders, which keeps the round-one proposal open (control-plane and
  storage-layer faults have no data-level leaf), and a third reports no data effect at all.
- No primary source was found for a schema change or a duplicate-record incident, so those mechanisms are not covered by this
  corpus; the real-incident coverage says nothing about injected-fault design.
- It does not show that the taxonomy is valid, only that two blind model coders agree on 65 percent of 23 incidents under a
  symptom-first rule.

## Not done

Human coders, full-text verbatim reading of every source, the 20-incident target met only by count (23) and not by reader
independence, taxonomy changes, and sources for schema-change and duplicate-record incidents.
