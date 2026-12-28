import csv
import random

SEEDS = {"rater1": 42, "rater2": 99}

with open("data/responses.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

if not rows:
    raise SystemExit("No responses found.")

for rater, seed in SEEDS.items():
    shuffled = rows[:]
    random.Random(seed).shuffle(shuffled)
    out_path = f"data/rating_sheet_{rater}.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        fields = [
            "response_id", "prompt_id", "prompt", "response_text",
            "accuracy", "relevance", "clarity", "completeness",
        ]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in shuffled:
            w.writerow({
                "response_id": r["response_id"],
                "prompt_id": r["prompt_id"],
                "prompt": r["prompt"],
                "response_text": r["response_text"],
                "accuracy": "",
                "relevance": "",
                "clarity": "",
                "completeness": "",
            })
    print(f"Wrote {out_path} ({len(shuffled)} rows)")