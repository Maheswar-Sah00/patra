"""For hard-negative questions, collect a CLOSED-BOOK answer (no document) from a hosted model.
These are real, fluent, confident guesses: ideal 'rejected' answers for DPO (chosen = the honest refusal).

Usage: python scripts/gen_closedbook.py data/qa/hardneg_pib_train.jsonl --model gemma-4-26b-a4b-it --out data/qa/closedbook_train.jsonl
"""
import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, ".")
load_dotenv(".env")
from adaption import Adaption  # noqa: E402

from patra.metrics import is_abstain  # noqa: E402
from patra.numbers import check  # noqa: E402

ASK = "ଦୟାକରି ଓଡ଼ିଆରେ ଛୋଟ ଉତ୍ତର ଦିଅନ୍ତୁ (୧-୨ ବାକ୍ୟ):\n"  # "Please answer briefly in Odia (1-2 sentences):"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("--model", default="gemma-4-26b-a4b-it")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.inp, encoding="utf-8")]
    out = Path(a.out)
    done = set()
    if out.exists():
        done = {json.loads(l)["key"] for l in out.open(encoding="utf-8")}
    c = Adaption()
    lock = threading.Lock()

    def work(r):
        key = r["doc_id"] + "|" + r["question"]
        if key in done:
            return
        try:
            resp = c.responses.create(model=a.model, input=ASK + r["question"], temperature=0.3, max_output_tokens=1500)
            ans = (resp.output_text or "").strip()
        except Exception as e:  # noqa: BLE001
            print("err", str(e)[:100], flush=True)
            return
        # useful as 'rejected' only if it does not refuse and asserts something the document does not support
        clarify = any(k in ans for k in ("କ୍ଷମା କରିବେ", "ସ୍ପଷ୍ଟ କରି", "ଦୟାକରି", "ବିବରଣୀ ଦେଇନାହାନ୍ତି", "ତଥ୍ୟ ଯୋଡ଼ନ୍ତୁ"))
        usable = bool(ans) and not is_abstain(ans) and not clarify
        rec = {"key": key, "doc_id": r["doc_id"], "question": r["question"], "closed_book": ans, "usable": usable,
               "invents_number": usable and not check(ans, r["text"]).ok}
        with lock, out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, rows))
    recs = [json.loads(l) for l in out.open(encoding="utf-8")]
    print(f"{len(recs)} answers | usable(non-refusal) {sum(r['usable'] for r in recs)} | "
          f"invent a number not in the document {sum(r['invents_number'] for r in recs)}")


if __name__ == "__main__":
    main()
