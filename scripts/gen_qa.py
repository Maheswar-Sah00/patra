"""Generate grounded Odia Q&A rows from document excerpts with an Adaption-hosted model, then verify them in code.

Usage:
  python scripts/gen_qa.py --split test --n 15 --model qwen3.5-397b --out data/qa/pilot_qwen.jsonl

Every kept row passes three code checks:
  1. the evidence quote appears verbatim in the excerpt,
  2. every number in the answer appears in the excerpt (patra.numbers.check),
  3. question and answer are mostly Odia script.
"""
from __future__ import annotations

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
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

from patra.data import chunks, load_releases, split  # noqa: E402
from patra.numbers import check, numbers  # noqa: E402

KW = ["ଯୋଜନା", "ଟଙ୍କା", "₹", "ଆବେଦନ", "ହିତାଧିକାରୀ", "ସହାୟତା", "ଲାଭ", "ଋଣ", "ଭତ୍ତା", "ପେନସନ", "ପେନ୍ସନ",
      "ଶେଷ ତାରିଖ", "ଯୋଗ୍ୟ", "କିସ୍ତି", "ସବସିଡି", "ବୀମା"]


def relevance(doc: dict) -> int:
    """Citizen relevance: scheme/money keywords plus number density."""
    t = doc["text"]
    return 2 * sum(t.count(k) for k in KW) + len(numbers(t))

ODIA = re.compile("[଀-୿]")

INSTRUCTIONS = """You write reading-comprehension questions for Odia-speaking citizens about an official government press release.
Read the DOCUMENT and write exactly 4 question-answer pairs in Odia (ଓଡ଼ିଆ script):
- At least 3 of the 4 questions must have an answer that contains a specific number, amount (₹), date, count, percentage, age limit or deadline copied from the document.
- Prefer facts a citizen needs: who is eligible, how much money, how many beneficiaries, until when, how to apply.
- Questions must sound like what an ordinary person would ask at a Common Service Centre, in simple spoken Odia.
- Each answer is 1-2 short sentences in simple Odia and uses ONLY facts in the document. Copy numbers exactly as written in the document.
- For each pair give "evidence": a short span copied EXACTLY, character for character, from the document that supports the answer.
Return ONLY a JSON array: [{"question": "...", "answer": "...", "evidence": "..."}, ...]"""


INSTRUCTIONS_HI = (INSTRUCTIONS.replace("Odia-speaking", "Hindi-speaking").replace("in Odia (ଓଡ଼ିଆ script)", "in Hindi (Devanagari script)")
                   .replace("simple spoken Odia", "simple spoken Hindi").replace("in simple Odia", "in simple Hindi"))


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def odia_ratio(s: str) -> float:
    letters = [ch for ch in s if ch.isalpha()]
    return len(ODIA.findall(s)) / max(1, len(letters))


def parse_json(text: str):
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        return []
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return []


MAX_TOKENS = 4000


def generate(client: Adaption, model: str, doc: dict) -> dict:
    t0 = time.time()
    try:
        r = client.responses.create(model=model, instructions=INSTRUCTIONS_HI if CUR == "hi" else INSTRUCTIONS, input="DOCUMENT:\n" + doc["text"],
                                    temperature=0.4, max_output_tokens=MAX_TOKENS)
        raw = r.output_text
        usage = getattr(r, "usage", None)
    except Exception as e:  # noqa: BLE001
        return {"doc": doc, "pairs": [], "error": str(e)[:300], "secs": time.time() - t0}
    return {"doc": doc, "pairs": parse_json(raw), "raw": raw, "usage": str(usage), "secs": time.time() - t0}


LANG = {"or": ("Odia (ଓଡ଼ିଆ script)", re.compile("[଀-୿]")), "hi": ("Hindi (Devanagari script)", re.compile("[ऀ-ॿ]"))}
CUR = "or"


def verify(doc: dict, p: dict) -> tuple[bool, str]:
    q, a, ev = p.get("question", ""), p.get("answer", ""), p.get("evidence", "")
    if not (q and a and ev):
        return False, "missing_field"
    if norm(ev) not in norm(doc["text"]):
        return False, "evidence_not_verbatim"
    g = check(a, doc["text"])
    if not g.ok:
        return False, "unsupported_number:" + ",".join(g.unsupported)
    def ratio(t):
        letters = [ch for ch in t if ch.isalpha()]
        return len(LANG[CUR][1].findall(t)) / max(1, len(letters))
    if ratio(q) < 0.6 or ratio(a) < 0.6:
        return False, "wrong_script"
    return True, "ok"


def abstain_rows(answerable: list[dict], docs: dict[str, dict], per_doc: int = 1, seed: int = 0) -> list[dict]:
    """Ask a numeric question from release B against excerpt A that lacks B's answer numbers -> must abstain."""
    rng = random.Random(seed)
    numeric = [r for r in answerable if numbers(r["answer"])]
    out = []
    for doc_id, doc in docs.items():
        doc_nums = set(numbers(doc["text"]))
        cands = [r for r in numeric if r["prid"] != doc["prid"] and not (set(numbers(r["answer"])) & doc_nums)]
        rng.shuffle(cands)
        for r in cands[:per_doc]:
            out.append({**{k: doc[k] for k in ("doc_id", "prid", "date", "url", "title", "text")},
                        "question": r["question"], "answer": None, "answerable": False, "source_of_question": r["doc_id"]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["train", "test"], required=True)
    ap.add_argument("--n", type=int, default=15, help="number of excerpts")
    ap.add_argument("--model", default="qwen3.5-397b")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--min-score", type=int, default=12)
    ap.add_argument("--max-score", type=int, default=10**9, help="exclusive; e.g. 12 = only the band below the default cutoff")
    ap.add_argument("--source", choices=["pib", "cmo", "pib_hi", "wcd", "dept", "dept_train"], default="pib")
    ap.add_argument("--offset", type=int, default=0, help="skip this many excerpts after shuffling (disjoint slices)")
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    global CUR
    CUR = "hi" if a.source == "pib_hi" else "or"

    if a.source == "dept":  # Forge-read scanned Odisha department notices (held out: test only)
        pool = [{**p, "date": "2026-01-01", "title": ""} for p in json.load(open("data/raw/dept_odia_pages.json", encoding="utf-8"))]
    elif a.source == "dept_train":  # Forge-read department scans for TRAINING (disjoint documents, see build_dept_pages.py)
        pool = [{**p, "date": "2026-01-01", "title": ""} for p in json.load(open("data/raw/dept_odia_pages_train.json", encoding="utf-8"))]
    elif a.source == "wcd":
        pages = json.load(open("data/raw/wcd_odia_pages.json", encoding="utf-8"))
        pool = [{"doc_id": f"wcd-{i}", "prid": f"wcd-{i // 6}", "date": "2024-04-04", "url": "https://wcd.odisha.gov.in/or/notification/circular-%26-guidelines",
                 "title": "", "text": t.strip()[:2600]} for i, t in enumerate(pages) if a.split == "train"]
    elif a.source == "pib_hi":
        import glob
        from patra.data import parse_date
        pool = []
        for f in sorted(glob.glob("data/raw/pib_3_2/rel_*.jsonl")):
            for line in open(f, encoding="utf-8"):
                r = json.loads(line)
                dt = parse_date(r.get("date"))
                if not dt or (dt.strftime("%Y-%m-%d") >= "2026-09-01") != (a.split == "test") or len(r["body"]) < 500:
                    continue
                paras, cur, out = [p for p in r["body"].split(chr(10)) if p.strip()], [], []
                for para in paras:
                    if cur and len(chr(10).join(cur)) + len(para) > 2200:
                        out.append(cur); cur = []
                    cur.append(para)
                if cur:
                    out.append(cur)
                for i, c in enumerate(out[:2]):
                    pool.append({"doc_id": f"hi-{r['prid']}-{i}", "prid": "hi-" + r["prid"], "date": dt.strftime("%Y-%m-%d"),
                                 "url": r["url"], "title": r.get("list_title", ""), "text": chr(10).join(c)})
        pool = [c for c in pool if len(numbers(c["text"])) >= 4]
    elif a.source == "cmo":
        pages = json.load(open("data/raw/cmo_pages.json", encoding="utf-8"))
        pool = [{"doc_id": f"cmo-{p['file']}-{p['page']}", "prid": "cmo-" + p["file"], "date": p["date"], "url": p["url"],
                 "title": p["title"], "text": (p["title"] + chr(10) + p["text"]).strip()}
                for p in pages if (p["date"] >= "2026-09-01") == (a.split == "test") and len(p["text"]) > 400]
    else:
        train, test = split(load_releases())
        pool = [c for r in (train if a.split == "train" else test) for c in chunks(r)]
    pool = [c for c in pool if a.min_score <= relevance(c) < a.max_score]
    random.Random(a.seed).shuffle(pool)
    docs = pool[a.offset: a.offset + a.n]
    global MAX_TOKENS
    MAX_TOKENS = a.max_tokens
    client = Adaption()
    # checkpoint: every finished excerpt is appended to <out>_raw.jsonl at once; a restart skips finished excerpts
    raw_path = Path(a.out.replace(".jsonl", "_raw.jsonl"))
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if raw_path.exists():
        for line in raw_path.open(encoding="utf-8"):
            r = json.loads(line)
            if not r.get("error"):
                done[r["doc_id"]] = r
    todo = [d for d in docs if d["doc_id"] not in done]
    print(f"excerpts {len(docs)}: {len(done)} already done, {len(todo)} to generate", flush=True)
    lock = threading.Lock()
    finished = [0]

    def work(d):
        res = generate(client, a.model, d)
        with lock, raw_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in res.items() if k != "doc"} | {"doc_id": d["doc_id"]}, ensure_ascii=False) + "\n")
            finished[0] += 1
            if finished[0] % 50 == 0:
                print(f"  {finished[0]}/{len(todo)} done", flush=True)
        return res

    with ThreadPoolExecutor(a.workers) as ex:
        new = list(ex.map(work, todo))
    by_id = {d["doc_id"]: d for d in docs}
    results = [{**r, "doc": by_id[r["doc_id"]]} for r in done.values() if r["doc_id"] in by_id] + new

    kept, reasons = [], {}
    for res in results:
        for p in res["pairs"]:
            ok, why = verify(res["doc"], p)
            reasons[why.split(":")[0]] = reasons.get(why.split(":")[0], 0) + 1
            if ok:
                d = res["doc"]
                kept.append({**{k: d[k] for k in ("doc_id", "prid", "date", "url", "title", "text")},
                             "question": p["question"], "answer": p["answer"], "evidence": p["evidence"], "answerable": True,
                             "gen_model": a.model})
    abst = abstain_rows(kept, {d["doc_id"]: d for d in docs})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in kept + abst:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    total = sum(reasons.values())
    errs = sum(1 for r in results if r.get("error"))
    print(f"model={a.model} excerpts={len(docs)} errors={errs} pairs={total} kept={len(kept)} ({len(kept)/max(1,total):.0%}) abstain={len(abst)}")
    num = sum(1 for r in kept if numbers(r["answer"]))
    print(f"numeric answers: {num}/{len(kept)}")
    print("reasons:", reasons, "avg secs:", round(sum(r["secs"] for r in results) / len(results), 1))


if __name__ == "__main__":
    main()
