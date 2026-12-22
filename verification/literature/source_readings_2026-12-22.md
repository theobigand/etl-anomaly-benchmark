# Source-level readings, 2026-12-22

Model-assisted reading through page extraction; no claim below was checked a second time against the page unless it says so. "Partial" names the sections read; a partial reading supports no statement that a work lacks something. This is not a completed literature review and does not validate the taxonomy.

| Work | Read from | Depth | What it supports or qualifies here |
|---|---|---|---|
| Wu and Keogh, Current Time Series Anomaly Detection Benchmarks are Flawed ([arXiv 2009.13807](https://arxiv.org/pdf/2009.13807)) | arXiv | full | supports the four benchmark flaws cited in the introduction; its placeholder example (-9999 for missing) supports the disguised-missing leaf as a convention, not an incident; insertion into clean data is proposed, transfer to real faults is not shown |
| Han et al., ADBench, NeurIPS 2022 ([arXiv 2206.09426](https://arxiv.org/pdf/2206.09426)) | arXiv | partial: sections 3.2 to 5 | supports generated anomaly types and ranking metrics; its duplicated-anomaly contamination differs from the contamination factor of this engine; clustered anomalies are the nearest match for the collective-displacement leaf |
| Chandola, Banerjee, Kumar, Anomaly Detection: A Survey, ACM CSUR 41(3), 2009 ([course copy](https://www.profsandhu.com/cs5323_s17/a15-chandola.pdf)) | copy of the published version | partial: sections 2.2 to 3.1 | source-level definition of collective anomalies (the data instances must be related); the survey does not cover their detection; replaces the abstract-level reading of 2026-12-21 |
| Goldstein and Uchida, PLoS ONE 11(4), 2016 ([publisher](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0152173)) | publisher page | partial: first 100,000 of 126,615 characters | local versus global detector behaviour only; it does not support a statement about rules, schema changes or duplicate loads (the manuscript sentence was corrected) |
| Rahm and Do, Data Cleaning: Problems and Current Approaches, IEEE Data Eng. Bulletin 2000 ([copy](https://egonzal5.github.io/files/data_cleaning.pdf)) | copy | partial: pages 1 to 5 | dummy values, misfielded values, dependency violations, duplicates and unit differences correspond to existing leaves; a reference that exists but is wrong, and embedded values, have no leaf |
| Elmagarmid, Ipeirotis, Verykios, Duplicate Record Detection: A Survey, TKDE 2007 ([author draft](https://www.cs.purdue.edu/homes/ake/pub/survey2.pdf)) | author draft | abstract and first page | near duplicates in practice are textual and representational variants; the near-duplicate operator moves one numeric cell and speaks only for that |
| Siblini et al., Master your Metrics with Calibration, IDA 2020 ([arXiv 1909.02827](https://arxiv.org/pdf/1909.02827)) | arXiv | partial: pages 1 to 5 | ROC area does not depend on the class ratio; a standardised-prevalence precision needs its reference ratio stated |

Not opened: Kim et al., A Taxonomy of Dirty Data (no full text found); training-contamination studies on tabular data (search snippets only, none used); any documented-incident corpus.

Open mapping gaps from these readings (no leaf added without an operator or a second source): wrong-but-existing references; embedded multi-values; differing aggregation level across sources.
