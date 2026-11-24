"""Patra x Adaption pipeline.

  python scripts/run_adaption.py adapt  [--estimate]          # Adaptive Data on qa_train.csv (Blueprint rules, rephrase, dedup)
  python scripts/run_adaption.py audit  <adapted.csv>         # our number gate audits Adaption's output, builds sft_adapted.csv
  python scripts/run_adaption.py train  <sft.csv> [--model M] [--aug 0] [--iters 3] [--estimate]
                                                                # raw upload + AutoScientist run

State (dataset ids, run ids) is appended to runs/ledger.jsonl so every credit spend is traceable.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, ".")
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

from patra.fmt import build_prompt  # noqa: E402
from patra.metrics import is_abstain  # noqa: E402
from patra.numbers import ABSTAIN_OR, check, numbers  # noqa: E402

csv.field_size_limit(10**9)
LEDGER = Path("runs/ledger.jsonl")
BLUEPRINT = f"""Patra answers citizens' questions in Odia using ONLY the context document.
Rules:
1. Every number, date, amount (₹), percentage and count in the answer must be copied exactly from the document. Never round, convert or add numbers.
2. Never use outside knowledge, even if it seems helpful.
3. If the document does not contain the answer, the answer must be exactly: "{ABSTAIN_OR}"
4. Answers are short (1-2 sentences), in simple spoken Odia (ଓଡ଼ିଆ script), polite, no English except names of schemes or units that appear in the document.
5. Questions should sound like an ordinary person at a Common Service Centre asking in Odia."""


def log(event: dict) -> None:
    LEDGER.parent.mkdir(exist_ok=True)
    event["ts"] = datetime.now().isoformat(timespec="seconds")
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")
    print(json.dumps(event, ensure_ascii=False, default=str)[:600], flush=True)


def wait_dataset(c: Adaption, ds: str, every: int = 20, max_min: int = 240) -> str:
    t0, last_progress, last_change = time.time(), None, time.time()
    while True:
        st = c.datasets.get_status(ds)
        s = str(getattr(st, "status", ""))
        prog = getattr(st, "progress", None)
        p = getattr(prog, "processed_rows", None) if prog else None
        if p != last_progress:
            last_progress, last_change = p, time.time()
            print(f"  {ds[:8]} {s} progress={prog}", flush=True)
        if s in ("succeeded", "failed", "cancelled", "awaiting_input") and (s != "awaiting_input" or time.time() - t0 > 30):
            return s
        if time.time() - last_change > 45 * 60:
            print("  STALL: no progress for 45 min", flush=True)  # Diyo lost credits to silent stalls
            return "stalled"
        if time.time() - t0 > max_min * 60:
            return "timeout"
        time.sleep(every)


def cmd_adapt(a):
    c = Adaption()
    if a.dataset:
        ds = a.dataset
    else:
        up = c.datasets.upload_file("data/train/qa_train.csv", name=f"patra-qa-train-{datetime.now():%m%d-%H%M}")
        ds = up.dataset_id
        wait_dataset(c, ds, every=5, max_min=20)
    kw = dict(
        column_mapping={"prompt": "question", "context": ["document"], "completion": "answer"},
        recipe_specification={"recipes": {"prompt_rephrase": True, "deduplication": True, "reasoning_traces": False}},
        brand_controls={"length": "concise", "blueprint": BLUEPRINT, "hallucination_mitigation": False},
        training_type="instruction_dataset",
    )
    est = c.datasets.adapt(ds, estimate=True, **kw)
    log({"step": "adapt_estimate", "dataset_id": ds, "estimate": est.model_dump()})
    if a.estimate:
        return
    r = c.datasets.adapt(ds, **kw)
    log({"step": "adapt_launch", "dataset_id": ds, "run": r.model_dump()})
    s = wait_dataset(c, r.dataset_id or ds)
    log({"step": "adapt_done", "dataset_id": r.dataset_id or ds, "status": s})
    if s == "succeeded":
        out = f"data/train/adapted_{(r.dataset_id or ds)[:8]}.csv"
        c.datasets.download(r.dataset_id or ds, file_format="csv").write_to_file(out)
        log({"step": "adapt_download", "file": out})


def cmd_audit(a):
    """Keep Adaption's improved question/answer only where it passes our rules; otherwise fall back to the original."""
    src = {r["row_id"]: r for r in csv.DictReader(open("data/train/qa_train.csv", encoding="utf-8"))}
    rows = list(csv.DictReader(open(a.file, encoding="utf-8")))
    stats = {"rows_in": len(src), "rows_out": len(rows), "matched": 0, "kept_enhanced_answer": 0, "reverted_answer": 0,
             "kept_enhanced_question": 0, "question_became_task": 0, "reasons": {}}
    out = []
    for r in rows:
        o = src.get(r.get("row_id"))
        if not o:
            continue
        stats["matched"] += 1
        doc, answerable = o["document"], o["answerable"] == "1"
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
        elif answerable and not set(numbers(o["answer"])) <= set(numbers(a2)):
            why = "dropped_gold_number"
        if why:
            stats["reasons"][why] = stats["reasons"].get(why, 0) + 1
            stats["reverted_answer"] += 1
            ans = o["answer"]
        else:
            stats["kept_enhanced_answer"] += 1
            ans = ABSTAIN_OR if not answerable else a2
        odia = sum(1 for ch in q2 if "଀" <= ch <= "୿")
        still_question = q2 and len(q2) <= 2.5 * len(o["question"]) + 40 and odia > 0.5 * len(q2.replace(" ", ""))
        if q2 and not still_question:
            stats["question_became_task"] += 1
        q = q2 if still_question else o["question"]
        stats["kept_enhanced_question"] += q != o["question"]
        out.append({"prompt": build_prompt(doc, q), "completion": ans})
    dst = Path("data/train/sft_adapted.csv")
    with dst.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["prompt", "completion"])
        w.writeheader()
        w.writerows(out)
    log({"step": "audit", "file": a.file, "out": str(dst), **stats})


def cmd_train(a):
    c = Adaption()
    if a.dataset:  # reuse an uploaded raw dataset (no re-upload)
        ds = a.dataset
    else:
        up = c.datasets.upload_file(a.file, name=f"patra-sft-{Path(a.file).stem}-{datetime.now():%m%d-%H%M}",
                                processing_mode="raw", column_mapping={"prompt": "prompt", "completion": "completion"})
        ds = up.dataset_id
        s = wait_dataset(c, ds, every=5, max_min=30)
        log({"step": "raw_upload", "file": a.file, "dataset_id": ds, "status": s})
    kw = dict(dataset_id=ds, training_method="instruction", max_iterations=a.iters,
              augmentation_domain_rows=a.aug, augmentation_general_rows=0, target_win_rate=a.target)
    if a.model:
        kw["model"] = a.model
    if a.estimate:
        print("AutoScientist has no estimate mode; would launch with", kw)
        return
    run = c.autoscientist.create(**kw)
    log({"step": "autoscientist_launch", "run": run.model_dump()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("adapt"); p.add_argument("--estimate", action="store_true"); p.add_argument("--dataset")
    p = sub.add_parser("audit"); p.add_argument("file")
    p = sub.add_parser("train"); p.add_argument("file"); p.add_argument("--model"); p.add_argument("--aug", type=int, default=0)
    p.add_argument("--iters", type=int, default=3); p.add_argument("--estimate", action="store_true")
    p.add_argument("--dataset"); p.add_argument("--target", type=float, default=0.95)  # 0.7 default stops after 1 round
    a = ap.parse_args()
    {"adapt": cmd_adapt, "audit": cmd_audit, "train": cmd_train}[a.cmd](a)
