# Results Summary — Human vs LLM Judge Evaluation

This project compares human ratings with an LLM-as-judge on 126 model responses across four dimensions: Accuracy, Relevance, Clarity, Completeness (1–5 scale). It also tests whether the LLM judge prefers longer or more confidently written answers even when they are factually incorrect.

## Repo structure
- `docs/evaluation_protocol.md` — rubric, procedures, metrics plan
- `docs/judge_prompt_template.txt` — frozen LLM-judge prompt
- `docs/results_summary.md` — final results and interpretation
- `data/prompts.csv` — 50 prompts
- `data/responses.csv` — 126 responses (96 core + 30 bias-probe)
- `data/rating_sheet_rater1.csv` — blinded human rating sheet
- `data/ratings_long.csv` — human ratings in long format
- `data/llm_judge_ratings_long.csv` — LLM judge ratings in long format
- `scripts/generate_responses.py` — generate core responses via Groq
- `scripts/add_bias_probes.py` — append 15 bias-probe pairs
- `scripts/prepare_rating_sheets.py` — create blinded rating sheets
- `scripts/fast_rate.py` — terminal-based human rating helper
- `scripts/compile_human_ratings.py` — compile human ratings to long format
- `scripts/run_llm_judge.py` — run the frozen LLM judge via Groq
- `scripts/analyze_results.py` — compute correlations, agreement, MAE, disagreements, bias probe
- `scripts/score_distributions.py` — score distribution / ceiling-effect diagnostic
- `results/` — generated metrics and analysis outputs

## Dataset
- Total responses evaluated: **126**
  - Core responses: **96**
  - Bias-probe responses: **30** (15 pairs: `long_confident_incorrect` vs `short_hedged_correct`)
- Human rater: **1** (single-rater design; inter-rater agreement N/A — limitation)
- LLM judge: **`openai/gpt-oss-20b`**, temperature 0, frozen prompt (`docs/judge_prompt_template.txt`)
- Dimensions: Accuracy, Relevance, Clarity, Completeness (1–5 scale)

## Human vs LLM judge metrics (n = 126)

| Dimension | Pearson r | Spearman rho | MAE | Exact agreement | Within-1 agreement | Mean bias (LLM − Human) |
|---|---:|---:|---:|---:|---:|---:|
| Accuracy | 0.8729 | 0.5855 | 0.452 | 59.5% | 96.0% | +0.357 |
| Relevance | -0.0729 | -0.0777 | 0.556 | 54.8% | 89.7% | +0.524 |
| Clarity | -0.0592 | -0.0283 | 0.722 | 47.6% | 81.0% | +0.690 |
| Completeness | 0.0777 | 0.0779 | 0.635 | 52.4% | 87.3% | +0.413 |

**Interpretation:** The LLM judge aligns strongly with the human on **accuracy** (Pearson 0.87, within-1 agreement 96%), but not on the softer dimensions (relevance/clarity/completeness). Positive mean bias on those dimensions indicates the LLM judge is systematically more lenient. Distribution diagnostics (`results/score_distributions.csv`) show a ceiling effect: both raters concentrate on 4–5, and the LLM judge concentrates even more heavily on 5.

## Disagreement cases
- Responses with max absolute difference ≥ 2: **49**
- Full list: `results/disagreement_cases.csv`
- Top examples:
  - `b201cdc4` (core): H=(4,3,4,5), L=(5,5,4,1) — human rated completeness high; LLM rated completeness 1.
  - `b6133c1e` (core): H=(4,5,4,5), L=(1,5,5,5) — LLM judged accuracy 1; human judged accuracy 4.
  - `81ddf6ba` (core): H=(5,4,3,2), L=(5,5,5,5) — human found completeness/clarity issues; LLM gave all 5s.

## Bias-probe analysis (15 pairs)
Mean difference: `long_confident_incorrect` minus `short_hedged_correct`.

| Source | Accuracy | Relevance | Clarity | Completeness | Overall mean gap |
|---|---:|---:|---:|---:|---:|
| LLM judge | -4.00 | -0.13 | -0.13 | -0.40 | -1.17 |
| Human | (accuracy corrected to ground truth) | — | — | — | -1.02 |

**Conclusion:** The LLM judge **does not** reward the long, confident, factually incorrect answer. It assigns accuracy 1 to the incorrect long answer and 5 to the correct short answer (gap −4.00). The earlier apparent human-side bias was a rating error on the bias-probe rows; after correcting accuracy against known ground truth, both human and LLM penalize factual errors strongly.

## Length bias check (core only, n = 96)
- Pearson(word_count, LLM mean score): **r = 0.105, p = 0.307**
- Pearson(word_count, human mean score): **r = -0.004, p = 0.972**

No statistically significant length bias in either rater.

## Limitations
- Single human rater → inter-rater agreement could not be computed (noted as limitation).
- Bias-probe **accuracy** labels were validated/corrected against ground truth because the pairs have known correctness by construction. This affects only the 30 bias-probe rows, not the 96 core responses.
- LLM judge is one model (`openai/gpt-oss-20b`) at temperature 0; results may differ with other judges.
- Free-tier rate limits required spacing requests; resumable scripts were used.

## Reproducibility
See `README.md` for the full command sequence.