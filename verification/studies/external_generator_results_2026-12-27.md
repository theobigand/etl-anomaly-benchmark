# External fault generator: results (issue #538, 2026-12-27)

Protocol `docs/roadmap/EXTERNAL_GENERATOR_PROTOCOL_2026-12-27.md`, registered before the run. Exploratory, six
exposed tables. Output: `verification/evidence/external_generator_2026-12-27/report.json`; rows and generated
columns in the durable store `external_generator_2026-12-27`.

**Run.** Generator: `tab_err` 0.2.1. The reproduction gate matched all stored runs on the six tables (no
difference). 3,240 rows, no failed run. 56 of 324 generation runs changed no cell and are not applicable for
every arm alike: `Mojibake` 36 (every one, so this type was never evaluated), `Outlier` 8, `Replace` 5,
`WrongUnit` 4, `Typo` 3. Applied runs changed on average 92% of the requested rows. The first launch stopped
after the gate, before any generated table, on a wrong argument; it was fixed, committed and relaunched.

## The registered reading

Recall at the 1% budget; mean within each kind of fault, then over kinds, then over tables; 90%
cluster-bootstrap interval. Seed pairs are the two owner seeds.

| Claim | External, seed set 1 | External, seed set 2 | Internal (two seed sets) | Reading |
|---|---|---|---|---|
| Encoding helps learned detectors | +0.159 [0.077, 0.243] | +0.128 [0.053, 0.213] | +0.074, +0.081 | **holds** |
| Encoded detectors beat generic rules | +0.154 [0.101, 0.205] | +0.064 [0.028, 0.101] | +0.204, +0.196 | **holds** |
| Clean-table domain rules beat generic rules | +0.464 [0.372, 0.554] | +0.488 [0.437, 0.541] | +0.606, +0.596 | **holds** |
| Training-row domain rules lead encoded detectors | +0.266 [0.172, 0.363] | +0.384 [0.319, 0.446] | +0.340, +0.337 | **holds** |

## Where the two generators disagree

- **Size.** All arms recall less under the external generator (clean-table domain rules 0.54 and 0.63 against
  0.77 and 0.78; encoded detectors 0.23 and 0.20 against 0.37 and 0.38). Severity was not matched, so this is
  not a statement about which generator is harder.
- **Lead of domain rules over generic rules** is smaller outside: difference -0.14 [-0.31, 0.03] and
  -0.11 [-0.19, -0.03]; only the second excludes zero.
- **Encoded against generic rules**: -0.05 [-0.14, 0.05] and -0.13 [-0.21, -0.06]; again only one seed set.
- **Gain from encoding** is larger outside in the first seed set (+0.085 [0.037, 0.133]) and not clearly so in
  the second (+0.047 [-0.000, 0.099]).

## Secondary, descriptive

The split by kind was added after the run.

- The gain from encoding comes from **text and missing-value faults**. On numeric faults the encoded detectors
  recall *less* than numeric-only ones under both generators (external 0.15 against 0.20 and 0.21; internal 0.32
  and 0.30 against 0.38 and 0.36). "Encoding helps" is a statement about a mix of fault kinds, not about each.
- `CategorySwap` (a valid level in the wrong place) is almost invisible to every arm: domain rules below 0.01,
  encoded detectors 0.05 and 0.10. No method here reads the dependence between columns well enough.
- Generic rules depend on the seed set for missing values (0.04 and 0.19 external).

## What this supports

The four contrasts do not depend on this project's own injectors, for one independently written library, on
these six tables, with single-column cell faults. It is not evidence about natural faults, not a confirmation on
unseen data, and says nothing about other libraries, or about semantic or relational faults.
