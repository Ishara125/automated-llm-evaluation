import csv
import json
import os
import re
import time
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

JUDGE_MODEL = "openai/gpt-oss-20b"
TEMP = 0
MAX_TOKENS = 1500  # reasoning model needs enough room to finish thinking and output JSON

RESPONSES_PATH = "data/responses.csv"
TEMPLATE_PATH = "docs/judge_prompt_template.txt"
OUT_LONG = "data/llm_judge_ratings_long.csv"
RAW_OUT = "data/llm_judge_raw.jsonl"

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url=os.environ.get("BASE_URL", "https://api.groq.com/openai/v1"),
)

with open(TEMPLATE_PATH, encoding="utf-8") as f:
    template = f.read()

with open(RESPONSES_PATH, newline="", encoding="utf-8-sig") as f:
    responses = list(csv.DictReader(f))

judged_ids = set()
if os.path.exists(OUT_LONG):
    with open(OUT_LONG, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            judged_ids.add(row["response_id"])

remaining = [r for r in responses if r["response_id"] not in judged_ids]
print(f"Total responses: {len(responses)} | Already judged: {len(judged_ids)} | Remaining: {len(remaining)}")

if not remaining:
    print("All responses already judged.")
    raise SystemExit(0)

write_header = not os.path.exists(OUT_LONG) or os.path.getsize(OUT_LONG) == 0

with open(OUT_LONG, "a", newline="", encoding="utf-8") as f_out:
    writer = csv.DictWriter(
        f_out,
        fieldnames=["response_id", "rater_id", "rater_type", "dimension", "score"],
    )
    if write_header:
        writer.writeheader()
        f_out.flush()

    for idx, r in enumerate(remaining, start=1):
        rid = r["response_id"]
        prompt_text = r["prompt"]
        response_text = r["response_text"]
        full_prompt = template.replace("{prompt}", prompt_text).replace("{response}", response_text)

        # Free-tier spacing; gpt-oss-20b is small but reasoning uses tokens
        est_tokens = len(full_prompt) // 4 + MAX_TOKENS
        sleep_after = max(6.0, (est_tokens / 8000) * 60 * 1.3 + 1.0)

        attempts = 0
        success = False
        while attempts < 3 and not success:
            attempts += 1
            try:
                completion = client.chat.completions.create(
                    model=JUDGE_MODEL,
                    temperature=TEMP,
                    max_tokens=MAX_TOKENS,
                    messages=[{"role": "user", "content": full_prompt}],
                )
                choice = completion.choices[0]
                content = (choice.message.content or "").strip()
                finish = getattr(choice, "finish_reason", "")

                if not content:
                    # If content is blank, fall back to reasoning field if present
                    reasoning = getattr(choice.message, "reasoning_content", "") or ""
                    content = reasoning.strip()

                if not content:
                    raise ValueError(f"Empty content. finish_reason={finish}")

                m = re.search(r"\{.*\}", content, flags=re.DOTALL)
                if not m:
                    raise ValueError(f"No JSON found. finish={finish}. content[:300]={content[:300]!r}")

                data = json.loads(m.group(0))
                required = ["accuracy", "relevance", "clarity", "completeness"]
                scores = {}
                for k in required:
                    if k not in data:
                        raise ValueError(f"Missing key {k}; got {list(data.keys())}")
                    v = int(data[k])
                    if not (1 <= v <= 5):
                        raise ValueError(f"Score out of range for {k}: {v}")
                    scores[k] = v

                with open(RAW_OUT, "a", encoding="utf-8") as f_raw:
                    f_raw.write(json.dumps({
                        "response_id": rid,
                        "prompt_id": r.get("prompt_id", ""),
                        "judge_model": JUDGE_MODEL,
                        "timestamp": datetime.utcnow().isoformat() + "Z",
                        "raw_content": content,
                        "scores": scores,
                    }) + "\n")

                for dim in required:
                    writer.writerow({
                        "response_id": rid,
                        "rater_id": f"llm_judge_{JUDGE_MODEL.replace('/', '_')}",
                        "rater_type": "llm_judge",
                        "dimension": dim,
                        "score": scores[dim],
                    })
                f_out.flush()
                print(f"[{idx}/{len(remaining)}] OK {rid} -> {scores}")
                success = True

            except Exception as e:
                msg = str(e)
                print(f"[{idx}/{len(remaining)}] ERROR {rid} attempt {attempts}: {msg[:300]}")
                lower = msg.lower()

                if "429" in msg and ("per day" in lower or "rpd" in lower or "daily" in lower):
                    print("Daily request limit reached. Progress saved; rerun after reset.")
                    raise SystemExit(0)

                if "404" in msg and "model" in lower:
                    print("Judge model not found.")
                    raise SystemExit(1)

                if attempts < 3:
                    sleep_retry = 60 if "429" in msg else 15
                    print(f"Sleeping {sleep_retry}s before retry...")
                    time.sleep(sleep_retry)

        if not success:
            print(f"Skipping {rid} after retries; it will remain unjudged for a later rerun.")

        time.sleep(sleep_after)

print("Judge run finished.")