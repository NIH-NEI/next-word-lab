# Workshop questionnaire and analysis

This folder contains the questionnaire, answer rationale and R analysis used to describe workshop responses in the manuscript. The practical [instructor guide](../workshop/instructor-guide/index.html) can be used without administering an evaluation.

## Questionnaire

The [instruments folder](instruments/) contains the two-page questionnaire, annotated rationale, editable text and PDF generators. The instrument has nine multiple-choice questions, a four-item scientific task-suitability matrix and two written prompts. The original wording and scoring key are retained for reproducibility.

The manuscript reports a 110-minute pilot with 12 attendees and 10 matched opening/closing questionnaires. These materials are a study-specific instrument, rather than a validated psychometric scale. Read the [item interpretation notes](instrument-limitations.md) when interpreting scores. The voluntary participation notice refers to NIH; another institution should use its own applicable evaluation and consent arrangements.

## Run the analysis

Install R and its required packages:

```r
install.packages(c("tidyverse", "boot", "scales", "patchwork"))
```

From the repository root, run the supplied synthetic example:

```bash
Rscript evaluation/analysis/analyze_workshop_data.R \
  --input evaluation/example-data/synthetic-responses.tsv \
  --output evaluation/outputs/synthetic-check
```

The example contains six synthetic matched pairs and two synthetic opening-only records. It demonstrates the required table format and analysis outputs; it contains no participant responses. Use an explicit local input path to analyze a permitted dataset. Real participant records and written responses are not distributed in this repository.

## Scores and statistical methods

The analysis calculates the five-item Core Mechanistic Scale (Q1, Q2, Q4, Q6 and Q8; 0–5), total multiple-choice score (Q1–Q9; 0–9), and task-suitability matrix score (Q10 i–iv; 0–4). Written responses require separate qualitative review and are not scored by this script. Not-sure and blank MCQ responses receive zero keyed-correct credit and are grouped together in the uncertainty summary.

Matched participants are the analysis unit. The script reports paired changes, paired t-tests, approximate Wilcoxon signed-rank tests and 95% percentile bootstrap intervals from 10,000 complete-pair resamples (seed 42). It validates the response codes, ID/stage uniqueness and pairing flags, and records the R session information. Constant differences can make a test undefined; such results are reported as NA.

The output uses the labels “keyed correct,” “other response” and “Not sure/blank.” Interpret these as response categories. A correct selection alone does not establish understanding, and an alternative selection may reflect item ambiguity. The small cohort, immediate repeated questionnaire, missing closing responses and absence of a comparison group limit conclusions about educational effects. No multiplicity adjustment is applied.

## Check the implementation

```bash
python3 evaluation/tests/check_analysis.py
```

The tests check the synthetic matched-pair denominator, invalid pairing and duplicate rejection, and zero-variance handling. They test the software; they do not reproduce the pilot outcomes. Keep participant-level inputs and locally generated trajectories in a private location. Share only approved aggregate results.
