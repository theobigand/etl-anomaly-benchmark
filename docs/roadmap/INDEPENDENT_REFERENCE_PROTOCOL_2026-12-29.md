# Outside references for the exchange rates of 3 August 2026 (#521)

Registered before any value of a reference source was downloaded or read. The owner approved the design on
2026-12-29. Retrospective and exploratory.

**Seen before this protocol:** the Federal Reserve's faulty (ALFRED vintage 2026-08-10) and corrected (2026-08-17)
values of every affected series, and the results of the checks inside that publication. No reference value.

## Sources and eligibility

A source is eligible if another institution compiles it from its own collection with a documented method that does
not use the H.10, publishes it each business day, so before the H.10 of 10 August, has 250 earlier days, and covers
at least 15 of the 23 currencies.

| Source | How it is produced | Reading time |
|---|---|---|
| European Central Bank euro reference rates (primary) | [concertation between central banks](https://data.ecb.europa.eu/methodology/exchange-rates), published about 16:00 CET | about 14:15 CET |
| Bank of Canada daily average rates (secondary) | [average of market quotes through the day](https://www.bankofcanada.ca/rates/exchange/background-information/) supplied by LSEG | 08:00 to 16:00 New York |

The H.10 gives New York noon buying rates certified by the Federal Reserve Bank of New York. The three observe one
market at different times. That they are measured separately is documented; that they share no data vendor anywhere
is not established. Both reference files are today's downloads, not the files as issued on 3 August.

## Conversion and scores

Each reference is converted to the H.10 quotation of the currency, through the euro or the Canadian dollar (US
dollars per unit for the euro, Australian and New Zealand dollars and sterling; units per US dollar otherwise). The
score of a currency on a day is the absolute log ratio of the H.10 value to the converted reference.

Calibration, per currency and source: the 250 common days before 3 August, read from the faulty publication, which
is what was available. Two operating points, both fixed now: a tolerance at the **largest** of the 250 scores, and at
their **99th percentile**. A score above the tolerance is an alert.

**Dollar index.** Only the advanced-economies index is recomputed: the absolute difference between its daily log
change and the weighted log change of the references, with the Board's published weights of its basket, calibrated in
the same way. The broad and emerging-market indexes are not checked if their baskets are not covered.

## Controls and measures

Same check on the corrected publication; on the 250 days before the calibration window (background rate); on 4 to 7
August in the faulty publication; on any currency of the release whose 3 August value was not changed. Reported:
affected currencies with a reference (coverage), affected currencies flagged (recall), flags on unaffected cells
(false alerts), share of 3 to 7 August flags that fall on affected cells (localisation), and the currencies with no
comparable reference. No reference, tolerance or score is changed after the values are read.
