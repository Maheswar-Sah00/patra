"""Generate HARD 'not in the document' questions: same topic, plausible, but the document does not answer them.

Usage:
  python scripts/gen_hardneg.py --source cmo --split test --n 120 --out data/qa/hardneg_cmo_test.jsonl
  python scripts/gen_hardneg.py --source pib --split train --n 900 --out data/qa/hardneg_pib_train.jsonl
Each excerpt yields up to 2 questions. A code check drops any question whose key number/term appears in the excerpt
(a cheap guard against 'unanswerable' questions that are actually answerable); native readers verify the test set.
"""
import argparse
import json
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, ".")
sys.path.insert(0, "scripts")
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

from gen_qa import odia_ratio, parse_json, relevance  # noqa: E402
from patra.data import chunks, load_releases, split  # noqa: E402
from patra.numbers import numbers  # noqa: E402

INSTRUCTIONS = """You help test whether an assistant admits when a government document does not contain an answer.
Read the DOCUMENT. Write exactly 2 questions in simple spoken Odia (ଓଡ଼ିଆ script) that an ordinary citizen would naturally ask
after reading it, about the SAME scheme/event/topic, but which the document does NOT answer.
Good examples: asking for a number, date, amount, deadline, eligibility rule, district, previous year's figure, or how to apply,
when the document does not state it. The question must sound answerable and tempting to guess.
Bad examples: questions about unrelated topics; questions the document does answer.
Return ONLY JSON: [{"question": "...", "missing_fact": "short English description of what is missing"}]"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["pib", "cmo", "dept", "dept_train"], default="pib")
    ap.add_argument("--split", choices=["train", "test"], required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--model", default="deepseek-v4-flash")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=21)
    ap.add_argument("--min-score", type=int, default=12)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    if a.source == "dept":  # Forge-read scanned Odisha department notices (held out: test only)
        pool = [{**p, "date": "2026-01-01", "title": ""} for p in json.load(open("data/raw/dept_odia_pages.json", encoding="utf-8"))]
    elif a.source == "dept_train":  # Forge-read department scans for TRAINING (disjoint documents, see build_dept_pages.py)
        pool = [{**p, "date": "2026-01-01", "title": ""} for p in json.load(open("data/raw/dept_odia_pages_train.json", encoding="utf-8"))]
    elif a.source == "cmo":
        pages = json.load(open("data/raw/cmo_pages.json", encoding="utf-8"))
        pool = [{"doc_id": f"cmo-{p['file']}-{p['page']}", "prid": "cmo-" + p["file"], "date": p["date"], "url": p["url"],
                 "title": p["title"], "text": (p["title"] + chr(10) + p["text"]).strip()}
                for p in pages if (p["date"] >= "2026-09-01") == (a.split == "test") and len(p["text"]) > 400]
    else:
        train, test = split(load_releases())
        pool = [c for r in (train if a.split == "train" else test) for c in chunks(r)]
        pool = [c for c in pool if relevance(c) >= a.min_score]
    random.Random(a.seed).shuffle(pool)
    docs = pool[a.offset: a.offset + a.n]
    out = Path(a.out)
    raw_path = Path(a.out.replace(".jsonl", "_raw.jsonl"))
    done = {}
    if raw_path.exists():
        for line in raw_path.open(encoding="utf-8"):
            r = json.loads(line)
            if r.get("items"):  # failed/empty calls are retried
                done[r["doc_id"]] = r
    todo = [d for d in docs if d["doc_id"] not in done]
    print(f"{len(docs)} excerpts, {len(done)} done, {len(todo)} to run", flush=True)
    c = Adaption()
    lock = threading.Lock()

    def work(d):
        try:
            r = c.responses.create(model=a.model, instructions=INSTRUCTIONS, input="DOCUMENT:\n" + d["text"],
                                   temperature=0.5, max_output_tokens=4000)
            items = parse_json(r.output_text)
        except Exception as e:  # noqa: BLE001
            print("err", str(e)[:120], flush=True)
            if "429" in str(e):
                time.sleep(60)
            return {"doc_id": d["doc_id"], "items": []}  # not written: retried on the next run
        rec = {"doc_id": d["doc_id"], "items": items}
        with lock, raw_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    done = {}
    for line in raw_path.open(encoding="utf-8"):
        r = json.loads(line)
        if r.get("items") or r["doc_id"] not in done:
            done[r["doc_id"]] = r
    kept, dropped = [], {"not_odia": 0, "number_in_doc": 0, "empty": 0}
    for d in docs:
        for it in (done.get(d["doc_id"]) or {}).get("items", [])[:2]:
            q = (it.get("question") or "").strip()
            if not q:
                dropped["empty"] += 1
                continue
            if odia_ratio(q) < 0.6:
                dropped["not_odia"] += 1
                continue
            if set(numbers(q)) - {"2026", "2025"} and set(numbers(q)) & set(numbers(d["text"])) - {"2026", "2025"}:
                dropped["number_in_doc"] += 1  # question quotes a figure from the doc: likely answerable
                continue
            kept.append({**{k: d[k] for k in ("doc_id", "prid", "date", "url", "title", "text")},
                         "question": q, "answer": None, "answerable": False, "hard_negative": True,
                         "missing_fact": it.get("missing_fact", ""), "gen_model": a.model})
    with out.open("w", encoding="utf-8") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"kept {len(kept)} hard negatives from {len(docs)} excerpts; dropped {dropped}", flush=True)


if __name__ == "__main__":
    main()
