"""Build DPO preference pairs from data/train/qa_train.csv -> data/train/dpo_pairs.csv (prompt, chosen, rejected, kind)."""
import csv
import sys
from collections import Counter

sys.path.insert(0, ".")
from patra.fmt import build_prompt  # noqa: E402
from patra.pairs import make_pairs  # noqa: E402

csv.field_size_limit(10**9)
rows = [{"document": r["document"], "question": r["question"], "answer": r["answer"], "answerable": r["answerable"] == "1"}
        for r in csv.DictReader(open("data/train/qa_train.csv", encoding="utf-8"))]
pairs = make_pairs(rows, seed=17, per_row=3)
with open("data/train/dpo_pairs.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["prompt", "chosen", "rejected", "kind"])
    for p in pairs:
        w.writerow([build_prompt(p["document"], p["question"]), p["chosen"], p["rejected"], p["kind"]])
print(len(rows), "rows ->", len(pairs), "pairs", dict(Counter(p["kind"] for p in pairs)))
