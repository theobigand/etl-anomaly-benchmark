# Sample size of the complete contrast family, coherent scenarios and the design effect (2026-12-20)

Tool `tools/family_sizing.py`; record `family_sizing_2026-12-20.json` (grid and seed fixed in the tool before the run; 1,500 repetitions per cell; clusters in steps of 20, so each figure is a bound
of the form "between this value minus 20 and this value"). It opens no reserve cluster and reads no outcome of any benchmark unit; the standard deviations are planning values. This note authorizes nothing.

## 1. History of the smallest effect of interest (kept, not rewritten)

| Date | Event |
|---|---|
| 2026-12-04 | The smallest effect of interest is registered at 0.05 recall points (provisionally). The authorized pilot runs; its primary result (mean difference 0.044, interval -0.056 to 0.145, standard deviation 0.181, 15 clusters) becomes known the same day. |
| 2026-12-04 | The rule, with planning ratio 1.755 and design effect 1.3, gives 416 clusters at 0.05. No parameter is relaxed. |
| 2026-12-19 | An amendment proposes 0.10 because 0.05 is unaffordable. Three further reasons given with it were withdrawn on 2026-12-20 after a model-assisted methodological review. The amendment is not in force. |

Scientific relevance and statistical feasibility are separate questions. Nothing in the project establishes that 0.10 recall points is the smallest difference that matters to an operator; it is the smallest
effect that the corpus can confirm. A confirmatory result at 0.10 is a statement about differences of at least that size and is inconclusive about smaller ones.

## 2. What is defined for each of the three contrasts

| Contrast | Registered metric | Effect of interest | Planning standard deviation | Pilot data |
|---|---|---|---|---|
| rules against classical (a) | recall at 1 percent budget (primary, 2026-12-04); F1 at equal budget in the family version | 0.05 registered; 0.10 proposed | 0.181 pilot estimate (15 clusters); 0.318 = 0.181 x 1.755 registered planning value | yes |
| classical against neural (b) | F1 at equal budget | none registered | none | none (the pilot has no neural detector) |
| rules against neural (a + b) | F1 at equal budget | none registered | none | none |

Two consequences. First, the 142 clusters of the earlier sizing applied the recall-based planning values of contrast a to all three contrasts, including two contrasts of a different metric for which no
effect and no variance exists. Second, the three contrasts are linearly dependent on the same clusters (a + b is the third), so "all three equal 0.10" is not a possible state of the world; coherent
scenarios are used below. The requirement of 142 is therefore withdrawn for the family until a standard deviation and an effect are registered for b and a + b.

## 3. Requirements under coherent scenarios (effective clusters; raw clusters = effective x design effect)

Detector families have equal score variance, neural scores have k times the standard deviation of the others (k = 1, 2), and the family correlation is 0 or 0.5. "single" is contrast a alone at 0.05;
"Holm" is Holm over the three at 0.05; "joint" means every contrast with a true non-zero effect is rejected together; "marginal" is the least-powered of them. Scenario "equal gaps": a = b = delta and
a + b = 2 delta; "only a": a = delta, b = 0.

| delta | sigma of a | k | single (a) | Holm marginal, equal gaps | Holm joint, equal gaps | Holm joint, only a |
|---|---|---|---:|---:|---:|---:|
| 0.10 | 0.181 | 1 | 40 | 40 | 40 | 40 to 60 |
| 0.10 | 0.181 | 2 | 40 | 80 to 100 | 80 to 100 | 80 to 100 |
| 0.10 | 0.318 | 1 | 100 (analytic 82) | 100 | 120 | 120 to 140 |
| 0.10 | 0.318 | 2 | 100 | 220 to 240 | 220 to 240 | 260 to 300 |
| 0.05 | 0.181 | 1 | 120 | 120 | 140 to 160 | 160 |
| 0.05 | 0.181 | 2 | 120 | 260 to 320 | 260 to 320 | 340 to 380 |
| 0.05 | 0.318 | 1 | 320 to 340 | 340 | 440 | 460 to 500 |
| 0.05 | 0.318 | 2 | 340 | above 640 | above 640 | above 640 |

Reading, without choosing a design from any observed outcome:

- Contrast a alone, at the registered planning value 0.318 and effect 0.10, needs 82 effective clusters analytically (107 raw at design effect 1.3); the simulation, on a grid of steps of 20, agrees within one
  step (80 fails, 100 passes). The supply of 225 (cautious) to 259 (best case) raw clusters covers it. At the pilot estimate 0.181 it needs about 40 effective.
- The family needs 100 to 140 effective clusters only if the neural contrast has the same variability as contrast a and the registered 0.318 holds for all three. If neural scores are twice as variable
  it needs 220 to 300 effective clusters (290 to 390 raw at 1.3), which the supply does not cover. Whether the family fits therefore depends on a quantity (the variability of the neural contrasts) that
  nothing in the project measures.
- At 0.05 no variant fits except contrast a alone at the pilot estimate of the standard deviation (120 effective, 156 raw).
- Dependence between the contrasts costs a little (0 against 0.5 changes the requirement by one grid step) and does not rescue or sink any design; the larger driver is k.
- The gatekeeping design (a at 0.05; b and a + b by Holm only if a is rejected) needs the same clusters as Holm for the joint criterion in these scenarios (the second step cannot be more powerful) and
  has the advantage that a single contrast carries the primary claim.

## 4. Candidate designs (unresolved decision, listed for the freeze record)

1. Contrast a alone as the only confirmatory contrast; the other two are reported as secondary, with their own interval and no confirmatory claim. Needs no assumption on b or a + b, and fits the supply at
   0.10 under both standard deviations.
2. Gatekeeping: a first, then b and a + b by Holm. Same claim on a, plus confirmatory secondaries; sized for the least-powered secondary, so it fits only if neural variability is moderate.
3. Holm over the three. The strongest family claim, and the one whose requirement depends most on the unmeasured neural contrasts.

No design is selected here. Registering design 1, with 2 and 3 as pre-registered secondary analyses, requires no input that does not exist; it is the proportionate default unless a standard deviation for
the neural contrasts is registered from an exploratory study (an exploratory neural comparison on exposed datasets would supply one without touching the reserve).

## 5. The design effect 1.3

What exists: the planning value 1.3 is an assumption written into the sizing rule on 2026-12-04, and the pilot's own effective count (15 to 11) applies it, not an estimate. What can be checked on
the pilot is whether curator-block resampling widens the interval relative to resampling clusters independently: the two 95 percent intervals have widths 0.1766 (curator blocks, 13 curators) and 0.1776
(clusters), a ratio of 0.99, so the pilot shows no clustering by curator. This is not evidence for 1.3 or against it: 15 clusters in 13 curator blocks give almost no within-block pairs, and the check has
essentially no power. The candidate list has 225 cautious clusters (two blocks of 27 and 8 merged for mirrors and a course project) and 259 best-case clusters; the remaining dependence (shared
laboratory, platform, collection date, schema family) has no outcome-blind estimate.

Consequence: 1.3 stays a stated assumption, and a table of the largest design effect the supply tolerates is the honest summary. With 225 cautious raw clusters and requirement R effective: design effect
225 / R. For a alone at 82 effective, the tolerated design effect is 2.7 (3.2 on the 259 best case); for the family at 120, 1.9 (2.2); for the family at 240 (neural twice as variable), 0.9 (1.1), so
it does not fit even with independent clusters. An estimate of the design effect would need outcomes on exposed datasets grouped by lab or platform, which can be obtained from exploratory studies without
the reserve; it is listed as the next step, not done here.

## 6. Limits

Normal scores, paired t tests, equal variance for rules and classical, one common correlation; 1,500 repetitions (error of about 0.01 on each power); steps of 20 clusters; the second and third contrasts
use the recall-based planning values only as stand-ins. Binary or heavy-tailed cluster differences, unequal true gaps beyond the four scenarios, and curator-block resampling are not simulated.

## 7. Paper, slides, Explorer

No change in this cycle: the paper states that confirmatory sizing is a planning exercise and gives no confirmatory family requirement; a justified no-change. The withdrawal of 142 for the family is recorded here
and in the freeze package.
