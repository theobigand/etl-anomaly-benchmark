# The 15 ungrouped records: provenance and licence disposition (2026-12-05)

Scope: the 14 Monash forecasting-repository series and `openfda_drug_label` left ungrouped by the 2026-12-04 reconciliation. No group
was created, no record was added to a panel, and no view was built. Machine-readable rows: `dispositions.json`.

## Method

For each Monash record the public Zenodo API record was read directly (title, licence field, access right, cited sources). A
bounded read-only research pass gave the first summary; every title, licence field and cited source was then re-read from the API
and agrees. The openFDA terms page was read directly and the CC0 statement and its carve-outs were checked in the page text.

## Findings

- All 14 Monash records are open access with the Zenodo licence field `cc-by-4.0`. That is the compiler's licence. None of the
  records states the upstream provider's terms, and the upstream terms were not read for any of them (providers include SILSO,
  Johns Hopkins CSSE, AEMO, Caltrans PeMS, a Kaggle dataset, the NN5 and KDD Cup 2018 competitions, Oikolab and four R packages).
  Under the rule that a compiler-level licence is not sufficient, none of the 14 is usable in a scored experiment now.
- Independence: each series comes from a different upstream measurement system, but they share one compiler and curator and were not
  registered as views. Two pairs need care: 4656014 and 4656022 are both taken from the R package `expsmooth`; 4656027 (AEMO) and
  4659727 (tsibbledata Australian electricity demand) are both Australian electricity data, and whether they share a provider is not
  established. None is added to the independent-cluster count.
- `openfda_drug_label`: the FDA terms state public domain under a CC0 1.0 dedication unless otherwise noted, so the licence is not
  the blocker. Caveats: individual works can be marked as not public domain; the label API states its content is not altered or
  verified by FDA. It is one generating system (a single provenance, not a family of sources). It has no governed view yet, so it
  is not scoreable. Candidate use: P-NEST, exploratory only, after a view build with new digests and an additive registry entry.

## Dispositions

| Record set | Disposition | Next step that would change it |
|---|---|---|
| 14 Monash series | `blocked_upstream_terms_not_read` | read each upstream provider's terms; then a governed view build and additive registration |
| `openfda_drug_label` | `licence_cleared_view_build_pending` | governed view build (builder, digests, registry entry, tests, mutation record) |

## Not done

No upstream terms were read (14 providers), no view was built, the independence of the two flagged pairs was not resolved, and the
Zenodo and terms-page text was read on 2026-12-05 only.
