"""Score prediction files (from eval_hosted.py or kaggle/patra_eval.py) and print a comparison table with 95% CIs.
Usage: python scripts/score_preds.py runs/eval/val_*.jsonl runs/eval/preds_*.jsonl
"""
import json
import sys

sys.path.insert(0, ".")
from patra.metrics import bootstrap, score_item  # noqa: E402

KEYS = ["number_errors_per_100_answers", "numeric_accuracy", "abstain_recall", "hard_negative_recall", "over_refusal", "abstain_precision"]
print("| model | n | empty | " + " | ".join(KEYS) + " |")
print("|---" * (len(KEYS) + 3) + "|")
for path in sys.argv[1:]:
    recs = [json.loads(l) for l in open(path, encoding="utf-8")]
    seen, uniq = set(), []
    for r in recs:  # keep the last prediction per item
        k = r.get("id", r.get("i"))
        seen.add(k)
    by = {}
    for r in recs:
        by[r.get("id", r.get("i"))] = r
    recs = list(by.values())
    empty = sum(1 for r in recs if not r.get("pred"))
    scored = [score_item(r) for r in recs if r.get("pred")]
    res = bootstrap(scored)
    cells = []
    for k in KEYS:
        p, (lo, hi) = res["point"][k], res["ci95"][k]
        scale = 1 if k.startswith("number_errors") else 100
        cells.append(f"{p * scale:.1f} [{lo * scale:.1f}, {hi * scale:.1f}]" if p == p else "–")
    name = recs[0].get("model", path) if recs else path
    print(f"| {name} | {len(recs)} | {empty} | " + " | ".join(cells) + " |")
