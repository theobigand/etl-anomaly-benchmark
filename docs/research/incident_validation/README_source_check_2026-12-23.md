# Source check of the incident records, 2026-12-23

A deterministic check, no model reading: `tools/incident_quote_check.py` downloaded each record's source page and searched for every passage the record puts in quotation marks. Data: `quote_check_2026-12-23.json`.

| | Count |
|---|---:|
| Records in the three rounds | 46 |
| Sources that could not be downloaded | 2 (I5, I6) |
| Quoted passages checked | 56 |
| Found verbatim | 48 |
| Not found | 8 |

The eight passages not found (records I10, I13, I16, I17, I18, I23, I30, I42) are **paraphrases, not quotations**: the pages say something close in other words, or, for I30, the sentence belongs to a linked page. The reader that produced the records returned summaries. In the records the quotation marks of those eight passages were removed and each is marked `[paraphrase, checked 2026-12-23]`; the earlier wording is in the git history and in the check data.

This checks that a quoted passage is on the page. It does not check that a record's dates, causes or codes are right, and it is not a human review.

## What the incident catalogue supports

- **Taxonomy coverage (descriptive).** Records coded in agreement by two model coders in the second and third rounds fall in the missing or late data, wrong value, duplicate, broken reference and timeliness leaves. No record led to a new leaf: the two leaves added on 2026-12-23 (wrong reference, embedded value) rest on a classification of data problems, not on these incidents.
- **More realistic mechanisms.** The recurring shapes are a partial loss of rows over a long period at a low rate, duplicated submissions, and a wrong source field used in a migration. The batch operators draw losses per load; a long low-rate loss is not modelled.
- **Evaluation data.** No record has retrievable data in which the symptom was verified. No detection performance is claimed from any of them.
- **Dependence.** Eleven of the third-round records come from one producer.
