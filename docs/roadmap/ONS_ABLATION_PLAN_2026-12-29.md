# What the hidden annual-quarter relation contributes (#565)

Written after the results of #560 and #563, so exploratory and on spent incidents; committed before the runs below.
The five publication-alone features of the detector study include one relation, the gap between quarters and their
year. Same cohort, cells, fitting, calibration and measures as that study, all cells of all 37 notices, ten detectors:

| Arm | Features |
|---|---|
| semantic-free | step, next step, season, distance from local median |
| with the quarter relation (as registered before) | the same plus the gap |
| semantic-free plus relation residuals | semantic-free plus the five documented residuals |
| all | the registered features plus the residuals |

Contrasts per family on AUC, incident clusters as before. No other feature, detector or setting is varied. The
ordering of periods is kept in every arm: it is data layout, not an accounting statement.
