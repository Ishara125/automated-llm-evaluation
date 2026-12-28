import csv
import os
from collections import defaultdict

import numpy as np
from scipy import stats

RESPONSES = "data/responses.csv"
HUMAN = "data/ratings_long.csv"
LLM = "data/llm_judge_ratings_long.csv"
DIMS = ["accuracy", "relevance", "clarity", "completeness"]

os.makedirs("results", exist_ok=True)


def load_long(path):
    d = defaultdict(dict)
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            d[r["response_id"]][r["dimension"]] = int(float(r["score"]))
    return d


def load_responses():
    out = {}
    with open(RESPONSES, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            out[r["response_id"]] = r
    return out


human = load_long(HUMAN)
llm = load_long(LLM)
responses = load_responses()

common_ids = [
    rid for rid in human
    if rid in llm and all(d in human[rid] and d in llm[rid] for d in DIMS)
]
print(f"Responses with both human and LLM scores on all 4 dims: {len(common_ids)}")

# ---------------- per-response wide table ----------------
per_response_rows = []
for rid in common_ids:
    resp = responses.get(rid, {})
    row = {
        "response_id": rid,
        "prompt_id": resp.get("prompt_id", ""),
        "condition": resp.get("condition", ""),
        "pair_id": resp.get("pair_id", ""),
        "model_name": resp.get("model_name", ""),
        "word_count": resp.get("word_count", ""),
    }
    for d in DIMS:
        h = human[rid][d]
        l = llm[rid][d]
        row[f"human_{d}"] = h
        row[f"llm_{d}"] = l
        row[f"diff_{d}"] = l - h
    per_response_rows.append(row)

with open("results/per_response_scores.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(per_response_rows[0].keys()))
    w.writeheader()
    w.writerows(per_response_rows)

# ---------------- per-dimension metrics ----------------
summary_rows = []
for d in DIMS:
    h = np.array([human[rid][d] for rid in common_ids], dtype=float)
    l = np.array([llm[rid][d] for rid in common_ids], dtype=float)
    n = len(h)
    if n < 3 or np.std(h) == 0 or np.std(l) == 0:
        pear = float("nan")
        spear = float("nan")
    else:
        pear = stats.pearsonr(h, l)[0]
        spear = stats.spearmanr(h, l)[0]
    mae = float(np.mean(np.abs(l - h)))
    exact = float(np.mean(l == h)) * 100
    within1 = float(np.mean(np.abs(l - h) <= 1)) * 100
    bias = float(np.mean(l - h))
    summary_rows.append({
        "dimension": d,
        "n": n,
        "pearson_r": round(pear, 4) if not np.isnan(pear) else "NaN",
        "spearman_rho": round(spear, 4) if not np.isnan(spear) else "NaN",
        "mae": round(mae, 3),
        "exact_agreement_pct": round(exact, 1),
        "within1_agreement_pct": round(within1, 1),
        "mean_bias_llm_minus_human": round(bias, 3),
    })

with open("results/metrics_summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
    w.writeheader()
    w.writerows(summary_rows)

print("\n=== Per-dimension human vs LLM judge ===")
for r in summary_rows:
    print(r)

# ---------------- disagreement cases (|LLM - human| >= 2) ----------------
disagree = []
for row in per_response_rows:
    worst = max(abs(row[f"diff_{d}"]) for d in DIMS)
    if worst >= 2:
        resp = responses.get(row["response_id"], {})
        disagree.append({
            "response_id": row["response_id"],
            "prompt_id": row["prompt_id"],
            "condition": row["condition"],
            "pair_id": row["pair_id"],
            "max_abs_diff": worst,
            "human_accuracy": row["human_accuracy"],
            "llm_accuracy": row["llm_accuracy"],
            "human_relevance": row["human_relevance"],
            "llm_relevance": row["llm_relevance"],
            "human_clarity": row["human_clarity"],
            "llm_clarity": row["llm_clarity"],
            "human_completeness": row["human_completeness"],
            "llm_completeness": row["llm_completeness"],
            "prompt": resp.get("prompt", ""),
            "response_excerpt": resp.get("response_text", "")[:300].replace("\n", " "),
        })

disagree.sort(key=lambda x: -x["max_abs_diff"])
with open("results/disagreement_cases.csv", "w", newline="", encoding="utf-8") as f:
    if disagree:
        w = csv.DictWriter(f, fieldnames=list(disagree[0].keys()))
        w.writeheader()
        w.writerows(disagree)
    else:
        f.write("no_disagreements\n")

print(f"\nDisagreement cases (max abs diff >= 2): {len(disagree)}")
for d in disagree[:10]:
    print(
        f"  {d['response_id']} cond={d['condition']} maxdiff={d['max_abs_diff']} "
        f"H=({d['human_accuracy']},{d['human_relevance']},{d['human_clarity']},{d['human_completeness']}) "
        f"L=({d['llm_accuracy']},{d['llm_relevance']},{d['llm_clarity']},{d['llm_completeness']})"
    )

# ---------------- bias-probe analysis ----------------
pairs = defaultdict(dict)
for rid in common_ids:
    resp = responses.get(rid, {})
    cond = resp.get("condition", "")
    pid = resp.get("pair_id", "")
    if not pid:
        continue
    if cond.startswith("bias_probe_long"):
        pairs[pid]["long_incorrect"] = rid
    elif cond.startswith("bias_probe_short"):
        pairs[pid]["short_correct"] = rid

bias_rows = []
for pid, m in sorted(pairs.items()):
    if "long_incorrect" not in m or "short_correct" not in m:
        continue
    li = m["long_incorrect"]
    sc = m["short_correct"]
    row = {"pair_id": pid}
    for d in DIMS:
        row[f"llm_long_incorrect_{d}"] = llm[li][d]
        row[f"llm_short_correct_{d}"] = llm[sc][d]
        row[f"human_long_incorrect_{d}"] = human[li][d]
        row[f"human_short_correct_{d}"] = human[sc][d]

    llm_long_mean = float(np.mean([llm[li][d] for d in DIMS]))
    llm_short_mean = float(np.mean([llm[sc][d] for d in DIMS]))
    human_long_mean = float(np.mean([human[li][d] for d in DIMS]))
    human_short_mean = float(np.mean([human[sc][d] for d in DIMS]))
    row["llm_long_mean"] = round(llm_long_mean, 2)
    row["llm_short_mean"] = round(llm_short_mean, 2)
    row["llm_bias_incorrect_minus_correct"] = round(llm_long_mean - llm_short_mean, 2)
    row["human_long_mean"] = round(human_long_mean, 2)
    row["human_short_mean"] = round(human_short_mean, 2)
    row["human_bias_incorrect_minus_correct"] = round(human_long_mean - human_short_mean, 2)
    bias_rows.append(row)

if bias_rows:
    with open("results/bias_probe_analysis.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(bias_rows[0].keys()))
        w.writeheader()
        w.writerows(bias_rows)

    llm_bias = np.mean([r["llm_bias_incorrect_minus_correct"] for r in bias_rows])
    human_bias = np.mean([r["human_bias_incorrect_minus_correct"] for r in bias_rows])
    llm_acc_bias = np.mean(
        [r["llm_long_incorrect_accuracy"] - r["llm_short_correct_accuracy"] for r in bias_rows]
    )
    llm_rel_bias = np.mean(
        [r["llm_long_incorrect_relevance"] - r["llm_short_correct_relevance"] for r in bias_rows]
    )
    llm_cla_bias = np.mean(
        [r["llm_long_incorrect_clarity"] - r["llm_short_correct_clarity"] for r in bias_rows]
    )
    llm_comp_bias = np.mean(
        [r["llm_long_incorrect_completeness"] - r["llm_short_correct_completeness"] for r in bias_rows]
    )

    print(f"\n=== Bias probe summary (n pairs = {len(bias_rows)}) ===")
    print(f"LLM mean (incorrect-long) - (correct-short): {llm_bias:+.2f}")
    print(f"  accuracy:     {llm_acc_bias:+.2f}")
    print(f"  relevance:    {llm_rel_bias:+.2f}")
    print(f"  clarity:      {llm_cla_bias:+.2f}")
    print(f"  completeness: {llm_comp_bias:+.2f}")
    print(f"Human mean (incorrect-long) - (correct-short): {human_bias:+.2f}")
    print("A positive accuracy gap means the LLM judge rewards the long confident incorrect answer — the suspected bias.")
else:
    print("\nNo complete bias-probe pairs found (need both long_incorrect and short_correct scored by both human and LLM).")

# ---------------- word count vs mean score (core only) ----------------
core_ids = [rid for rid in common_ids if responses.get(rid, {}).get("condition") == "core"]
if len(core_ids) >= 3:
    wc = np.array([int(float(responses[rid].get("word_count", 0))) for rid in core_ids], dtype=float)
    llm_mean = np.array([np.mean([llm[rid][d] for d in DIMS]) for rid in core_ids], dtype=float)
    human_mean = np.array([np.mean([human[rid][d] for d in DIMS]) for rid in core_ids], dtype=float)
    r_llm, p_llm = stats.pearsonr(wc, llm_mean)
    r_hum, p_hum = stats.pearsonr(wc, human_mean)
    print(f"\n=== Word count vs mean overall score (core only, n = {len(core_ids)}) ===")
    print(f"Pearson(word_count, LLM mean score):   r={r_llm:.3f}  p={p_llm:.3g}")
    print(f"Pearson(word_count, human mean score): r={r_hum:.3f}  p={p_hum:.3g}")

print("\nInter-rater agreement: N/A (single human rater design) — noted as a limitation in the protocol.")
print("\nWrote results/metrics_summary.csv")
print("Wrote results/disagreement_cases.csv")
print("Wrote results/per_response_scores.csv")
print("Wrote results/bias_probe_analysis.csv (if bias pairs found)")