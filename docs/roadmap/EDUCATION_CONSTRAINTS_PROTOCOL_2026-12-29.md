# Relations from a published structure, second producer (#565)

The owner approved the design on 2026-12-29. Committed before any amendment reason or data value of this producer was
read. Seen beforehand: the list of data sets and version numbers, one amendment summary ("Update to back series") and
the column and category names of one data set.

## Source and incidents

Explore Education Statistics (Department for Education), public interface: every data set keeps its numbered versions,
and a patch version is an amendment of the version before it. Candidates are all patch versions listed on 2026-12-29.

**Eligible:** the dated amendment summary of the patch version's release, within two days of the version's publication,
says that data were wrong (error, incorrect, correction of figures, miscalculated, duplicated, missing or wrongly
assigned values) through the producer's own processing. Excluded: text, guidance, labels or metadata only; later data
from providers; scheduled revision; summaries that do not say something was wrong. The earlier version and the patch
version must download and differ in at least one value.

**Independent incident:** one publication and one amendment date, whatever the number of data sets. **Five** incidents
are required; with fewer, the result is the no-go and no comparison is run.

## Relations (from the files' structure only)

- **Geography:** a count at region level equals the sum over its local authorities, and the national count the sum over
  regions, for rows equal in period and every category. The hierarchy is the region code carried by each row.
- **Total category:** where a category column has a value labelled "Total", a count in that row equals the sum over the
  other values, everything else equal.

A count is an indicator whose values are whole numbers and whose name does not say percentage, rate, average, score or
median. A term that is suppressed or missing leaves the relation unevaluated. No rounding allowance beyond one unit per
term. No ratio relation is defined: pairing indicators by name is what failed before.

That counts add over these structures is a convention, not a declaration by the producer. So two applicability readings
are registered: **structural** (every relation the structure allows) and **history-screened** (drop, per indicator and
relation kind, those violated in the version before the faulty one; reported only where such a version exists).

## Methods and measures

Cells: count values taking part in an evaluable relation. Wrong: cells differing between faulty and patch version.
Unchanged cells are controls, not verified correct. Semantic-free features of each cell from the faulty file: relative
step from the previous and next period and distance from the median of its series. Arms: constraint check; z-score, IQR
and the eight classical detectors on those features; the same given the residuals. Detectors are fitted on 5,000 random
cells of the faulty file. **All arms raise the same number of alerts as the constraint check**, and separately a fixed
1% of cells. Reported per incident and averaged over incidents: coverage of all wrong values, AUC, recall, share of
unchanged cells flagged, precision, share of wrong values whose violation disappears in the patch version, and the
number of terms per violated relation (localisation). Recall over all wrong values counts uncovered ones as missed.
10,000 bootstrap resamples of incidents, seed 20261229. One run.
