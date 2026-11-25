"""Generic Adaptive Data job on a prompt/completion CSV, split back into question/document/answer columns.

Usage:
  python scripts/adapt_job.py data/train/sft_v2.csv --tag v2reason --reasoning [--rephrase] [--estimate]
Estimate is always logged first (free). Output: data/train/adapted_<tag>.csv; every step is in runs/ledger.jsonl.
"""
import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "scripts")
from run_adaption import BLUEPRINT, Adaption, log, wait_dataset  # noqa: E402

csv.field_size_limit(10**9)
DOC, Q = "ଦସ୍ତାବିଜ:\n", "\n\nପ୍ରଶ୍ନ: "


def split(prompt):
    doc = prompt.split(DOC, 1)[1]
    doc, q = doc.rsplit(Q, 1)
    return doc, q


ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--tag", required=True)
ap.add_argument("--reasoning", action="store_true")
ap.add_argument("--rephrase", action="store_true")
ap.add_argument("--estimate", action="store_true")
ap.add_argument("--dataset")
a = ap.parse_args()

c = Adaption()
if a.dataset:
    ds = a.dataset
else:
    rows = list(csv.DictReader(open(a.file, encoding="utf-8")))
    src = Path(f"data/train/qa_{a.tag}.csv")
    with src.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["row_id", "question", "document", "answer"])
        w.writeheader()
        for i, r in enumerate(rows):
            doc, q = split(r["prompt"])
            w.writerow({"row_id": f"{a.tag}-{i:05d}", "question": q, "document": doc, "answer": r["completion"]})
    up = c.datasets.upload_file(str(src), name=f"patra-{a.tag}-{datetime.now():%m%d-%H%M}")
    ds = up.dataset_id
    wait_dataset(c, ds, every=5, max_min=20)
kw = dict(
    column_mapping={"prompt": "question", "context": ["document"], "completion": "answer"},
    recipe_specification={"recipes": {"prompt_rephrase": a.rephrase, "deduplication": True, "reasoning_traces": a.reasoning}},
    brand_controls={"length": "concise", "blueprint": BLUEPRINT, "hallucination_mitigation": False},
    training_type="instruction_dataset",
)
est = c.datasets.adapt(ds, estimate=True, **kw)
log({"step": "adapt_estimate", "tag": a.tag, "dataset_id": ds, "estimate": est.model_dump()})
if a.estimate:
    sys.exit(0)
r = c.datasets.adapt(ds, **kw)
log({"step": "adapt_launch", "tag": a.tag, "dataset_id": ds, "run": r.model_dump()})
nid = r.dataset_id or ds
s = wait_dataset(c, nid)
log({"step": "adapt_done", "tag": a.tag, "dataset_id": nid, "status": s})
if s == "succeeded":
    out = f"data/train/adapted_{a.tag}.csv"
    c.datasets.download(nid, file_format="csv").write_to_file(out)
    log({"step": "adapt_download", "tag": a.tag, "file": out})
