# Documented constraints on natural faults not yet read (frozen)

Committed before the dataset catalogue below was listed, before any notice of a dataset outside the earlier studies was
read and before any of their data files was downloaded. Any later change is an amendment recorded in this file with its
date and reason; results obtained before it are kept.

## Status

Evaluation on incidents not used to form the hypothesis. The incidents are past ones, so it is not prospective in time,
except for corrections published after this commit, which are reported separately. It is not the sealed confirmatory
experiment and opens no reserved data.

**Already seen:** every notice of the twelve datasets of `ONS_INCIDENTS_PROTOCOL_2026-12-29.md`; in search results,
2026 correction notes on consumer trends, the second estimate of GDP, household disposable income and the balance of
payments. None of those is eligible here.

## Claim under test

A fault in a producer's own processing mostly leaves the producer's documented relations true or lies outside them, so
those relations identify only a small part of the wrong values.

## Producers and datasets

1. Office for National Statistics: every time-series dataset with a previous-versions page, other than the twelve
   already screened.
2. A second producer, only if it publishes (a) a notice stating an error of its own processing, (b) the file as issued
   before the correction and the corrected file, both public without registration or personal details, and (c) series
   definitions or classification codes. The search for one is reported whether or not it succeeds. Adding one is an
   amendment made before any of its values is read.

## Incidents and labels

Eligibility and labels are those of `ONS_INCIDENTS_PROTOCOL_2026-12-29.md`: own-processing error stated by the
producer; superseded and next file both downloaded; a wrong value is a series and period present in both that differs
by more than 0.1%, restricted to what the notice names. One described error in several datasets or versions is one
incident cluster. Supplier errors, methodology changes, labelling and spreadsheet-only errors are excluded.
Eligibility is decided from notice texts alone and committed before any data file of the listed incidents is
downloaded.

## Constraints and when they apply

Assigned only from the faulty release, earlier releases and documentation dated before the faulty release. The
corrected file, the notice and the labels play no part.

| Source of the relation | Rule | Reported as |
|---|---|---|
| Classification codes in series labels | a code is the sum of the codes one level below it, same measure, price basis, adjustment and frequency | declared |
| Stated identities | balance = credits minus debits (exports minus imports), and totals the producer's labels or documentation name with their parts | declared |
| Period aggregation | annual = sum, or mean for indices and rates, of its quarters or months | inferred from history: kept only where the preceding release satisfies it in every year |

Chained-volume sums across items are never assigned. A declared relation broken by the preceding release beyond
rounding is reported twice: kept, and dropped. Documentation available only in a later edition is labelled
retrospective and reported separately. The implementation is committed before any data file is downloaded.

## Measures and operating point

Operating point: the rounding allowance of the earlier study. Per incident cluster:

- **Coverage:** share of wrong values in an evaluable relation.
- **Violated:** share in a broken relation.
- **Specific:** share in a relation broken in the faulty file and holding in the corrected file. Primary quantity.
- **False alerts:** share of unchanged values of the faulty file flagged.
- **Localisation:** with k wrong values, share of wrong values among the k highest scores; ties shared.
- **Comparison:** the previous-release check of the incident protocol, at the same false-alert rate.

Intervals: 10,000 cluster bootstrap resamples, seed 20261230.

## What would follow

Fixed before any count:

| Result on the specific share, cluster mean and 95% interval | Conclusion |
|---|---|
| Upper limit below 25% | the claim is supported on these producers and these relations |
| Lower limit above 25% | the claim is challenged |
| Otherwise, or fewer than five incident clusters, or fewer than 30 wrong values | inconclusive |

A result never extends to metadata that was not evaluated. Another implementation or another dataset of the same
producer is not independent confirmation.

## Amendment 1 (2026-12-30, after the notices, before any data file)

Eligible notices are listed in `tools/unseen_constraint_cases.py` with the exclusions and their grounds. Two changes:

1. **Metadata before values.** Series titles are needed to write the identity rules. The files are downloaded, only
   their header rows (identifiers and titles) are read, and the mapping and evaluation code is committed before any
   value is read.
2. **A low share needs adequate coverage.** If fewer than half of the wrong values are in an evaluable relation, an
   upper limit below 25% is reported as **inconclusive**: a missing relation cannot then be told from an incomplete
   mapping. A lower limit above 25% still challenges the claim.

No second producer with superseded files, a stated processing error and series codes, all public without registration,
was found in the searches made (statistical agency errata pages of the United States Census Bureau, Bureau of Labor
Statistics and National Center for Science and Engineering Statistics show reissued tables without the superseded
file). The search was short and is not exhaustive.
