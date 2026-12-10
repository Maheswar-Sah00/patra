"""Audit adapted_v8.csv (self-contained: carries its own original question/answer/document columns)
against our number gate, same rules as run_adaption.py's cmd_audit. Writes data/train/sft_v8_enhanced.csv.
"""
import csv
import sys
from pathlib import Path

csv.field_size_limit(10**9)
sys.path.insert(0, ".")
from patra.fmt import build_prompt  # noqa: E402
from patra.metrics import is_abstain  # noqa: E402
from patra.numbers import ABSTAIN_OR, check, numbers  # noqa: E402

rows = list(csv.DictReader(open("data/train/adapted_v8.csv", encoding="utf-8")))
stats = {"rows_in": len(rows), "kept_enhanced_answer": 0, "reverted_answer": 0,
         "kept_enhanced_question": 0, "question_became_task": 0, "reasons": {}}
out = []
for r in rows:
    doc = r["document"]
    answerable = not is_abstain(r["answer"])
    q2, a2 = (r.get("enhanced_prompt") or "").strip(), (r.get("enhanced_completion") or "").strip()
    why = None
    if not a2:
        why = "empty"
    elif answerable and is_abstain(a2):
        why = "became_abstain"
    elif not answerable and not is_abstain(a2):
        why = "lost_abstain"
    elif not check(a2, doc).ok:
        why = "unsupported_number"
    elif answerable and not set(numbers(r["answer"])) <= set(numbers(a2)):
        why = "dropped_gold_number"
    if why:
        stats["reasons"][why] = stats["reasons"].get(why, 0) + 1
        stats["reverted_answer"] += 1
        ans = r["answer"]
    else:
        stats["kept_enhanced_answer"] += 1
        ans = ABSTAIN_OR if not answerable else a2
    odia = sum(1 for ch in q2 if "଀" <= ch <= "୿")
    still_question = q2 and len(q2) <= 2.5 * len(r["question"]) + 40 and odia > 0.5 * len(q2.replace(" ", ""))
    if q2 and not still_question:
        stats["question_became_task"] += 1
    q = q2 if still_question else r["question"]
    stats["kept_enhanced_question"] += q != r["question"]
    out.append({"prompt": build_prompt(doc, q), "completion": ans})

dst = Path("data/train/sft_v8_enhanced.csv")
with dst.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["prompt", "completion"])
    w.writeheader()
    w.writerows(out)
print(stats)
print(f"-> {dst}")
