# Valid but wrong values: registered protocol (2026-12-27)

Registered before the fault was injected or any detector run. Exploratory, six exposed tables. The owner
approved the design on 2026-12-27.

## Question

A value can be legal for its column and wrong for its row. Under the external generator this fault
(`CategorySwap`) was almost invisible to every method. Is that a weakness of the methods tested, or do the other
columns simply not say what the value should be?

## What earlier studies did, and did not

- The mechanism-sensitivity study exchanged values **between two columns** of a row and reversed ordered pairs;
  it did not replace a value by another legal value of the same column.
- `invalid_category` writes a level that does not exist; a constraint sees it by construction.
- The load study permutes two columns within a batch and scores batches, not rows.
- Structural and aggregate operators break declared constraints.
- The external generator study did inject this fault, with no measure of whether the column was predictable and
  no method that models one column from the others.

Predicting a cell from the other cells to find errors is established (conditional anomaly detection, error
detection tools such as HoloClean and Raha). The contribution sought is not a new method: it is to measure, on
this benchmark, how much of the blind spot is the method and how much is the data.

## Fault

Tables: the six of the generator study. Eligible columns: non-numeric with 2 to 50 levels in the training rows.
At most 8 per table, drawn with the run seed from the eligible ones, without looking at predictability. One
column per run; the registered number of faulty test rows, drawn among rows with a value; each replaced by
another level drawn from the column's training frequencies. Two owner seeds (those of the earlier studies).

## Predictability, measured on training rows only

For each column, three-fold cross-validated error of a gradient-boosted classifier from all other columns (at
most 5,000 rows), against always predicting the commonest level: `lift = max(0, 1 - error / majority error)`.
**Predictable:** lift at least 0.5. **Unpredictable:** lift below 0.1. **Partly:** between.

## Methods, all reading training rows only

1. Generic rules, fitted constraint rules, and domain constraints read from the training rows.
2. Isolation forest, nearest neighbours and autoencoder on the encoded representation (5,000-row cap).
3. **Conditional model**: one gradient-boosted classifier (library defaults) per eligible column, predicting it
   from all others. A cell's surprise is minus the log probability of the observed level, ranked against the
   same column's surprise on the clean validation rows; a row's score is its highest rank over columns, ties
   broken by the surprise itself. It is **not** told which column was damaged.
4. A reference that **is** told the column (privileged, never compared as a method).

Same 1% alert budget and the same selection rule as the engine for every method.

## Quantities and reading rules, fixed in advance

Recall per run; per table the mean over columns and then over methods of a family where stated; over tables a
90% cluster-bootstrap interval; each seed set separately.

- **Primary contrast:** conditional model minus the mean of the three learned detectors.
- **Second:** conditional model minus domain constraints from training rows.
- The blind spot is called **partly a matter of method** if the primary contrast is above zero with its interval
  excluding zero in both seed sets, and the conditional model's recall on predictable columns is at least 0.10
  higher than the learned detectors'.
- It is called **mostly a matter of the data** if, on unpredictable columns, the privileged reference recalls
  below 0.10 in both seed sets.
- Both can hold. Recall is also reported by predictability group, with the number of columns and tables in each;
  a group with fewer than three tables gets no interval.

## Limits stated in advance

Six exposed tables, injected faults, replacement drawn independently of the other columns (a real confusion
between similar levels would be harder), one conditional model with default settings, clean training rows
assumed. The privileged reference is a strong model, not a proven upper bound.
