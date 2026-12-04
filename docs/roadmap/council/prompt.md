You are an adversarial methodological reviewer for a master's-thesis benchmark of ETL anomaly detectors (rule-based vs classical ML vs neural vs constraint-based). You are reviewing the design BEFORE a first real unit-level pilot. Work read-only; do not modify any file. Review independently; other reviewers' output is not available to you.

Read these files (paths relative to the repository root, your current directory):
- docs/roadmap/OWNER_DECISIONS.md (decision definitions D-01..D-17 and capacity table)
- docs/roadmap/council/delegated_decisions_draft.md (the delegated owner choices under review)
- verification/reviewer_package_153.md, verification/pilot_statistical_design.md, verification/pilot_statistical_remediation.md
- verification/unit_amendment_proposals.md, verification/detector_applicability.md, verification/corpus_technical_audit.md
- research/unit_executor.py, research/protocol_engine.py, research/pilot_panel_design.py (implementation evidence)

Evaluate: research questions; experimental design; estimands; unit definitions; ground truth; fault injection; provenance independence; dataset selection bias; exposure contamination; leakage; pilot variance estimation; sample-size assumptions (r=1.55, DE=1.3, delta=0.05, sigma-hat ~0.10, 95 holdout clusters, k=1 needing 84); multiplicity; detector comparison validity; cross-protocol comparability (is a pooled rule-based vs classical-ML contrast across P-TAB/P-TS/P-SEQ/P-REL/P-NEST a coherent estimand?); missing data; failed runs; statistical interpretation; generalization; reproducibility; threats to validity.

Output Markdown, max 900 words, with sections:
1. Verdict (accept / accept with changes / reject) for starting a real pilot.
2. BLOCKING findings (must fix before executing): each with evidence (file/line or quoted figure), consequence, proposed correction.
3. NON-BLOCKING findings, same fields, shorter.
4. Arithmetic you independently checked (e.g. sample-size figures) and whether they hold.
5. Anything you could not verify.
Be concrete; do not pad. You are an AI reviewer, not a human statistician; say so.
