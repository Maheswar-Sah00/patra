"""Merge generated Q&A into train/val files.

Outputs (data/train/):
  qa_train.csv   question, document, answer        -> Adaption Adaptive Data (prompt=question, context=document, completion=answer)
  sft_train.csv  prompt, completion                -> raw upload for AutoScientist (document inside the prompt)
  sft_val.jsonl  held-out releases (5%) for model selection; the Sep-Nov test set is never used for decisions.
"""
import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, ".")
from patra.fmt import build_prompt, target  # noqa: E402

rng = random.Random(7)
rows = []
for f in sys.argv[1:]:
    rows += [json.loads(l) for l in open(f, encoding="utf-8")]

seen, uniq = set(), []
for r in rows:
    k = (r["doc_id"], r["question"].strip())
    if k not in seen:
        seen.add(k)
        uniq.append(r)

prids = sorted({r["prid"] for r in uniq})
rng.shuffle(prids)
val_prids = set(prids[: max(1, len(prids) // 20)])
train = [r for r in uniq if r["prid"] not in val_prids]
val = [r for r in uniq if r["prid"] in val_prids]

out = Path("data/train")
out.mkdir(parents=True, exist_ok=True)
with open(out / "qa_train.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["row_id", "question", "document", "answer", "answerable", "prid", "date"])
    for i, r in enumerate(train):
        w.writerow([f"R{i:05d}", r["question"], r["text"], target(r), int(r["answerable"]), r["prid"], r["date"]])
with open(out / "sft_train.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["prompt", "completion"])
    for r in train:
        w.writerow([build_prompt(r["text"], r["question"]), target(r)])
with open(out / "sft_val.jsonl", "w", encoding="utf-8") as f:
    for r in val:
        f.write(json.dumps({"document": r["text"], "question": r["question"], "answerable": r["answerable"],
                            "gold": r["answer"], "prid": r["prid"]}, ensure_ascii=False) + "\n")

na = sum(1 for r in train if not r["answerable"])
print(f"unique {len(uniq)} | train {len(train)} ({na} not-in-document, {na/len(train):.0%}) | val {len(val)} "
      f"| releases train {len(prids)-len(val_prids)} val {len(val_prids)}")
