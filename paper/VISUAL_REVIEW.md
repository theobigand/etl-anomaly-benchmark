# Visual review, page by page

> Dated record of the visual review of the 18-page build of 2026-12-02. The manuscript has since been revised; rebuild and look at the pages after any change (`docs/maintenance/THESIS_DELIVERABLES.md`).

Method: `latexmk` build, every page rendered with `pdftoppm` (80 to 100 dpi, 130 dpi for single figures) and inspected with the image reader. Final build: 19 pages, Letter, zero overfull boxes, zero undefined references or citations. Pages 1 to 15 were inspected in the final layout; pages 16 to 19 were inspected after the last restructure of the appendix. Defects found in earlier passes and fixed are listed per page.

| Page | Content | Defects found, fix |
|---|---|---|
| 1 | Title, abstract, introduction, contributions | Abstract was bold (IEEEtran default): set to medium weight. Paragraph headings ended in ".:": periods removed. No defect left. |
| 2 | Table I (families), research questions, hypotheses, related work | None left. |
| 3 | Table II (positioning), start of corpus section, Table III | Justified narrow columns made loose lines: all p-columns changed to ragged-right. Table III overfull by 7 pt: structure column narrowed, totals rows shortened. |
| 4 | Fig. 1 (corpus), Fig. 2 (cohorts), Table IV, anomaly definitions | Fig. 2 labels collided (pilot, plumbing, below floor): plumbing label moved above the bar with a leader, below-floor label set on two lines. Fig. 1 legend overlapped the C3 bar: moved above the axes. |
| 5 | Tables V and VI, temporal batch, benchmark design | Hyphenated column heads ("time win-dow", "silent corr-uption"): columns widened. |
| 6 | Fig. 3 (partitions), alert budgets, equation 1, detectors | None left. Hatched sealed test partition and threshold marks checked. |
| 7 | Tables VII and VIII, metrics, inference | Table VII columns widened and set ragged-right. |
| 8 | Registered experiments, archived development studies text | Phrase "0.00 and 0.00" rewritten; stranded last line of a paragraph removed by shortening the cost paragraph. |
| 9 | Fig. 4 (pending frames), Tables IX and X, batch pilot text | Count and title overlapped inside frames: count moved inside the frame below "pending". Signed values printed with hyphen: now typographic minus. |
| 10 | Fig. 5 (heat), Fig. 6 (severity), start of platform | Column order was alphabetical: fixed to the fault order. Ties for best now outlined. Ramp end lightened so values stay legible. |
| 11 | Fig. 7 (quality against cost), Fig. 8 (batch pilot), data engineering to AIOps | Fig. 7 labels collided: greedy label placement added; residual crossing of one interval line by "Autoencoder" accepted. |
| 12 | Fig. 9 (architecture), AIOps, analytics, platform results | None left. Diagram has 8 nodes, 6 edges, one accent (the boundary). |
| 13 | Fig. 10 (fusion), Tables XI and XII, reproducibility | Row labels showed underscores: replaced by words. Table XI step column widened. |
| 14 | Reproducibility, threats, limitations, discussion | "8.2 / %" line break: non-breaking percent macro. |
| 15 | Discussion end, conclusion, declarations, appendix A start | None left. |
| 16 | Provenance matrix (continued) | Rows were set in 5 pt ids against 7 pt cells: ids now 6 pt mono, group column widened, long ids may break at underscores, header overfull removed. |
| 17 | Matrix end, appendix B text, Table XIV (protocols, single column) | Wide table floated to a separate page and left half pages empty: tables made single column. |
| 18 | Tables XV and XVI, Table XVII | Table XVII overfull by 50 pt: reduced to the source-level columns. Remaining white space under Table XVII accepted. |
| 19 | References | None. |

Checks beyond the render:
- Figures are vector PDF (Type 3 fonts for matplotlib text, TikZ for diagrams); smallest figure text is 6.3 pt in direct labels and legends, 7 pt on axes (the rule in DECISION.md asks for 7 pt on axes; 6.3 pt direct labels are below the stated minimum for axis text but above the 6 pt practical floor).
- No em dash in authored text (grep on `---` and the Unicode character).
- Every number quoted from evidence is a macro or inside a generated table; `gen/facts.py` asserts that no group is executed and that the batch-approved count equals the matrix count.

Not checked: print proof on paper, PDF/A or IEEE PDF eXpress conformance, screen-reader order of the PDF, colour-blind simulation of the heat maps beyond the ink/oxblood pair validation.
