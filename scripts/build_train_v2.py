"""Training mix v2: audited Adaptive Data rows + Odisha state-document Q&A + HARD negatives.

Outputs:
  data/train/sft_v2.csv     prompt, completion
  data/train/dpo_v2.csv     prompt, chosen, rejected, kind  (v1 pairs + hard-negative pairs)
Hard-negative DPO pairs: chosen = honest refusal; rejected = a closed-book answer (data/qa/closedbook_train.jsonl)
if available, else an answer borrowed from another release (invented).
Validation releases (data/train/sft_val.jsonl) are excluded everywhere.
"""
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, ".")
from patra.fmt import build_prompt  # noqa: E402
from patra.numbers import ABSTAIN_OR, numbers  # noqa: E402
from patra.pairs import make_pairs  # noqa: E402

csv.field_size_limit(10**9)
rng = random.Random(23)
val_prids = {json.loads(l)["prid"] for l in open("data/train/sft_val.jsonl", encoding="utf-8")}
# Optional extra sources (default run reproduces v2 exactly):
#   build_train_v2.py --tag v4 --state data/qa/train_dept.jsonl --hard data/qa/hardneg_dept_train.jsonl
def _arg(name, default=None):
    return [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == name] or default
TAG = _arg("--tag", ["v2"])[0]
EXTRA_STATE, EXTRA_HARD = _arg("--state", []), _arg("--hard", [])


def jl(path):
    p = Path(path)
    return [json.loads(l) for l in p.open(encoding="utf-8")] if p.exists() else []


# 1) audited Adaptive Data rows (already in prompt/completion form)
sft = list(csv.DictReader(open("data/train/sft_adapted.csv", encoding="utf-8")))
src = Counter({"adaptive_data_audited": len(sft)})

# 2) Odisha state documents (WCD Odia pages + CMO Jul-Aug) -> answerable + swap negatives
state = [r for r in jl("data/qa/train_wcd.jsonl") + jl("data/qa/train_cmo.jsonl") + [r for p in EXTRA_STATE for r in jl(p)] if r["prid"] not in val_prids]
for r in state:
    sft.append({"prompt": build_prompt(r["text"], r["question"]), "completion": r["answer"] if r["answerable"] else ABSTAIN_OR})
src["state_docs"] = len(state)

# 3) hard negatives (same-topic, unanswerable)
hard = [r for r in (jl("data/qa/hardneg_pib_train.jsonl") + [r for p in EXTRA_HARD for r in jl(p)]) if r["prid"] not in val_prids]
for r in hard:
    sft.append({"prompt": build_prompt(r["text"], r["question"]), "completion": ABSTAIN_OR})
src["hard_negatives"] = len(hard)

rng.shuffle(sft)
with open(f"data/train/sft_{TAG}.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["prompt", "completion"])
    w.writeheader()
    w.writerows(sft)

# DPO v2
pairs = list(csv.DictReader(open("data/train/dpo_pairs.csv", encoding="utf-8")))
cb = {r["key"]: r for r in jl("data/qa/closedbook_train.jsonl") if r.get("usable")}
numeric_answers = [r["answer"] for r in state if r["answerable"] and numbers(r["answer"])]
kinds = Counter(p["kind"] for p in pairs)
for r in hard:
    key = r["doc_id"] + "|" + r["question"]
    if key in cb:
        rej, kind = cb[key]["closed_book"], "closed_book_guess"
    else:
        doc_nums = set(numbers(r["text"]))
        cands = [a for a in numeric_answers if not (set(numbers(a)) & doc_nums)]
        if not cands:
            continue
        rej, kind = rng.choice(cands), "invented"
    pairs.append({"prompt": build_prompt(r["text"], r["question"]), "chosen": ABSTAIN_OR, "rejected": rej, "kind": kind})
    kinds[kind + "_hard"] += 1
for r in state:  # state-document pairs
    for p in make_pairs([{"document": r["text"], "question": r["question"], "answerable": r["answerable"],
                          "answer": r["answer"] if r["answerable"] else ABSTAIN_OR}], seed=rng.randrange(10**6), per_row=2):
        pairs.append({"prompt": build_prompt(p["document"], p["question"]), "chosen": p["chosen"], "rejected": p["rejected"],
                      "kind": p["kind"]})
        kinds[p["kind"] + "_state"] += 1
rng.shuffle(pairs)
with open(f"data/train/dpo_{TAG}.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["prompt", "chosen", "rejected", "kind"])
    w.writeheader()
    w.writerows(pairs)
na = sum(1 for r in sft if r["completion"] == ABSTAIN_OR)
print(f"SFT {TAG}: {len(sft)} rows ({na} refusals, {na/len(sft):.0%}); sources {dict(src)}")
print(f"DPO {TAG}: {len(pairs)} pairs; kinds {dict(kinds)}")
