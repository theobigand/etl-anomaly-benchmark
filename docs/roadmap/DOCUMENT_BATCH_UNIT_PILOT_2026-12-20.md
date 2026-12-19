# Document-batch unit: synthetic validation pilot (2026-12-20)

Status: exploratory engineering validation on simulated documents, run with the same scoring code as the event-window pilot after its recorded amendment (a binary
rule alerts when violated). It does not approve the unit, touches no real store and changes no registry; the unit stays proposed. Tool: `tools/document_batch_pilot.py`
(its docstring is the protocol, committed with the code before the recorded run). Record: `document_batch_pilot_2026-12-20.json`.

## Design

Nested documents flattened to field paths, five fields plus three optional fields present with their own probability (0.3, 0.1, 0.05), and a second shape with four more
optional fields. Batch size is Poisson around 200. 100 batches per run, 10 seeds per shape, first 40 percent reference, next 20 percent clean validation, last 40 percent test with
30 percent faulted. Five carried-over faults (partial load, duplicate load, stale batch, null spike, schema drop; the last removes one field, or the whole `user` subtree at
the highest level) at three levels each. The profile separates a field that is absent from a document from a field that holds null. Detectors and thresholds as in the event-window
pilot: a rules detector (batch-size range, exact repeat of an earlier batch, absent or null share above the reference maximum), distribution distance, k-nearest-neighbour distance
and isolation forest, the last three at the 0.95 quantile of clean validation scores.

## Findings

1. The rules detector finds partial loads, null spikes and removed fields at every level (recall 1.00) and a duplicated batch at the two higher levels, but its clean false-alert rate is
   0.155. The rule has one range check on size and two checks (absent, null) per field, each against the reference maximum of only 40 batches, so a window of clean batches trips at
   least one of many independent checks. A rule that checks many fields needs a per-check allowance, or its false alerts grow with the number of fields.
2. The three profile detectors have clean false-alert rates of 0.077 to 0.100 on 20 validation batches, again above the nominal 0.05 and near the 0.093 expected from the quantile at that size.
3. The k-nearest-neighbour detector finds a field removal at every level (1.00), a null spike at the higher two levels (1.00; 0.33 at the lowest) and a partial load from the lowest level (0.88),
   while distribution distance and isolation forest do not see field removals (recall 0.00 to 0.21): the shares of the category carry no information about absent fields, so detector
   success depends on the profile carrying absence and null shares.
4. Stale batches are found only by the exact-repeat rule (0.73 to 0.83); the profile detectors stay at 0.00 to 0.08.
5. The second shape (four more optional fields) is pooled with the first here; the cells are 17 to 25 batches each, so single recalls are noisy.

## Not done

Real document stores, a promoted `research/` implementation (a governed module with policy entry and mutation record), type-change and nesting-depth faults, per-check
allowances for the rules detector, and an approved unit definition. Findings 1 and 3 should shape the proposal: per-field rules need a stated false-alert allowance, and the profile
must carry absence and null shares.
