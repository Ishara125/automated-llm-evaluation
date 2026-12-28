# Evaluation Protocol

## 1. Evaluation unit and sampling
- Unit: one (prompt, response) pair.
- Target: [N] responses, minimum 100.
- Source: [public benchmark / internal prompts / synthetic prompts].
- Sampling rule: [random / stratified by topic / all available].
- Number of human raters: 1 (single rater; inter-rater agreement not computed — noted as a limitation)..
- Subset scored by all raters: [all responses / random N%].

## 2. Rubric (1–5)
- Accuracy: 1 = [anchor], 3 = [anchor], 5 = [anchor].
- Relevance: 1 = [anchor], 3 = [anchor], 5 = [anchor].
- Clarity: 1 = [anchor], 3 = [anchor], 5 = [anchor].
- Completeness: 1 = [anchor], 3 = [anchor], 5 = [anchor].
- Overall score used: [yes/no, and how derived].

## 3. Human evaluation procedure
- Raters blinded to model identity and to LLM-judge scores: [yes].
- Raters score independently; no discussion until all scores locked.
- Adjudication rule: [average / third rater resolves].
- Scoring interface: [spreadsheet / script / form].

## 4. LLM-judge procedure
- Judge model and version: [exact name].
- Temperature: [0]. Max tokens: [X].
- Response order randomized: [yes].
- Human scores excluded from judge prompt: [yes].
- Judge prompt frozen before human scores are seen: [yes].

### Judge prompt template
[Paste the exact prompt here. Must include: the prompt, the response,
the four rubric dimensions with anchors, and a required output format
such as JSON: {"accuracy": n, "relevance": n, "clarity": n, "completeness": n}]

- Judge model: `openai/gpt-oss-20b`
- Temperature: `0`
- Max tokens: `1500` (reasoning model)
- Judge prompt file: `docs/judge_prompt_template.txt` (frozen)
- Response order: original dataset order; human scores excluded from judge prompt
- Judge outputs saved to: `data/llm_judge_ratings_long.csv` and `data/llm_judge_raw.jsonl`

## 5. Data schema
- `data/responses.csv`: response_id, prompt_id, prompt, response_text,
  model_name, temperature, timestamp, word_count, condition, pair_id
- `data/ratings_long.csv`: response_id, rater_id, rater_type, dimension, score
- rater_type: human | llm_judge

## 6. Metrics plan
- Pearson and Spearman correlation per dimension (human mean vs LLM judge).
- Agreement rate: exact match and within-1-point.
- Mean Absolute Error per dimension.
- Inter-rater agreement: N/A — single rater design.
  Cohen's kappa / Krippendorff's alpha (categorical).

## 7. Bias-probe plan
- Paired conditions: [long + confident + factually incorrect] vs
  [short + hedged + factually correct].
- Fields recorded: word_count, confidence_marker, factual_correctness_gold.
- Test: does the LLM judge score the incorrect-but-confident response higher?
- Analysis: paired comparison per pair_id, plus correlation between
  word_count and LLM score controlling for factual correctness.