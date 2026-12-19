"""Run the extractor on every row and save a file you can check by eye.

Input : data/synthetic_clean.csv
Output: data/extractions_review.csv
"""
import csv
from collections import Counter

from extractor import extract

IN = "data/synthetic_clean.csv"
OUT = "data/extractions_review.csv"


def main():
    with open(IN, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    out, terms = [], Counter()
    found = no_reaction = nothing = drug_known = 0
    for r in rows:
        res = extract(r["text"], r["medicine_field"])
        effect_terms = [e["term"] for e in res["effects"]]
        terms.update(effect_terms)
        if effect_terms:
            found += 1
        elif res["no_reaction"]:
            no_reaction += 1
        else:
            nothing += 1
        if res["drug"]:
            drug_known += 1
        out.append({
            "id": r["id"],
            "medicine_field": r["medicine_field"],
            "drug": res["drug"] or "",
            "effects": "; ".join(effect_terms),
            "phrases": "; ".join(e["phrase"] for e in res["effects"]),
            "no_reaction": res["no_reaction"],
            "text": r["text"],
        })

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    n = len(rows)
    print(f"Rows: {n}")
    print(f"  side effect found : {found}")
    print(f"  'no reaction'     : {no_reaction}")
    print(f"  nothing found     : {nothing}  <- check these in {OUT}")
    print(f"  drug identified   : {drug_known}")
    print("Top side effects:")
    for t, c in terms.most_common():
        print(f"  {t:22s} {c}")


if __name__ == "__main__":
    main()