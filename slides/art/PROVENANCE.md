# Visual provenance

All three photographs are still-life illustrations. They are not photographs of real
equipment, not experimental evidence and not data. Charts, tables and diagrams in the deck are
drawn from paper/main.tex and verification/ values; no generated image replaces a chart.

| File | Role | Tool | Date | Master | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| cover-plate | cover, part 2 and 3 openers, closing (crops) | author's own tool | 2026-11-12 | 1672x941 | e23d5b15...c4060 |
| flush-plate | part 4 opener, mutation slide 2 of 5 | same | 2026-11-12 | 1672x941 | a06f3957...a6a4 |
| missing-plate | generated, not used in the deck | same | 2026-11-12 | 1672x941 | 5e3457d5...63a8 |

Masters are in `assets/source/`,
the web copies (JPEG, quality 90) in `assets/web/`. No frame was rejected.

Physical set-up stated before generation: one low warm source from the left at about 12 degrees,
shadows to the right, shadow length proportional to pad height. Checked afterwards: the raised pad's
shadow falls right and is long; ordinary pads cast short shadows; the cracked pad sits flush and casts
none. Residual tells: the camera looks almost straight down rather than at 35 degrees, the plate reads
brown-bronze rather than graphite, and the 1672 px masters are soft when a crop is enlarged (the openers
use 150 to 240 percent crops of the cover plate, shown at 1280 px).

Rights: produced by the author for this thesis; no third-party material.

## Data behind native figures (2026-11-12)

- `data/pr_curves.json`: precision-recall curves of every detector on Credit Card Fraud, Water Quality, Cardio and the
  synthetic set, written by `tooling/export_pr_curves.py`, which calls `experiments/run_curves.py::scores_for` (same
  datasets, same seed 42, same split and detectors). Curves are down-sampled to 0.0025 recall bins (mean precision per
  bin); the first vertex (recall 0, precision 1) is kept. AP values are the unrounded `average_precision_score`.
  Against the legend of the archived `paper/figures/pr_curves.png` the regenerated AP matches for 40 of 41 curves
  when run with the capture-time pandas 3.0.6 (with pandas 3.1.1 PCA on Water Quality is 0.54 instead of 0.57);
  PCA on the synthetic set is 0.48 against 0.56 under both versions and is unresolved. The archived figure
  predates later code changes and also reused one colour for two methods (ten colours, eleven curves). The slide uses
  the regenerated values and says so; the paper figure is unchanged.
- Severity curves are read from `verification/evidence/severity.csv` (mean over three seeds, synthetic).

## Live Grafana screenshots (2026-11-29)

Three genuine `1440x900` browser captures from the running Docker Compose Grafana 13.3.2 instance
during `platform/e2e_check.py` (11-step E2E run, issue #167, archived in
`docs/thesis-remediation/evidence/observability-e2e-2026-11-29/screenshots/`) are mirrored under
`slides/assets/` for Slides 24-25 (evidence tier: Live Synthetic E2E, synthetic streams only):

| File | Slide | Resolution | SHA-256 |
| --- | --- | --- | --- |
| `slides/assets/grafana_pipeline_overview.png` | Slide 24 | 1440x900 | `e3e26dadc69170d5430150e979132a440b5ea5a54c709d141e9f9ef163ea2b7c` |
| `slides/assets/grafana_pipeline_reliability_alerting.png` | Slide 25 | 1440x900 | `53b720e0f7fe643b5094daa7bf8742afd1812c6e57a69f2f6e231e66f8ea3d83` |
| `slides/assets/grafana_data_observability.png` | Slide 25 | 1440x900 | `848c705ce8c667adc05bd552457a89a0ce8ac1f7e9e2249fb70ee0f59fe5824b` |
