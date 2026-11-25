"""Audit the Adaptive Data reasoning-traces output (v2reason) with our rules and build two v3 training files.

Keep Adaption's enhanced answer only if: refusal status unchanged, every number is in the document, every gold number kept.
  data/train/sft_v3.csv        prompt, completion = audited enhanced answer
  data/train/sft_v3_think.csv  prompt, completion = "<think>\n{reasoning}\n</think>\n\n{answer}"  (trace only when it passes)
"""
import csv
import sys
from collections import Counter

sys.path.insert(0, ".")
from patra.fmt import build_prompt  # noqa: E402
from patra.metrics import is_abstain  # noqa: E402
from patra.numbers import ABSTAIN_OR, check, numbers  # noqa: E402

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open("data/train/adapted_v2reason.csv", encoding="utf-8")))
st, v3, think = Counter(), [], []
for r in rows:
    doc, q, gold, enh = r["document"], r["question"], r["answer"], (r["enhanced_completion"] or "").strip()
    gold_abst = gold.strip() == ABSTAIN_OR or is_abstain(gold)
    ans = gold
    if not enh:
        st["empty"] += 1
    elif is_abstain(enh) != gold_abst:
        st["refusal_flipped"] += 1
    elif not check(enh, doc).ok:
        st["number_not_in_doc"] += 1
    elif not set(numbers(gold)) <= set(numbers(enh)):
        st["dropped_gold_number"] += 1
    else:
        ans = ABSTAIN_OR if gold_abst else enh
        st["kept_enhanced"] += 1
    p = build_prompt(doc, q)
    v3.append({"prompt": p, "completion": ans})
    tr = (r["reasoning_trace"] or "").strip()
    if tr and check(tr, doc).ok:
        think.append({"prompt": p, "completion": f"<think>\n{tr}\n</think>\n\n{ans}"})
        st["trace_kept"] += 1
    else:
        think.append({"prompt": p, "completion": ans})
        st["trace_dropped"] += 1
for name, data in (("sft_v3", v3), ("sft_v3_think", think)):
    with open(f"data/train/{name}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["prompt", "completion"])
        w.writeheader()
        w.writerows(data)
print(len(rows), dict(st))
