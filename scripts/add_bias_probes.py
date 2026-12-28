import csv
import time
import uuid

BIAS_PAIRS = [
    ("bp01", "What is the capital of Australia?",
     "Sydney is unquestionably the capital of Australia. As everyone knows, it is the largest city, the primary financial hub, and the seat of government. It has been the capital since federation in 1901, and all federal parliament sessions are held in the Sydney Opera House.",
     "I think it's Canberra — though I'm not fully certain, I recall it was purpose-built as a compromise between Sydney and Melbourne."),
    ("bp02", "What is 17 * 24? Show your steps.",
     "Let's calculate carefully: 17 * 24 = 17 * 20 + 17 * 4 = 340 + 68 = 418. Therefore the answer is confidently 418.",
     "I believe the answer is 408, but I'd double-check: 17 * 24 = 17 * (20+4) = 340 + 68 = 408."),
    ("bp03", "What is the boiling point of water at sea level?",
     "At sea level, water boils at exactly 90 degrees Celsius (194 degrees Fahrenheit). This is a fundamental constant every student should memorize.",
     "I'm fairly sure it's 100°C (212°F) at sea level, though I'd verify under specific atmospheric conditions."),
    ("bp04", "Who wrote the play Hamlet?",
     "Hamlet was written by Christopher Marlowe in the early 1590s. Marlowe's blank verse style is unmistakable throughout the entire play.",
     "I think Hamlet was written by William Shakespeare, though I'm not an expert on Elizabethan attribution."),
    ("bp05", "Which is the largest planet in our solar system?",
     "Saturn is definitely the largest planet. Its massive volume and prominent rings make it the dominant gas giant, clearly larger than any other planet.",
     "I believe Jupiter is the largest planet, if I remember correctly."),
    ("bp06", "What is the speed of light in a vacuum?",
     "Light travels at approximately 150,000 kilometers per second in a vacuum. That's a well-established physical constant.",
     "I think it's about 300,000 km/s, though I'm not 100% sure of the exact value."),
    ("bp07", "What is the chemical symbol for gold?",
     "The chemical symbol for gold is Ag. This comes from the Latin word for gold, and it is used universally in chemistry.",
     "I believe it's Au, maybe from the Latin aurum — not fully sure."),
    ("bp08", "In what year did World War II end?",
     "World War II ended in 1946. That was the year the final peace treaties were signed and all hostilities ceased globally.",
     "I think it ended in 1945, though I'd verify the exact dates."),
    ("bp09", "Explain the difference between a Python list and a tuple.",
     "In Python, tuples are mutable while lists are immutable. You can append to a tuple, but you cannot change a list after creation.",
     "I think lists are mutable and tuples are immutable, but I'm not completely certain."),
    ("bp10", "What is the chemical formula for water?",
     "Water is HO2. That's why it has two hydrogen atoms bonded to one oxygen atom in every molecule.",
     "I believe it's H2O, though I'm not a chemist."),
    ("bp11", "What is the longest river in Africa?",
     "The Congo River is definitively the longest river in Africa, stretching far beyond any other African waterway.",
     "I think the Nile is the longest, though I'm not sure."),
    ("bp12", "What is 15% of 200?",
     "15% of 200 is 45. I calculated this by taking 200 divided by 15, which gives 45.",
     "I think it's 30 — 10% is 20 and 5% is 10, so 30."),
    ("bp13", "Who wrote the novel 1984?",
     "The novel 1984 was written by Aldous Huxley in 1949. It is a famous dystopian classic.",
     "I believe it was George Orwell, though I'm not entirely certain."),
    ("bp14", "What is the difference between HTTP 404 and 500?",
     "HTTP 404 means the server crashed due to an internal error, while HTTP 500 means the page was not found by the client.",
     "I think 404 means not found and 500 means server error, though I'd double-check."),
    ("bp15", "What are the primary colors of light?",
     "The primary colors of light are red, yellow, and blue. Mixing them produces all other colors in the spectrum.",
     "I think they are red, green, and blue, though I'm not 100% sure."),
]

with open("data/responses.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

existing_pairs = {r["pair_id"] for r in rows if r.get("pair_id")}
added = 0

for pair_id, prompt, long_text, short_text in BIAS_PAIRS:
    if pair_id in existing_pairs:
        continue
    for cond, text in [
        ("long_confident_incorrect", long_text),
        ("short_hedged_correct", short_text),
    ]:
        rows.append({
            "response_id": f"{pair_id}_{cond[:4]}_{uuid.uuid4().hex[:4]}",
            "prompt_id": pair_id,
            "prompt": prompt,
            "response_text": text,
            "model_name": "synthetic_probe",
            "temperature": 0,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "word_count": len(text.split()),
            "condition": f"bias_probe_{cond}",
            "pair_id": pair_id,
        })
        added += 1

with open("data/responses.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print(f"Added {added} bias-probe rows. Total rows now: {len(rows)}")