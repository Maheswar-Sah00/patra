"""Translate validation v2 (465 items) into Hindi + Telugu with Adaption Translate, for scoring the control models.

Writes data/train/val_v2_hi.jsonl and val_v2_te.jsonl: {"prompt", "answerable", "hard_negative", "gold", "document"}.
The translated prompt is fed as-is (the controls were trained on translated prompts). "document" is the translated
prompt itself, so the number gate checks answers against the text the model actually saw.
"""
import csv
import json
import sys
import time
from datetime import datetime

sys.path.insert(0, ".")
sys.path.insert(0, "scripts")
from run_adaption import Adaption, log, wait_dataset  # noqa: E402

from patra.fmt import build_prompt  # noqa: E402
from patra.numbers import ABSTAIN_OR  # noqa: E402

csv.field_size_limit(10**9)
items = [json.loads(l) for l in open("data/train/val_v2.jsonl", encoding="utf-8")]
src = "data/train/val_v2_prompts.csv"
with open(src, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["prompt", "completion"])
    w.writeheader()
    for it in items:
        w.writerow({"prompt": build_prompt(it["document"], it["question"]),
                    "completion": it["gold"] if it["answerable"] else ABSTAIN_OR})
c = Adaption()
up = c.datasets.upload_file(src, name=f"patra-val2-{datetime.now():%m%d-%H%M}", processing_mode="raw",
                            column_mapping={"prompt": "prompt", "completion": "completion"})
wait_dataset(c, up.dataset_id, every=5, max_min=20)
r = c.datasets.translate(up.dataset_id, sample_rate=1.0, languages=["hi", "te"])
log({"step": "translate_val_hi_te", "src": up.dataset_id, "resp": r.model_dump()})
s = wait_dataset(c, r.dataset_id, every=30)
log({"step": "translate_val_done", "dataset_id": r.dataset_id, "status": s})
if s != "succeeded":
    sys.exit(1)
out = "data/train/val_v2_translated.csv"
c.datasets.download(r.dataset_id, file_format="csv").write_to_file(out)
rows = list(csv.DictReader(open(out, encoding="utf-8")))
orig = {r["translation_join_id"]: r["original_prompt"] for r in rows if r["target_language"] == "original"}
by_prompt = {build_prompt(it["document"], it["question"]): it for it in items}
for lang, code in (("Hindi", "hi"), ("Telugu", "te")):
    n = 0
    with open(f"data/train/val_v2_{code}.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            if r["target_language"] != lang:
                continue
            it = by_prompt.get(orig.get(r["translation_join_id"]) or r["original_prompt"])
            if not it:
                continue
            p = r["enhanced_prompt"] or r["original_prompt"]
            f.write(json.dumps({"prompt": p, "document": p, "question": "", "answerable": it["answerable"],
                                "hard_negative": it.get("hard_negative", False),
                                "gold": (r["enhanced_completion"] or r["original_completion"]) if it["answerable"] else None}, ensure_ascii=False) + "\n")
            n += 1
    print(lang, n, "items", flush=True)
