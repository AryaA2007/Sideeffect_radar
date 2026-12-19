"""Clean the synthetic responses file.

Input : data/synthetic_responses_raw.tsv (the tab-separated export)
Output: data/synthetic_clean.csv

What it does:
1. Renames the long Google Form headers to short ones.
2. Replaces "Don't know" inside the text with "medicine".
3. Removes the generator's contradicting sentence "koi symptom tha hi nahi".
4. Marks every row as synthetic so it is never mixed with real form answers.
"""
import csv
import re

RAW = "data/synthetic_responses_raw.tsv"
OUT = "data/synthetic_clean.csv"

CONTRADICTION = re.compile(r"\s*koi symptom tha hi nahi\.?", re.IGNORECASE)


def clean_text(text):
    text = text.replace("Don't know", "medicine")
    text = CONTRADICTION.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def main():
    rows = []
    with open(RAW, encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        next(reader)  # skip the header row
        for i, r in enumerate(reader, start=1):
            if len(r) < 4:
                continue
            ts, consent, medicine, text = r[0], r[1], r[2], r[3]
            rows.append({
                "id": f"SYN-{i:03d}",
                "timestamp": ts,
                "consent": consent.strip(),
                "medicine_field": medicine.strip(),
                "text": clean_text(text),
                "is_synthetic": "yes",
            })

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"Saved {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()