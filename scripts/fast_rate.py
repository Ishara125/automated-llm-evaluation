import csv

PATH = "data/rating_sheet_rater1.csv"
DIMS = ["accuracy", "relevance", "clarity", "completeness"]


def load():
    with open(PATH, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(rows):
    with open(PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["response_id", "prompt_id", "prompt", "response_text"] + DIMS,
        )
        w.writeheader()
        w.writerows(rows)


rows = load()
pending = [
    i for i, r in enumerate(rows)
    if any(r[d].strip() == "" for d in DIMS)
]
print(f"{len(pending)} rows left to rate out of {len(rows)}.")
print("Type 4 numbers 1-5: accuracy relevance clarity completeness (e.g. 5 4 5 3)")
print("Type q to save and quit.\n")

for idx in pending:
    r = rows[idx]
    print("=" * 70)
    print(f"Row {idx + 1} | prompt_id={r['prompt_id']} | response_id={r['response_id']}")
    print("PROMPT:", r["prompt"])
    print("-" * 70)
    print(r["response_text"])
    print("-" * 70)

    while True:
        ans = input("Scores (a r c comp) [1-5]: ").strip().lower()
        if ans == "q":
            save(rows)
            print("Saved. Quit.")
            raise SystemExit(0)

        parts = ans.split()
        if len(parts) == 4 and all(p.isdigit() and 1 <= int(p) <= 5 for p in parts):
            for d, v in zip(DIMS, parts):
                r[d] = v
            save(rows)
            break
        print("Enter exactly 4 integers from 1 to 5, or q.")

print("All rows rated.")