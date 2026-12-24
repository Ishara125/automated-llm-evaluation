import csv
import os
import time
import uuid

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url=os.environ.get("BASE_URL", "https://api.groq.com/openai/v1"),
)

# Available Groq models (as of now). Pick two with a capability gap.
MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]
TEMP = 0

# utf-8-sig strips the BOM if the CSV was saved by Excel/Notepad with BOM
with open("data/prompts.csv", newline="", encoding="utf-8-sig") as f:
    prompts = list(csv.DictReader(f))

if not prompts:
    print("ERROR: data/prompts.csv has no data rows.")
    raise SystemExit(1)

rows = []
for p in prompts:
    prompt_id = p.get("prompt_id") or p.get("\ufeffprompt_id")
    prompt_text = p.get("prompt") or p.get("\ufeffprompt")
    for m in MODELS:
        try:
            r = client.chat.completions.create(
                model=m,
                temperature=TEMP,
                messages=[{"role": "user", "content": prompt_text}],
            )
            text = r.choices[0].message.content or ""
            rows.append({
                "response_id": str(uuid.uuid4())[:8],
                "prompt_id": prompt_id,
                "prompt": prompt_text,
                "response_text": text,
                "model_name": m,
                "temperature": TEMP,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "word_count": len(text.split()),
                "condition": "core",
                "pair_id": "",
            })
            print(f"OK {prompt_id} / {m} ({len(text.split())} words)")
        except Exception as e:
            print(f"SKIP {prompt_id} / {m}: {e}")
        time.sleep(6)  # free tier: 10 RPM -> wait 6s after every request

if not rows:
    print("ERROR: no rows generated. Check your Groq key and model IDs.")
    raise SystemExit(1)

with open("data/responses.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print(f"\nWrote {len(rows)} rows to data/responses.csv")