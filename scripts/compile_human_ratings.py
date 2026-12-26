import csv

rows_out = []
path = "data/rating_sheet_rater1.csv"
with open(path, newline="", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        for dim in ["accuracy", "relevance", "clarity", "completeness"]:
            val = r[dim].strip()
            if val == "":
                raise ValueError(f"Missing score for {r['response_id']} {dim}")
            rows_out.append({
                "response_id": r["response_id"],
                "rater_id": "rater1",
                "rater_type": "human",
                "dimension": dim,
                "score": int(val),
            })

with open("data/ratings_long.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["response_id", "rater_id", "rater_type", "dimension", "score"])
    w.writeheader()
    w.writerows(rows_out)

print(f"Wrote {len(rows_out)} rating rows to data/ratings_long.csv")