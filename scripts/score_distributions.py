import csv
from collections import defaultdict

import numpy as np

FILES = {
    "human": "data/ratings_long.csv",
    "llm": "data/llm_judge_ratings_long.csv",
}
DIMS = ["accuracy", "relevance", "clarity", "completeness"]

scores = defaultdict(list)
for src, path in FILES.items():
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            scores[(src, r["dimension"])].append(int(float(r["score"])))

rows = []
for src in ["human", "llm"]:
    for d in DIMS:
        arr = np.array(scores[(src, d)], dtype=float)
        row = {
            "source": src,
            "dimension": d,
            "n": len(arr),
            "mean": round(float(arr.mean()), 3),
            "std": round(float(arr.std()), 3),
            "min": int(arr.min()),
            "max": int(arr.max()),
        }
        for k in range(1, 6):
            row[f"count_{k}"] = int(np.sum(arr == k))
        rows.append(row)

with open("results/score_distributions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print(f"{'source':<6} {'dimension':<12} {'mean':>5} {'std':>5}  counts 1..5")
for r in rows:
    counts = [r[f"count_{k}"] for k in range(1, 6)]
    print(f"{r['source']:<6} {r['dimension']:<12} {r['mean']:>5.2f} {r['std']:>5.2f}  {counts}")