"""Audit Adaption's Hindi/Telugu translations of the SFT set with the number gate; write clean per-language SFT files."""
import csv, json, sys
from collections import Counter, defaultdict
sys.path.insert(0, ".")
from patra.metrics import is_abstain
from patra.numbers import check, numbers
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open("data/train/translated_hi_te.csv", encoding="utf-8")))
orig = {r["translation_join_id"]: r for r in rows if r["target_language"] == "original"}
stats = defaultdict(Counter)
for lang, code in (("Hindi", "hi"), ("Telugu", "te")):
    keep = []
    for r in rows:
        if r["target_language"] != lang:
            continue
        o = orig.get(r["translation_join_id"])
        p, c = r["original_prompt"], r["original_completion"]
        if not o:
            stats[lang]["no_join"] += 1; continue
        should_abstain = is_abstain(o["original_completion"])
        if should_abstain != is_abstain(c):
            stats[lang]["refusal_flipped"] += 1; continue
        if not check(c, p).ok:
            stats[lang]["number_not_in_translated_doc"] += 1; continue
        if not should_abstain and set(numbers(o["original_completion"])) - set(numbers(c)):
            stats[lang]["number_changed_vs_odia"] += 1; continue
        keep.append({"prompt": p, "completion": c})
        stats[lang]["kept"] += 1
    with open(f"data/train/sft_{code}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["prompt", "completion"]); w.writeheader(); w.writerows(keep)
print(json.dumps({k: dict(v) for k, v in stats.items()}, ensure_ascii=False))
