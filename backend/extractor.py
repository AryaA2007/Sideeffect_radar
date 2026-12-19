"""Layer 1: rule-based extractor for SideEffect Radar.

extract(text, medicine_field) returns:
{
  "drug_raw": "Dolo 650",
  "drug": "Paracetamol",
  "effects": [{"phrase": "thoda chakkar", "term": "Dizziness"}],
  "no_reaction": False,
  "method": "dictionary"
}

Only uses the Python standard library, so nothing extra to install.
"""
import csv
import difflib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(HERE, "data", "hinglish_dictionary.csv")
DRUGS_PATH = os.path.join(HERE, "data", "drugs.csv")

# Sentences that mean "nothing happened"
NO_REACTION_PATTERNS = [
    r"koi side effect (feel )?nahi",
    r"koi noticeable change nahi",
    r"koi problem nahi",
    r"kuch nahi hua",
    r"no noticeable symptoms?",
    r"no unusual change",
    r"no side effects?",
    r"felt no ",
]
NO_REACTION_RE = re.compile("|".join(NO_REACTION_PATTERNS))

# Words that cancel a symptom when they come right after it ("chakkar nahi aaya")
NEGATION_WORDS = {"nahi", "nahin", "nai", "not", "no"}
UNKNOWN_MEDICINE = {"", "don't know", "dont know", "pata nahi", "not sure", "medicine"}


def _load_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _normalise(text):
    text = text.lower()
    text = re.sub(r"[^\w\s+]", " ", text)   # drop punctuation
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)  # "chakkkkar" -> "chakkar"
    return re.sub(r"\s+", " ", text).strip()


# Load the dictionary, longest phrases first so "sir mein halka dard" wins over "dard"
_DICT = sorted(
    [(_normalise(r["phrase"]), r["term"]) for r in _load_csv(DICT_PATH)],
    key=lambda x: -len(x[0]),
)
_SINGLE_WORDS = {p: t for p, t in _DICT if " " not in p}

_DRUGS = sorted(
    [(_normalise(r["name"]), r["generic"]) for r in _load_csv(DRUGS_PATH)],
    key=lambda x: -len(x[0]),
)


def _fix_spellings(words):
    """Map close misspellings of single-word phrases (chakar, chkkar) to the dictionary form."""
    fixed = []
    for w in words:
        if len(w) >= 5 and w not in _SINGLE_WORDS:
            match = difflib.get_close_matches(w, _SINGLE_WORDS.keys(), n=1, cutoff=0.85)
            if match:
                w = match[0]
        fixed.append(w)
    return fixed


def _find_effects(sentence):
    words = _fix_spellings(sentence.split())
    text = " " + " ".join(words) + " "
    used = [False] * len(text)
    effects = []
    for phrase, term in _DICT:
        for m in re.finditer(r"(?<= )" + re.escape(phrase) + r"(?= )", text):
            s, e = m.start(), m.end()
            if any(used[s:e]):
                continue
            after = text[e:].split()[:3]
            if any(w in NEGATION_WORDS for w in after):
                continue  # "chakkar nahi aaya" = no dizziness
            for i in range(s, e):
                used[i] = True
            if term not in [x["term"] for x in effects]:
                effects.append({"phrase": phrase, "term": term})
    return effects


def _find_drug(text_norm, medicine_field):
    padded = " " + text_norm + " "
    for name, generic in _DRUGS:
        if " " + name + " " in padded:
            return name, generic
    field = _normalise(medicine_field or "")
    if field in UNKNOWN_MEDICINE:
        return None, None
    for name, generic in _DRUGS:
        if name == field or name in field.split() or field.startswith(name):
            return medicine_field.strip(), generic
    return medicine_field.strip(), None  # typed a name we don't know yet


def extract(text, medicine_field=""):
    sentences = re.split(r"[.;!?\n]+", text or "")
    effects = []
    no_reaction_said = False
    for s in sentences:
        s_norm = _normalise(s)
        if not s_norm:
            continue
        if NO_REACTION_RE.search(s_norm + " "):
            no_reaction_said = True
            continue
        for eff in _find_effects(s_norm):
            if eff["term"] not in [x["term"] for x in effects]:
                effects.append(eff)

    drug_raw, drug = _find_drug(_normalise(text or ""), medicine_field)
    return {
        "drug_raw": drug_raw,
        "drug": drug,
        "effects": effects,
        "no_reaction": no_reaction_said and not effects,
        "method": "dictionary",
    }


if __name__ == "__main__":
    demo = "metformin lene ke baad pet kharab rehta hai"
    print(demo)
    print(extract(demo, ""))